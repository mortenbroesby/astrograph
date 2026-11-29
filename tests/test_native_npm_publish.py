import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from release.npm_publish import bundle_fingerprint, publish_group


class PublicationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.packages = {}
        for name in ("astrograph-first", "astrograph-second"):
            path = Path(self.temp.name) / name
            path.write_bytes(name.encode())
            self.packages[name] = path

    def test_dispatch_fingerprint_survives_reordering_and_detects_replacement(self):
        original = bundle_fingerprint(self.packages)
        self.assertEqual(original, bundle_fingerprint(dict(reversed(self.packages.items()))))
        next(iter(self.packages.values())).write_bytes(b"replacement")
        self.assertNotEqual(original, bundle_fingerprint(self.packages))

    def test_partial_retry_reuses_only_verified_bytes(self):
        first, second = self.packages
        already = {first: hashlib.sha512(self.packages[first].read_bytes()).digest()}
        def publish(name, path):
            already[name] = hashlib.sha512(path.read_bytes()).digest()
        send = Mock(side_effect=publish)
        publish_group(self.packages, already.get, send)
        send.assert_called_once_with(second, self.packages[second])

    def test_conflict_before_first_write(self):
        send = Mock()
        with self.assertRaises(ValueError):
            publish_group(self.packages, lambda name: b"wrong" if name.endswith("second") else None, send)
        send.assert_not_called()

    def test_missing_or_changed_registry_readback_fails(self):
        for digest in [None, b"changed"]:
            with self.subTest(digest=digest), self.assertRaises(ValueError):
                publish_group(self.packages, Mock(side_effect=[None, None, digest]), Mock())


class StagedArtifactTest(unittest.TestCase):
    def test_both_host_artifacts_must_have_the_same_wrapper_and_exact_dependencies(self):
        import io
        import json
        import tarfile
        from release.npm_publish import read_bundle

        def pack(path, manifest):
            data = json.dumps(manifest).encode()
            with tarfile.open(path, "w:gz") as archive:
                member = tarfile.TarInfo("package/package.json")
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = {f"astrograph-darwin-{cpu}": "2.0.0" for cpu in ("x64", "arm64")}
            wrapper = root / "fixture.tgz"
            pack(wrapper, {"name": "astrograph", "version": "2.0.0", "optionalDependencies": names})
            for cpu in ("x64", "arm64"):
                folder = root / ("native-npm-darwin-" + cpu)
                folder.mkdir()
                (folder / "wrapper.tgz").write_bytes(wrapper.read_bytes())
                pack(folder / "native.tgz", {"name": "astrograph-darwin-" + cpu, "version": "2.0.0",
                                             "os": ["darwin"], "cpu": [cpu]})
            packages, targets = read_bundle(root)
            self.assertEqual(set(packages), {"astrograph", *names})
            self.assertEqual(len(targets), 2)
            pack(folder / "wrapper.tgz", {"name": "astrograph", "version": "2.0.0", "optionalDependencies": {}})
            with self.assertRaisesRegex(ValueError, "Conflicting tarballs"):
                read_bundle(root)
