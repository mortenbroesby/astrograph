import ast
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class ReminderTests(unittest.TestCase):
    def test_registered_reminders_are_advisory_and_private(self):
        hooks = json.loads(Path(".codex/hooks.json").read_text())["hooks"]
        for event in ["Stop", "Interrupt"]:
            registered = [hook for entry in hooks[event] for hook in entry["hooks"]
                          if "friction-reminder.mjs" in hook["command"]]
            self.assertEqual(len(registered), 1)
            hook = registered[0]
            self.assertLessEqual(hook["timeout"], 3)
            for payload, advisory in [
                (json.dumps({"hook_event_name": event, "transcript_path": "PRIVATE_SENTINEL"}), True),
                (json.dumps({"hook_event_name": event, "stop_hook_active": True}), False),
                ('{"hook_event_name":"Other"}', False), ("{", False), ("x" * 70000, False),
            ]:
                with self.subTest(event=event, advisory=advisory):
                    result = subprocess.run(hook["command"], shell=True, input=payload,
                                            capture_output=True, text=True, timeout=3, check=True)
                    self.assertEqual(result.stderr, "")
                    self.assertLess(len(result.stdout.encode()), 500)
                    reply = json.loads(result.stdout)
                    self.assertEqual(set(reply), {"systemMessage"} if advisory else set())
                    if advisory:
                        self.assertIn(".friction/README.md", reply["systemMessage"])
                        self.assertNotIn("PRIVATE_SENTINEL", reply["systemMessage"])


class CaptureTests(unittest.TestCase):
    def test_capture_in_disposable_checkout(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in [Path("engineering/friction.mjs"), Path(".friction/templates/record.md")]:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, root / path)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                            "commit", "-qm", "Fixture", "--allow-empty"], cwd=root, check=True)
            revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            def capture(slug):
                return subprocess.run(["node", root / "engineering/friction.mjs", "new", slug],
                                      cwd=root, capture_output=True, text=True, check=False)

            self.assertNotEqual(capture("../escape").returncode, 0)
            result = capture("fixture-delay")
            self.assertEqual(result.returncode, 0, result.stderr)
            record = Path(result.stdout.strip())
            self.assertEqual(record.parent.resolve(), (root / ".friction/active").resolve())
            self.assertRegex(record.name, r"^\d{4}-\d{2}-\d{2}-fixture-delay\.md$")
            content = record.read_text()
            self.assertIn(record.name[:10], content)
            self.assertIn(revision, content)
            self.assertIn("# fixture delay", content)
            self.assertNotIn("{{", content)
            record.write_text("A filled observation\n")
            self.assertNotEqual(capture("fixture-delay").returncode, 0)
            self.assertEqual(record.read_text(), "A filled observation\n")
            archived = root / ".friction/archived" / record.name
            archived.parent.mkdir()
            record.rename(archived)
            self.assertNotEqual(capture("fixture-delay").returncode, 0)
            self.assertFalse(record.exists())


class RecurringFrictionTests(unittest.TestCase):
    record = Path(".friction/archived/2026-12-06-post-merge-evidence-in-verifier-criteria.md")
    heading = "\n## Resolution evidence\n"
    remedy = "855ea159b44430f196c342e2066cfaaf4402ab04"

    def git(self, *args):
        return subprocess.run(["git", *args], capture_output=True, text=True, check=False)

    def git_output(self, *args):
        result = self.git(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def closure_field(self, section, label, pattern):
        values = re.findall(rf"^- {label} `([^`]+)`$", section, re.MULTILINE)
        self.assertEqual(len(values), 1, f"Expected one {label.lower()}")
        match = re.fullmatch(pattern, values[0])
        self.assertIsNotNone(match, f"Invalid {label.lower()}")
        return match.groups()

    def assert_later_than(self, earlier, later):
        self.assertNotEqual(earlier, later, "Expected a distinct later delivery")
        ancestry = self.git("merge-base", "--is-ancestor", earlier, later)
        self.assertEqual(ancestry.returncode, 0, "Expected a later delivery in Git history")

    def assert_valid_closure(self, record):
        _, separator, section = record.partition(self.heading)
        self.assertTrue(separator, "Missing resolution evidence")
        component, = self.closure_field(section, "Component", r"([^:]+\.py)")
        changed = self.git_output("diff-tree", "--no-commit-id", "--name-only", "-r", self.remedy).splitlines()
        self.assertIn(component, changed, "Component did not change in the remedy")

        path, suite, method = self.closure_field(section, "Regression", r"([^:]+\.py):(\w+)\.(test_\w+)")
        self.assertIn(path, changed, "Regression file did not change in the remedy")
        for source in (self.git_output("show", f"{self.remedy}:{path}"), Path(path).read_text()):
            classes = [node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)]
            methods = {node.name for cls in classes if cls.name == suite
                       for node in cls.body if isinstance(node, ast.FunctionDef)}
            self.assertIn(method, methods, "Regression test does not exist")

        delivery, = self.closure_field(section, "Later delivery", r"([a-f0-9]{40})")
        self.assert_later_than(self.remedy, delivery)
        self.git_output("merge-base", "--is-ancestor", delivery, "HEAD")

        receipt, checklist, heading = self.closure_field(
            section, "Merged replay", r"([a-f0-9]{40}):([^#]+\.md)#([a-z0-9-]+)")
        self.assert_later_than(delivery, receipt)
        self.git_output("merge-base", "--is-ancestor", receipt, "HEAD")
        sections = re.split(r"^## ", self.git_output("show", f"{receipt}:{checklist}"), flags=re.MULTILINE)
        for entry in sections:
            title, _, body = entry.partition("\n")
            if title.lower().replace(" ", "-") == heading:
                self.assertIn(delivery, body, "Replay section names a different delivery")
                return
        self.fail("Merged replay section is missing")

    def test_archived_incident_has_resolution_evidence(self):
        original = self.git_output("show", f"a0f54a18c8a210dce6b17e24d194b04bed0e28db:{self.record}")
        record = self.record.read_text()
        self.assertTrue(record.startswith(original), "Prior observations or links changed")
        self.assert_valid_closure(record)

    def test_incomplete_or_unbound_closure_leaves_incident_unresolved(self):
        record = self.record.read_text()
        with self.assertRaisesRegex(AssertionError, "Missing resolution evidence"):
            self.assert_valid_closure(record.partition(self.heading)[0])
        for label, substitute, error in (
            ("Component", None, "Expected one component"),
            ("Regression", None, "Expected one regression"),
            ("Regression", "engineering/runner_test.py:CandidateEvidenceAdmissionTest.test_missing",
             "Regression test does not exist"),
            ("Later delivery", None, "Expected one later delivery"),
            ("Later delivery", self.remedy, "Expected a distinct later delivery"),
            ("Later delivery", "501368a6debf3d8389d3eacddb1464251bbb472d", "Expected a later delivery"),
            ("Merged replay", None, "Expected one merged replay"),
            ("Later delivery", "366f035661de92a919aefd2faa5b4ce919d1e9aa", "different delivery"),
        ):
            with self.subTest(field=label, substitute=substitute):
                line = f"- {label} `{substitute}`\n" if substitute else ""
                changed = re.sub(rf"^- {label} `[^`]+`\n", line, record, flags=re.MULTILINE)
                with self.assertRaisesRegex(AssertionError, error):
                    self.assert_valid_closure(changed)
