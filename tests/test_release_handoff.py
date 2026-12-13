import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_native_npm_publish import stage_package
from release import handoff
from release.npm_publish import VERSION


class ReleaseHandoffTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("builtins.print"))
        self.sha = "a" * 40
        self.tag = f"v{VERSION}"
        self.receipt = dict(head_sha=self.sha, head_branch="main", event="workflow_dispatch",
                            path=".github/workflows/release-staging.yml", conclusion="success",
                            status="completed", run_attempt=1)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.arm, self.intel = stage_package(self.root)
        self.api = self.enterContext(patch.object(handoff, "api"))
        self.download = self.enterContext(patch.object(handoff.subprocess, "run"))

    def finish(self):
        self.api.side_effect = [self.receipt, {}, {"workflow_run_id": 88}]
        return handoff.finish(self.sha, 42, self.root)

    def test_exact_run_commit_and_digest_reach_publisher(self):
        self.assertEqual(self.finish(), 88)
        digest = hashlib.sha256(self.arm.read_bytes()).hexdigest()
        self.assertEqual(self.api.call_args_list[0].args, ("actions/runs/42",))
        self.assertEqual(self.api.call_args_list[1].args,
                         ("git/refs", {"ref": f"refs/tags/{self.tag}", "sha": self.sha}))
        self.api.assert_called_with("actions/workflows/ci.yml/dispatches", {
            "ref": self.tag, "inputs": {"operation": "publish", "staging_run": "42", "fingerprint": digest}})

    def test_stage_returns_dispatch_id(self):
        self.api.return_value = {"workflow_run_id": 42}
        self.assertEqual(handoff.stage(VERSION), 42)
        self.api.assert_called_once_with("actions/workflows/release-staging.yml/dispatches",
                                         {"ref": "main", "inputs": {}})

    def test_tag_conflict_prevents_dispatch(self):
        self.api.side_effect = [self.receipt, handoff.subprocess.CalledProcessError(1, "gh")]
        with self.assertRaises(handoff.subprocess.CalledProcessError):
            handoff.finish(self.sha, 42, self.root)
        self.assertEqual(self.api.call_count, 2)

    def test_refuse_wrong_version_before_staging(self):
        with self.assertRaises(ValueError):
            handoff.stage("0.0.0-rc")
        self.api.assert_not_called()

    def test_wrong_or_unsuccessful_run_cannot_tag(self):
        for key, value in dict(head_sha="b" * 40, head_branch="other", event="push", path="other",
                               conclusion="failure", status="queued", run_attempt=2).items():
            with self.subTest(key=key), patch.dict(self.receipt, {key: value}), self.assertRaises(ValueError):
                self.finish()
            self.assertEqual(self.api.call_count, 1)
            self.api.reset_mock()
        self.download.assert_not_called()

    def test_mismatched_bytes_cannot_tag(self):
        self.intel.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "different tarballs"):
            self.finish()
        self.assertEqual(self.api.call_count, 1)
