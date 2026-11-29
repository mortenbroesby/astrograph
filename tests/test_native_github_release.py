import hashlib
import io
from pathlib import Path
import struct
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from release.github_release import CPU, binary_bytes, check_assets, make_assets


class GitHubReleaseTest(unittest.TestCase):
    def test_assets_are_reproducible_and_preserve_each_staged_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wrapper = root / "wrapper.tgz"
            wrapper.write_bytes(b"same npm wrapper")
            packages = {"astrograph": wrapper}
            for target, architecture in CPU.items():
                path = root / f"{target}.tgz"
                binary = struct.pack("<II", 0xFEEDFACF, architecture) + target.encode()
                with tarfile.open(path, "w:gz") as archive:
                    member = tarfile.TarInfo("package/bin/astrograph")
                    member.size = len(binary)
                    archive.addfile(member, io.BytesIO(binary))
                packages["astrograph-" + target] = path
            with self.assertRaisesRegex(ValueError, "does not match"):
                binary_bytes(path, "darwin-arm64")
            outputs = []
            for i in range(2):
                output = root / str(i)
                output.mkdir()
                with patch("release.github_release.read_bundle", return_value=(packages, list(CPU))):
                    make_assets(root, output)
                outputs.append({p.name: p.read_bytes() for p in output.iterdir()})
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(len(outputs[0]), 6)
            for target in CPU:
                with tarfile.open(output / f"astrograph-2.0.0-{target}.tar.gz") as archive:
                    member = archive.getmember("astrograph")
                    self.assertEqual(member.mode, 0o755)
                    self.assertEqual(archive.extractfile(member).read(),
                                     binary_bytes(packages["astrograph-" + target], target))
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
