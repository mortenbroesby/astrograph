"""Exercise the shipped runner like a new session in an isolated linked worktree."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tempfile
import unittest
from unittest.mock import patch

import runner

SOURCE = Path(__file__).resolve().parents[1]


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()
        self.cwd = self.root
        self.call("git", "init", "-q", "-b", "main")
        self.call("git", "config", "user.name", "Fixture")
        self.call("git", "config", "user.email", "fixture@example.invalid")
        shutil.copytree(SOURCE / "engineering", self.root / "engineering")
        shutil.copytree(SOURCE / ".codex", self.root / ".codex")
        self.call("git", "add", ".")
        self.call("git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "contract")
        self.base = self.call("git", "rev-parse", "HEAD")
        self.work = Path(self.temp.name) / "task"
        self.call("git", "worktree", "add", "-qb", "fixture", str(self.work))
        self.cwd = self.work
        self.env = dict(os.environ)
        bindir = Path(self.temp.name) / "bin"
        bindir.mkdir()
        self.native = bindir / "codex"
        self.env["PATH"] = str(bindir) + os.pathsep + self.env["PATH"]

    def call(self, *args, ok=True):
        result = subprocess.run(args, cwd=self.cwd, env=getattr(self, "env", None),
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout.strip()

    def runner(self, *args, ok=True):
        return self.call(sys.executable, "engineering/runner.py", *args, ok=ok)

    def native_script(self, lines):
        self.native.write_text("#!/bin/sh\n" + lines)
        self.native.chmod(0o700)

    def test_restart_duplicate_scope_and_retry_limit(self):
        self.assertIn("citation-replay", self.runner("next", "--base", self.base))
        self.runner("start", "--base", self.base)
        self.runner("start", "--base", self.base, ok=False)
        self.cwd = self.root
        self.runner("attempt", ok=False)
        self.cwd = self.work
        self.native_script("exit 1\n")
        for _ in range(2):
            self.runner("attempt", ok=False)
        self.native_script("exit 0\n")
        self.runner("attempt", ok=False)
        state = json.loads(self.runner("status"))
        self.assertEqual(len(state["attempts"]), 2)
        self.runner("submit", ok=False)

    def test_clean_candidate_and_independent_role(self):
        self.runner("start", "--base", self.base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "bench").mkdir()
        (self.work / "bench/result").write_text("example")
        self.runner("submit", ok=False)
        self.call("git", "add", ".")
        self.call("git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "result")
        self.runner("submit")
        # A native session can exit successfully while rejecting the work.
        self.runner("attempt", "--role", "verifier", ok=False)
        self.runner("integrate", "1", ok=False)
        receipt = {"candidate": self.call("git", "rev-parse", "HEAD"), "verdict": "accepted",
                   "criteria": [{"criterion": c, "status": "passed", "evidence": "fixture assertion"}
                                for c in json.loads(self.runner("status"))["contract"]["acceptance"]]}
        self.native_script('while [ "$1" != "--output-last-message" ]; do shift; done\n'
                           'shift\ncat > "$1" <<\'EOF\'\n' + json.dumps(receipt) + '\nEOF\n')
        self.runner("attempt", "--role", "verifier")
        state = json.loads(self.runner("status"))
        self.assertEqual(state["phase"], "awaiting-review")
        self.assertEqual(state["candidate"], self.call("git", "rev-parse", "HEAD"))

    def test_timeout_and_overlapping_attempt(self):
        taskfile = self.work / "engineering/tasks.json"
        tasks = json.loads(taskfile.read_text())
        tasks[0]["attempt_seconds"] = 4
        taskfile.write_text(json.dumps(tasks))
        self.call("git", "add", ".")
        self.call("git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "fixture budget")
        self.runner("start", "--base", self.call("git", "rev-parse", "HEAD"))
        self.native_script("sleep 30\n")
        process = subprocess.Popen([sys.executable, "engineering/runner.py", "attempt"],
                                   cwd=self.cwd, env=self.env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
        try:
            for _ in range(30):
                if json.loads(self.runner("status"))["attempts"]:
                    break
                time.sleep(0.05)
            self.runner("attempt", ok=False)
            self.assertNotEqual(process.wait(timeout=12), 0)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
        attempts = json.loads(self.runner("status"))["attempts"]
        self.assertEqual([row["outcome"] for row in attempts], ["timeout"])

    def test_changed_contract_and_out_of_scope_candidate_rejected(self):
        self.runner("start", "--base", self.base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "engineering/tasks.json").write_text("[]")
        self.call("git", "add", ".")
        self.call("git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "weaken criteria")
        self.runner("submit", ok=False)


class ReviewEvidenceTest(unittest.TestCase):
    def test_skipped_incomplete_rejected_or_wrong_revision_receipt(self):
        state = {"candidate": "abc", "contract": {"acceptance": ["criterion"]}}
        criterion = {"criterion": "criterion", "status": "passed", "evidence": "exact lines checked"}
        receipt = {"candidate": "abc", "criteria": [criterion], "verdict": "accepted"}
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "review.json"
            for changes in ({"verdict": "rejected"}, {"candidate": "xyz"}, {"criteria": []},
                            {"criteria": [dict(criterion, status="skipped")]},
                            {"criteria": [dict(criterion, evidence=" ")]}):
                report.write_text(json.dumps(dict(receipt, **changes)))
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    runner.accepted_review(report, state)

    def test_only_current_successful_run_and_verified_job_qualify(self):
        completed = {"status": "completed", "conclusion": "success", "head_sha": "abc",
                     "event": "pull_request", "path": ".github/workflows/engineering.yml",
                     "id": 1, "run_number": 1, "run_attempt": 1, "html_url": "url"}
        job = {"name": "verify", "head_sha": "abc", "conclusion": "success"}
        for runs, jobs, accepted in (
            ([completed], [job], True), ([], [job], False),
            ([dict(completed, head_sha="other")], [job], False),
            ([completed, dict(completed, run_attempt=2, conclusion="failure")], [job], False),
            ([completed], [dict(job, conclusion="skipped")], False),
        ):
            replies = [json.dumps({"workflow_runs": runs}), json.dumps({"jobs": jobs})]
            with self.subTest(runs=runs, jobs=jobs), patch("runner.subprocess.check_output", side_effect=replies):
                if accepted:
                    self.assertEqual(runner.successful_ci("abc"), "url")
                else:
                    with self.assertRaises(ValueError):
                        runner.successful_ci("abc")


if __name__ == "__main__":
    unittest.main()
