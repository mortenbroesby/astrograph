import hashlib
from pathlib import Path
import tarfile
import tempfile
import unittest
from test_native_npm_publish import stage_package

from release.github_release import VERSION, check_assets, make_assets


class GitHubReleaseTest(unittest.TestCase):
    def test_assets_are_reproducible_and_preserve_the_staged_binary_and_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package, _ = stage_package(root)
            outputs = []
            for i in range(2):
                output = root / str(i)
                output.mkdir()
                make_assets(root, output)
                outputs.append({p.name: p.read_bytes() for p in output.iterdir()})
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(len(outputs[0]), 3)
            make_assets(root, output)
            self.assertEqual({p.name: p.read_bytes() for p in output.iterdir()}, outputs[1])
            with tarfile.open(output / f"astrograph-{VERSION}-macos-universal.tar.gz") as standalone, tarfile.open(package) as npm:
                self.assertEqual(standalone.getnames(), ["astrograph", "LICENSE"])
                self.assertEqual(standalone.getmember("astrograph").mode, 0o755)
                self.assertEqual(standalone.extractfile("astrograph").read(), npm.extractfile("package/bin/astrograph").read())
                self.assertEqual(standalone.getmember("LICENSE").mode, 0o644)
                self.assertEqual(standalone.extractfile("LICENSE").read(), npm.extractfile("package/LICENSE").read())
            for line in (output / "SHA256SUMS").read_text().splitlines():
                sha, filename = line.split("  ")
                self.assertEqual(hashlib.sha256(outputs[0][filename]).hexdigest(), sha)

    def test_resume_accepts_matching_draft_assets_and_rejects_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            (output / "one.tgz").write_bytes(b"one")
            (output / "two.tgz").write_bytes(b"two")
            asset = {"name": "one.tgz", "digest": "sha256:" + hashlib.sha256(b"one").hexdigest(), "size": 3}
            info = {"assets": [asset]}
            self.assertEqual(check_assets(info, output, allow_missing=True), [output / "two.tgz"])
            with self.assertRaisesRegex(ValueError, "Missing"):
                check_assets(info, output, allow_missing=False)
            asset["digest"] = "wrong"
            with self.assertRaisesRegex(ValueError, "differs"):
                check_assets(info, output, allow_missing=True)
