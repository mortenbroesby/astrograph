import tempfile
import unittest
from pathlib import Path

from stage import check_native, stable_version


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
