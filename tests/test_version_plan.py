"""Exercise the release preview and commit hook through their normal entry points."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class VersionPlanTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Release Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.hooksPath", ".githooks")
        for path in ["release/version_plan.py", ".githooks/commit-msg"]:
            target = self.repo / path
            target.parent.mkdir(exist_ok=True)
            shutil.copy2(ROOT / path, target)
        (self.repo / "Cargo.toml").write_text('[package]\nname = "astrograph"\nversion = "2.0.0"\n')
        self.git("add", ".")
        self.git("commit", "-qm", "chore: initialize release")
        self.git("tag", "v2.0.0")
        self.git("switch", "-qc", "candidate")

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True,
                              env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull},
                              text=True, check=check)

    def change(self, path, title):
        target = self.repo / path
        target.parent.mkdir(exist_ok=True)
        target.write_text(title)
        self.git("add", path)
        self.git("commit", "-qm", title)

    def plan(self, title):
        result = subprocess.run([sys.executable, "release/version_plan.py", "--main", "main",
                                 "--head", "candidate", "--title", title], cwd=self.repo,
                                capture_output=True, text=True, check=True)
        return json.loads(result.stdout)

    def test_hook_rejects_nonsemantic_commit_before_moving_head(self):
        before = self.git("rev-parse", "HEAD").stdout
        result = self.git("commit", "--allow-empty", "-m", "new feature", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, before)
        self.git("commit", "--allow-empty", "-qm", "feat(cli): search local sources")
        self.assertNotEqual(self.git("rev-parse", "HEAD").stdout, before)

    def test_squash_title_and_changed_paths_select_bump(self):
        self.change("docs/guide.md", "docs: explain search")
        plan = self.plan("docs: explain search")
        self.assertEqual((plan["pr_bump"], plan["proposed_version"]), ("none", "2.0.0"))
        self.change("src/main.rs", "fix: handle missing source")
        for title, bump, version in [
            ("fix(cli): handle missing source", "patch", "2.0.1"),
            ("feat(cli): add source search", "minor", "2.1.0"),
            ("feat(cli)!: replace query syntax", "major", "3.0.0"),
        ]:
            with self.subTest(title=title):
                plan = self.plan(title)
                self.assertEqual((plan["pr_bump"], plan["proposed_version"]), (bump, version))

    def test_squash_body_cannot_change_reviewed_bump(self):
        title = "fix(cli): preserve line endings"
        self.change("src/main.rs", title)
        before = self.plan(title)
        self.git("switch", "-q", "main")
        self.git("merge", "--squash", "candidate")
        self.git("commit", "-qm", title, "-m", "BREAKING CHANGE: quoted from a component commit")
        self.git("branch", "-f", "candidate", "main")
        after = self.plan("docs: explain search")
        self.assertEqual(before["proposed_version"], "2.0.1")
        self.assertEqual(after["proposed_version"], before["proposed_version"])

    def test_release_preparation_requires_matching_version_and_notes(self):
        title = "release: prepare 2.0.1"
        manifest = self.repo / "Cargo.toml"
        original = manifest.read_text()
        self.change("src/main.rs", "fix(cli): handle an empty query")
        for version, expected_error in [("2.1.0", "Expected Cargo.toml version 2.0.1"),
                                        ("2.0.1", "release/notes/2.0.1.md")]:
            manifest.write_text(original.replace("2.0.0", version))
            self.git("commit", "-qam", title)
            with self.assertRaises(subprocess.CalledProcessError) as failure:
                self.plan(title)
            self.assertIn(expected_error, failure.exception.stderr)
        self.change("release/notes/2.0.1.md", "docs: describe the patch")
        self.assertEqual(self.plan(title)["proposed_version"], "2.0.1")

    def test_advance_main_recomputes_without_changing_candidate(self):
        title = "docs: explain queries"
        self.change("docs/guide.md", title)
        before = self.plan(title)
        self.git("switch", "-q", "main")
        self.change("src/main.rs", "feat(cli): add query command")
        after = self.plan(title)
        self.assertEqual(after["head"], before["head"])
        self.assertNotEqual(after["main"], before["main"])
        self.assertEqual(after["main"], self.git("rev-parse", "main").stdout.strip())
        self.assertEqual((before["proposed_version"], after["proposed_version"]), ("2.0.0", "2.1.0"))
        self.assertEqual(after["pr_bump"], "none")


if __name__ == "__main__":
    unittest.main()
