import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from release.npm_publish import (PREVIOUS_LATEST, VERSION, check_release_ref, publish_release,
                                 publish_verified, read_bundle)


def stage_package(root, *, name="astrograph", dependencies=None, bin_path="bin/astrograph", version=VERSION):
    copies = []
    for target in ("darwin-arm64", "darwin-x64"):
        directory = root / ("native-npm-" + target)
        directory.mkdir(exist_ok=True)
        copies.append(directory / f"astrograph-{version}.tgz")
    with tarfile.open(copies[0], "w:gz") as archive:
        manifest = {"name": name, "version": version, "optionalDependencies": dependencies or {},
                    "bin": {"astrograph": bin_path}, "os": ["darwin"], "cpu": ["arm64", "x64"]}
        files = {"package/package.json": json.dumps(manifest).encode()}
        files["package/LICENSE"] = (Path(__file__).resolve().parents[1] / "LICENSE").read_bytes()
        files["package/bin/astrograph"] = b"deterministic executable fixture"
        for path, data in files.items():
            entry = tarfile.TarInfo(path)
            entry.mode = 0o755
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    copies[1].write_bytes(copies[0].read_bytes())
    return copies


class StagedPackageTest(unittest.TestCase):
    def test_requires_same_single_package_on_each_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            arm, intel = stage_package(root)
            self.assertEqual(read_bundle(root), arm)
            intel.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "different tarballs"):
                read_bundle(root)
            intel.unlink()
            with self.assertRaisesRegex(ValueError, "single tested"):
                read_bundle(root)

    def test_rejects_another_name_and_platform_dependencies(self):
        for options in [{"name": "astrograph-darwin-x64"}, {"bin_path": "launcher.js"}, {"dependencies": {"astrograph-darwin-arm64": "2.0.0"}}]:
            with self.subTest(options=options), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                stage_package(root, **options)
                with self.assertRaises(ValueError):
                    read_bundle(root)

    def test_tag_and_bundle_must_match_release_version(self):
        check_release_ref(f"refs/tags/v{VERSION}")
        for ref in ("refs/heads/main", f"refs/tags/v{PREVIOUS_LATEST}", f"refs/tags/v{VERSION}-rc.1"):
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "Publication requires"):
                check_release_ref(ref)
        with tempfile.TemporaryDirectory() as tmp:
            stage_package(Path(tmp), version=PREVIOUS_LATEST)
            with self.assertRaisesRegex(ValueError, "Unexpected release package"):
                read_bundle(Path(tmp))

    def test_expected_latest_transition_and_retry(self):
        path = Path("reviewed.tgz")
        for latest in (PREVIOUS_LATEST, VERSION):
            with self.subTest(latest=latest), patch("release.npm_publish.metadata", side_effect=[
                {"dist-tags": {"latest": latest}}, {"dist-tags": {"latest": VERSION}},
            ]), patch("release.npm_publish.publish_verified") as publish:
                publish_release(path)
                publish.assert_called_once_with(path)
        for latest in (None, "1.0.4-alpha.255", "99.0.0"):
            with self.subTest(latest=latest), patch("release.npm_publish.metadata", return_value={
                "dist-tags": {"latest": latest},
            }), patch("release.npm_publish.publish_verified") as publish:
                with self.assertRaisesRegex(ValueError, "Unexpected current"):
                    publish_release(path)
                publish.assert_not_called()
        with patch("release.npm_publish.metadata", return_value={"dist-tags": {"latest": PREVIOUS_LATEST}}), patch(
            "release.npm_publish.publish_verified",
        ):
            with self.assertRaisesRegex(ValueError, "npm latest did not resolve"):
                publish_release(path)

    def test_matching_registry_artifact_is_reused_and_conflict_stops_before_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = stage_package(Path(tmp))
            with patch("release.npm_publish.registry_digest", return_value=hashlib.sha512(path.read_bytes()).digest()), patch("release.npm_publish.npm_publish") as send:
                publish_verified(path)
                send.assert_not_called()
            with patch("release.npm_publish.registry_digest", return_value=b"other"), patch("release.npm_publish.npm_publish") as send:
                with self.assertRaisesRegex(ValueError, "Already-published"):
                    publish_verified(path)
                send.assert_not_called()

    def test_write_targets_only_astrograph_and_checks_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = stage_package(Path(tmp))
            for digest in [None, b"changed", hashlib.sha512(path.read_bytes()).digest()]:
                with self.subTest(digest=digest), patch("release.npm_publish.registry_digest", side_effect=[None, digest]), patch("release.npm_publish.npm_publish") as send:
                    if digest == hashlib.sha512(path.read_bytes()).digest():
                        publish_verified(path)
                    else:
                        with self.assertRaisesRegex(ValueError, "readback"):
                            publish_verified(path)
                    send.assert_called_once_with("astrograph", path)
