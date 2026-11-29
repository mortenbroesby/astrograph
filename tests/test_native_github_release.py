import hashlib
from pathlib import Path
import tarfile
import tempfile
import unittest
from test_native_npm_publish import stage_package

from release.github_release import CPU, binary_bytes, check_assets, make_assets


class GitHubReleaseTest(unittest.TestCase):
    def test_assets_are_reproducible_and_preserve_each_staged_binary(self):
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
            self.assertEqual(len(outputs[0]), 4)
            for target in CPU:
                with tarfile.open(output / f"astrograph-2.0.0-{target}.tar.gz") as archive:
                    member = archive.getmember("astrograph")
                    self.assertEqual(member.mode, 0o755)
                    self.assertEqual(archive.extractfile(member).read(),
                                     binary_bytes(package, target))
            for line in (output / "SHA256SUMS").read_text().splitlines():
                sha, filename = line.split("  ")
                self.assertEqual(hashlib.sha256(outputs[0][filename]).hexdigest(), sha)

    def test_bundled_binary_matches_the_labelled_architecture(self):
        with tempfile.TemporaryDirectory() as tmp:
            package, _ = stage_package(Path(tmp), wrong_arch=True)
            with self.assertRaisesRegex(ValueError, "does not match"):
                binary_bytes(package, "darwin-arm64")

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
