"""Exercise the shipped runner like a new session in an isolated linked worktree."""
import json
import fcntl
import signal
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
        self.native_script("echo '401 Unauthorized SECRET' >&2\nexit 1\n")
        for _ in range(2):
            self.runner("attempt", ok=False)
        self.native_script("exit 0\n")
        self.runner("attempt", ok=False)
        state = json.loads(self.runner("status"))
        self.assertEqual(len(state["attempts"]), 2)
        self.assertEqual(state["attempts"][0]["diagnostic"], "401 unauthorized")
        self.assertNotIn("SECRET", str(state))
        self.runner("submit", ok=False)

    def test_clean_candidate_and_independent_role(self):
        self.runner("start", "--base", self.base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "benchmarks").mkdir()
        (self.work / "benchmarks/result").write_text("example")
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

        self.runner("revise", "--feedback", " ", ok=False)
        self.runner("revise", "--feedback", "x" * 2001, ok=False)
        self.runner("revise", "--feedback", "Return the expected range after a file edit.")
        revised = json.loads(self.runner("status"))
        self.assertEqual(revised["revisions"][-1]["candidate"], state["candidate"])
        with patch("runner.git", return_value='developer_instructions = "Implement"'):
            cmd = runner.codex_command(revised, "implementer", self.work / "report")
        self.assertIn("Return the expected range after a file edit.", cmd[-1])

    def test_squash_merge_recovery_after_restart(self):
        # Drive separate ready/integrate processes against a real squash merge.
        self.runner("start", "--base", self.base)
        claim = json.loads(self.runner("status"))["claim"]
        ready = Path(self.temp.name) / "running"
        release = Path(self.temp.name) / "release"
        self.env.update(READY=str(ready), RELEASE=str(release))
        self.native_script('touch "$READY"\nwhile [ ! -f "$RELEASE" ]; do sleep 0.1; done\n')
        frontend = subprocess.Popen([sys.executable, "engineering/runner.py", "attempt"],
                                    cwd=self.cwd, env=self.env, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 30
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(ready.exists())
            frontend.kill()
            frontend.wait(timeout=5)
            self.runner("start", "--base", self.base, ok=False)
            self.assertEqual(json.loads(self.runner("status"))["claim"], claim)
        finally:
            release.touch()
            if frontend.poll() is None:
                frontend.terminate()
                frontend.wait(timeout=5)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            attempts = json.loads(self.runner("status"))["attempts"]
            if attempts[0]["outcome"] == "exited":
                break
            time.sleep(0.05)
        self.assertEqual([r.get("exit_code") for r in attempts], [0])
        (self.work / "benchmarks").mkdir()
        (self.work / "benchmarks/result").write_text("fixture")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "candidate")
        self.runner("submit")
        candidate = self.call("git", "rev-parse", "HEAD")
        criteria = json.loads(self.runner("status"))["contract"]["acceptance"]
        receipt = {"candidate": candidate, "verdict": "accepted", "criteria": [
            {"criterion": criterion, "status": "passed", "evidence": "fixture"} for criterion in criteria]}
        self.native_script('while [ "$1" != "--output-last-message" ]; do shift; done\n'
                           'shift\ncat > "$1" <<\'EOF\'\n' + json.dumps(receipt) + '\nEOF\n')
        self.runner("attempt", "--role", "verifier")
        pr = {"state": "OPEN", "isDraft": False, "mergeStateStatus": "CLEAN", "headRefOid": candidate, "baseRefName": "main", "url": "fixture"}
        run = {"id": 17, "event": "pull_request", "path": ".github/workflows/engineering.yml",
               "head_sha": candidate, "run_number": 5, "run_attempt": 1, "status": "completed",
               "conclusion": "success", "html_url": "fixture/run/17", "pull_requests": [
                   {"number": 4, "head": {"sha": candidate}, "base": {"ref": "main"}}]}
        jobs = [{"name": name, "conclusion": "success", "head_sha": candidate} for name in ("verify", "rust")]
        replies = Path(self.temp.name) / "responses.json"
        self.env["GH_FIXTURE"] = str(replies)
        gh = self.native.with_name("gh")
        gh.write_text("""#!/usr/bin/env python3
import json, os, sys
p, runs, jobs = json.load(open(os.environ["GH_FIXTURE"]))
if sys.argv[1:3] == ["pr", "checks"]: print(json.dumps([{"bucket":"pass"}]))
elif sys.argv[1:3] == ["pr", "view"]: print(json.dumps(p))
elif sys.argv[1] == "repo": print("main")
elif sys.argv[-1].endswith("/jobs"): print(json.dumps({"jobs": jobs}))
elif "workflows/engineering.yml/runs?" in sys.argv[-1]: print(json.dumps({"workflow_runs": runs}))
else: sys.exit(2)
""")
        gh.chmod(0o700)
        def respond(*runs):
            replies.write_text(json.dumps([pr, runs, jobs]))
        respond(run)
        self.runner("ready", "4")
        self.cwd = self.root
        self.call("git", "merge", "--squash", "fixture")
        self.call("git", "commit", "-qm", "squash")
        merge = self.call("git", "rev-parse", "HEAD")
        self.assertNotEqual(candidate, merge)
        self.cwd = self.work
        pr.update(state="MERGED", mergeCommit={"oid": merge}, headRefOid=merge)
        run["pull_requests"] = []
        respond(run)
        self.runner("integrate", "4", ok=False)
        pr["headRefOid"] = candidate
        respond(dict(run, id=18))
        self.runner("integrate", "4", ok=False)
        respond(run, dict(run, id=18, run_number=6, conclusion="failure"))
        self.runner("integrate", "4", ok=False)
        jobs[1]["conclusion"] = "skipped"
        respond(run)
        self.runner("integrate", "4", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["phase"], "awaiting-review")
        jobs[1]["conclusion"] = "success"
        respond(run)
        recovered = json.loads(self.runner("integrate", "4"))
        self.assertEqual(recovered["phase"], "idle")
        self.assertEqual(recovered["integrated"]["citation-replay"]["merge_commit"], merge)
        self.runner("integrate", "4", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["integrated"], recovered["integrated"])
        self.assertEqual(list(recovered["integrated"]), ["citation-replay"])

    def test_overlapping_attempt(self):
        self.runner("start", "--base", self.base)
        self.native_script('touch "$READY"\nwhile [ ! -f "$RELEASE" ]; do sleep 0.1; done\n')
        ready, release = (Path(self.temp.name) / name for name in ("ready", "release"))
        self.env.update(READY=str(ready), RELEASE=str(release))
        process = subprocess.Popen([sys.executable, "engineering/runner.py", "attempt"],
                                   cwd=self.cwd, env=self.env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 30
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(ready.exists(), "Native fixture did not start.")
            self.runner("attempt", ok=False)
        finally:
            release.touch()
            process.wait(timeout=20)
        attempts = json.loads(self.runner("status"))["attempts"]
        self.assertEqual([row["outcome"] for row in attempts], ["exited"])

    def test_dead_supervisor_leaves_the_task_claimed(self):
        self.runner("start", "--base", self.base)
        ready = Path(self.temp.name) / "ready"
        native_lock = Path(self.temp.name) / "native-lock"
        self.env.update(READY=str(ready), NATIVE_LOCK=str(native_lock), PYTHON=sys.executable)
        self.native_script("""exec "$PYTHON" -c '
import fcntl, os, pathlib, subprocess
lock = open(os.environ["NATIVE_LOCK"], "w")
fcntl.flock(lock, fcntl.LOCK_EX)
child = subprocess.Popen(["sleep", "60"], pass_fds=(lock.fileno(),))
pathlib.Path(os.environ["READY"]).write_text(str(os.getpgrp()))
child.wait()
'
""")
        worker = subprocess.Popen([sys.executable, "engineering/runner.py", "_supervise"],
                                  cwd=self.cwd, env=self.env, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
        terminated = False
        try:
            deadline = time.monotonic() + 30
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(ready.exists())
            worker.kill()
            worker.wait(timeout=5)
            with native_lock.open() as handle:
                deadline = time.monotonic() + 4
                while time.monotonic() < deadline:
                    try:
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        time.sleep(0.05)
                    else:
                        terminated = True
                        break
            self.assertTrue(terminated, "Native worker or descendant outlived its supervisor.")
        finally:
            if ready.exists() and not terminated:
                try:
                    os.killpg(int(ready.read_text()), signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if worker.poll() is None:
                worker.terminate()
                worker.wait(timeout=5)
        self.runner("attempt", ok=False)
        state = json.loads(self.runner("status"))
        self.assertEqual([r["outcome"] for r in state["attempts"]], ["interrupted-or-running"])

    def test_watchdog_terminates_over_budget_process(self):
        taskfile = self.work / "engineering/tasks.json"
        tasks = json.loads(taskfile.read_text())
        tasks[0]["attempt_seconds"] = 1
        taskfile.write_text(json.dumps(tasks))
        self.call("git", "add", ".")
        self.call("git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "fixture budget")
        self.runner("start", "--base", self.call("git", "rev-parse", "HEAD"))
        self.native_script("sleep 60\n")
        self.runner("attempt", ok=False)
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
    def test_attempt_forwards_exact_pr_to_verifier_supervisor(self):
        with patch.object(sys, "argv", ["runner", "attempt", "--role", "verifier", "--pr", "169"]), patch("runner.subprocess.Popen") as launch:
            launch.return_value.wait.return_value = 0
            self.assertEqual(runner.main(), 0)
            self.assertEqual(launch.call_args.args[0][-4:], ["--role", "verifier", "--pr", "169"])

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

    def test_merge_requires_green_checks_and_clean_pr(self):
        pr = {"mergeStateStatus": "CLEAN", "isDraft": False}
        for checks in ([], [{"bucket": "pending"}], [{"bucket": "skipping"}], [{"bucket": "fail"}]):
            with patch("runner.subprocess.check_output", return_value=json.dumps(checks)), self.assertRaises(ValueError):
                runner.check_mergeable(pr, 3)
        for changed in ({"isDraft": True}, {"mergeStateStatus": "BLOCKED"}):
            with self.assertRaises(ValueError):
                runner.check_mergeable(dict(pr, **changed), 3)
        with patch("runner.subprocess.check_output", return_value='[{"bucket":"pass"}]'):
            runner.check_mergeable(pr, 3)

    def test_abandonment_requires_owner_authorization_and_keeps_history(self):
        state = {"phase": "implementing", "id": "sample", "claim": "unique",
                 "integrated": {}, "attempts": [{"outcome": "timeout"}]}
        comment = {"user": {"login": "mortenbroesby"}, "html_url": "approval",
                   "issue_url": "https://api.github.com/repos/mortenbroesby/astrograph/issues/167",
                   "body": "Abandon Astrograph claim unique"}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for invalid in (dict(comment, user={"login": "agent"}), dict(comment, body="ok")):
                with patch("runner.github_api", return_value=invalid), self.assertRaises(ValueError):
                    runner.archive_abandoned(folder, state, 1)
            with patch("runner.github_api", return_value=comment):
                closed = runner.archive_abandoned(folder, state, 1)
            self.assertEqual(closed["phase"], "idle")
            self.assertFalse(closed["integrated"])
            self.assertIn("sample", closed["abandoned"])
            self.assertEqual(json.loads((folder / "unique.json").read_text())["attempts"], state["attempts"])

    def test_only_current_successful_run_and_verified_job_qualify(self):
        completed = {"status": "completed", "conclusion": "success", "head_sha": "abc",
                     "event": "pull_request", "path": ".github/workflows/engineering.yml",
                     "id": 1, "run_number": 1, "run_attempt": 1, "html_url": "url",
                     "pull_requests": [{"number": 3, "head": {"sha": "abc"}, "base": {"ref": "main"}}]}
        job = {"name": "verify", "head_sha": "abc", "conclusion": "success"}
        rust = dict(job, name="rust")
        both = [job, rust]
        for runs, jobs, accepted in (
            ([completed], both, True), ([], both, False),
            ([dict(completed, pull_requests=[])], both, False),
            ([dict(completed, pull_requests=[{"number": 4, "head": {"sha": "abc"}, "base": {"ref": "main"}}])], both, False),
            ([dict(completed, head_sha="other")], both, False),
            ([completed, dict(completed, run_attempt=2, conclusion="failure")], both, False),
            ([completed], [rust, dict(job, conclusion="skipped")], False),
            ([completed], [job], False),
            ([completed], [job, dict(rust, conclusion="skipped")], False),
            ([completed], [job, dict(rust, conclusion="failure")], False),
            ([completed], [job, dict(rust, head_sha="old")], False),
        ):
            replies = [json.dumps({"workflow_runs": runs}), json.dumps({"jobs": jobs})]
            with self.subTest(runs=runs, jobs=jobs), patch("runner.subprocess.check_output", side_effect=replies):
                if accepted:
                    self.assertEqual(runner.successful_ci("abc", 3, "main")[0], "url")
                else:
                    with self.assertRaises(ValueError):
                        runner.successful_ci("abc", 3, "main")


if __name__ == "__main__":
    unittest.main()
