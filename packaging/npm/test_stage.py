import tempfile
import unittest
from pathlib import Path

from stage import check_native, check_universal, stable_version


class StageTests(unittest.TestCase):
    def test_numeric_version(self):
        self.assertEqual(stable_version("2.0.0"), "2.0.0")
        for version in ("2.0.0-beta.1", "2.0.0+1", "02.0.0", "2.0"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                stable_version(version)

    def test_missing_and_invalid_native_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "binary"
            with self.assertRaises(FileNotFoundError):
                check_native(path, "arm64")
            for content in (b"", b"#!/bin/sh\n" * 4, bytes.fromhex("cffaedfe070000010300000002000000")):
                path.write_bytes(content)
                with self.assertRaises(ValueError):
                    check_native(path, "arm64")

    def test_fake_universal_and_missing_slice(self):
        for binary in (bytes.fromhex("cafebabe") + b"NOT A MACH-O",
                       bytes.fromhex("cafebabe00000001") + bytes(48),
                       bytes.fromhex("cafebabe00000002") + bytes(48)):
            with self.subTest(binary=binary), self.assertRaises(ValueError):
                check_universal(binary)

    def test_archive_rejects_dependencies(self):
        import io
        import json
        import tarfile
        from stage import validate_archive

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'astrograph-2.0.0.tgz'
            manifest = {'name': 'astrograph', 'version': '2.0.0',
                        'bin': {'astrograph': 'bin/astrograph'}, 'os': ['darwin'],
                        'cpu': ['arm64', 'x64'], 'dependencies': {'other': '1.0.0'}}
            with tarfile.open(path, 'w:gz') as archive:
                for name, content, mode in [('package/package.json', json.dumps(manifest).encode(), 0o644),
                                             ('package/bin/astrograph', b'binary', 0o755)]:
                    member = tarfile.TarInfo(name)
                    member.size, member.mode = len(content), mode
                    archive.addfile(member, io.BytesIO(content))
            with self.assertRaisesRegex(ValueError, 'dependencies'):
                validate_archive(path, '2.0.0')
