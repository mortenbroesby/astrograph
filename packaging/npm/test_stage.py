import io
import json
import struct
import tarfile
import subprocess
import tempfile
import unittest
from pathlib import Path

from stage import check_native, check_universal, stable_version, validate_archive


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

    def test_rejects_malformed_slice_regions_and_commands(self):
        cpus = (0x0100000c, 0x01000007)
        slices = [struct.pack("<8I", 0xfeedfacf, cpu, 0, 2, 1, 8, 0, 0)
                  + struct.pack("<2I", 1, 8) for cpu in cpus]
        binary = bytearray(struct.pack(">II", 0xcafebabe, 2)
                           + b"".join(struct.pack(">5I", cpu, 0, start, 40, 0)
                                      for cpu, start in zip(cpus, (48, 88)))
                           + b"".join(slices))
        with self.assertRaisesRegex(ValueError, "LLVM rejected"):
            check_universal(binary)

    def test_normal_metadata_variants(self):
        with tempfile.TemporaryDirectory() as build:
            output = Path(build) / "native"
            source = Path(build) / "main.c"
            source.write_text("int main(void) {return 0;}\n")
            subprocess.run(["xcrun", "clang", "-arch", "arm64", "-arch", "x86_64",
                            source, "-o", output], check=True)
            binary = output.read_bytes()
        manifest = {"name": "astrograph", "version": "2.0.0", "bin": {"astrograph": "bin/astrograph"},
                    "os": ["darwin"], "cpu": ["arm64", "x64"]}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "package.tgz"
            with tarfile.open(path, "w:gz") as archive:
                for name, content, mode in [("package/package.json", json.dumps(manifest).encode(), 0o644),
                                             ("package/bin/astrograph", binary, 0o755),
                                             ("package/LICENSE-MIT", b"license", 0o644),
                                             ("package/README.mdown", b"readme", 0o644)]:
                    member = tarfile.TarInfo(name)
                    member.size, member.mode = len(content), mode
                    archive.addfile(member, io.BytesIO(content))
            self.assertEqual(validate_archive(path, "2.0.0"), binary)

    def test_archive_rejects_malformed_load_command(self):
        manifest = {"name": "astrograph", "version": "2.0.0", "bin": {"astrograph": "bin/astrograph"},
                    "os": ["darwin"], "cpu": ["arm64", "x64"]}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "package.tgz"
            # Exercise the same archive validation path with the controller's
            # truncated LC_SEGMENT command in each otherwise plausible slice.
            cpus = (0x0100000c, 0x01000007)
            slices = [struct.pack("<8I", 0xfeedfacf, cpu, 0, 2, 1, 8, 0, 0)
                      + struct.pack("<2I", 1, 8) for cpu in cpus]
            fake = (struct.pack(">II", 0xcafebabe, 2)
                    + b"".join(struct.pack(">5I", cpu, 0, start, 40, 0)
                               for cpu, start in zip(cpus, (48, 88)))
                    + b"".join(slices))
            with tarfile.open(path, "w:gz") as archive:
                for name, content, mode in [("package/package.json", json.dumps(manifest).encode(), 0o644),
                                             ("package/bin/astrograph", fake, 0o755)]:
                    member = tarfile.TarInfo(name)
                    member.size, member.mode = len(content), mode
                    archive.addfile(member, io.BytesIO(content))
            with self.assertRaisesRegex(ValueError, "LLVM rejected"):
                validate_archive(path, "2.0.0")

    def test_archive_rejects_dependencies(self):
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
