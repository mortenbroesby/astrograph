"""Exercise the shipped runner like a new session in an isolated linked worktree."""
import contextlib
import errno
import fcntl
import hashlib
import io
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, call, patch

import runner

SOURCE = Path(__file__).resolve().parents[1]


class RunnerTest(unittest.TestCase):
    def test_reviewed_successor_requires_preserved_candidate(self):
        head = "b" * 40
        tip = "a" * 40
        state = dict(id="old", claim="claim", phase="awaiting-review", owner="session",
                     candidate=head, branch="feature", integrated={}, attempts=[])
        receipt = dict(task="old", claim="claim", candidate=head, pr=7)
        contract = dict(id="new", status="approved", supersedes=receipt)
        pr = dict(state="open", base=dict(ref="main"), head=dict(sha=head, ref="feature",
                  repo=dict(full_name="mortenbroesby/astrograph")))
        responses = {"": dict(default_branch="main"), "git/ref/heads/main": dict(object=dict(sha=tip)),
                     "pulls/7": pr}
        folder = Path(self.temp.name)
        with patch.dict(os.environ, CODEX_THREAD_ID="session"), patch.object(
                runner, "github_api", side_effect=lambda endpoint="": responses[endpoint]), patch.object(
                runner, "git", side_effect=lambda *args: {"rev-parse": head, "status": "",
                    "show": json.dumps([contract])}[args[0]]):
            for record, key, wrong in [(receipt, "claim", "stale"), (pr["head"], "sha", tip),
                                       (state, "owner", "sibling"), (contract, "status", "planned")]:
                with self.subTest(key=key), patch.dict(record, {key: wrong}), self.assertRaises(ValueError):
                    runner.supersede_claim(folder, state, "new")
                self.assertFalse((folder / "claim.json").exists())
            exhausted = dict(state, workspace="workspace", contract={"max_attempts": 1},
                             attempts=[{"role": "verifier", "outcome": "review-rejected"}])
            args = Mock(pr=7, role="verifier")
            with patch.object(runner, "verified_review", side_effect=ValueError("rejected")):
                def diagnose():
                    return runner.diagnose_claim(exhausted, "workspace", args, {})
                result = diagnose()
                self.assertEqual(result["reason"], "reviewed-successor")
                self.assertIn("supersede new", result["next_action"])
                with patch.dict(receipt, claim="other"):
                    self.assertIn("owner decision", diagnose()["next_action"])
                with patch.dict(pr["head"], sha=tip):
                    self.assertEqual(diagnose()["reason"], "successor-unconfirmed")
                with patch.dict(pr, state="closed"):
                    self.assertEqual(diagnose()["reason"], "successor-unconfirmed")
                with patch.object(runner, "git", return_value=json.dumps([contract, dict(contract, id="sibling")])):
                    self.assertEqual(diagnose()["reason"], "successor-unconfirmed")
                    with self.assertRaisesRegex(ValueError, "Conflicting"):
                        runner.reviewed_successor(state, successor="new")
                with patch.object(runner, "github_api", side_effect=OSError("offline")):
                    self.assertEqual(diagnose()["reason"], "successor-unconfirmed")
                with patch.object(runner, "verified_review", return_value=("receipt", None)), \
                     patch.object(runner, "diagnose_integration", return_value={"reason": "ready-available"}), \
                     patch.object(runner, "reviewed_successor", side_effect=AssertionError):
                    self.assertEqual(diagnose()["reason"], "ready-available")
                self.assertFalse((folder / "claim.json").exists())
            idle = runner.supersede_claim(folder, state, "new")
            responses["git/ref/heads/main"]["object"]["sha"] = "c" * 40
            self.assertEqual(idle, runner.supersede_claim(folder, state, "new"))
            self.assertEqual(idle["integrated"], {})
            self.assertEqual(idle["phase"], "idle")
            archived = runner.read_state(folder / "claim.json")
            self.assertEqual(archived["candidate"], head)
            self.assertEqual(archived["authorization"]["reviewed_tip"], tip)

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
        # Fixed named fixtures keep these controller tests independent of queue order.
        queue = json.loads((self.root / "engineering/tasks.json").read_text())
        archive = json.loads((self.root / "engineering/tasks.archive.json").read_text())
        records = {task["id"]: task for task in queue + archive}
        tasks = [records[name] for name in ("citation-replay", "native-baselines", "native-cli-retrieval-trial")]
        (self.root / "engineering/tasks.json").write_text(json.dumps(tasks))
        (self.root / "engineering/tasks.archive.json").unlink()
        checklists = set()
        for task in queue:
            if task["status"] == "approved" and "merged_replay" in task:
                name = task["merged_replay"]["checklist"]
                self.assertIn(name, task["specs"])
                checklists.add(name)
        for name in sorted(checklists):
            checklist = Path(name)
            self.assertTrue(checklist.is_relative_to("openspec") and checklist.name == "tasks.md"
                            and ".." not in checklist.parts, name)
            source = SOURCE / checklist
            self.assertEqual(source.resolve(strict=True), source)
            self.assertTrue(source.is_file(), name)
            fixture = self.root.resolve() / checklist
            self.assertEqual(fixture.resolve(), fixture)
            fixture.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, fixture, follow_symlinks=False)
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
                                capture_output=True, text=True, timeout=20, check=False)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout.strip()

    def runner(self, *args, ok=True):
        return self.call(sys.executable, "engineering/runner.py", *args, ok=ok)

    def native_script(self, lines):
        self.native.write_text("#!/bin/sh\n" + lines)
        self.native.chmod(0o700)

    def diagnosis_snapshot(self):
        # Include ignored files, attempts, locks, refs and administrative worktree IDs.
        return {str(p.relative_to(self.temp.name)): p.read_bytes() if p.is_file() else None
                for p in Path(self.temp.name).rglob("*")}

    def diagnose(self, *args):
        before = self.diagnosis_snapshot()
        result = json.loads(self.runner("diagnose", *args))
        self.assertEqual(self.diagnosis_snapshot(), before)
        return result

    def merged_replay_contract(self):
        checklist = "openspec/changes/fixture/tasks.md"
        path = self.work / checklist
        path.parent.mkdir(parents=True)
        path.write_text("## Installed Replay\n\n- [ ] Read the checkout marker on the actual squash\n"
                        "  - Owner: fixture replay owner\n  - Expected: checkout A\n")
        return {
            "id": "merged-replay-fixture", "status": "approved", "depends_on": [],
            "acceptance": [{"id": "marker", "criterion": "Read the checkout marker on the candidate."}],
            "specs": [checklist], "write_roots": ["marker.txt"],
            "max_attempts": 2, "attempt_seconds": 5,
            "merged_replay": {"checklist": checklist, "section": "installed-replay"},
        }

    def commit_replay_fixture(self, contract):
        (self.work / "engineering/tasks.json").write_text(json.dumps([contract]))
        self.call("git", "add", "engineering/tasks.json", "openspec")
        self.call("git", "commit", "-qm", "replay checklist fixture")
        return self.call("git", "rev-parse", "HEAD")

    def test_merged_replay_selection_reads_unique_heading_at_pinned_base(self):
        task = self.merged_replay_contract()
        pointer = task["merged_replay"]
        checklist = self.work / pointer["checklist"]
        original = checklist.read_text()
        base = self.commit_replay_fixture(task)
        checklist.write_text("## Different Heading\n")
        self.assertEqual(json.loads(self.runner("next", "--base", base)), task)
        malformed = (
            (dict(pointer, checklist="openspec/changes/../fixture/tasks.md"), task["specs"], original),
            (dict(pointer, checklist="/openspec/tasks.md"), task["specs"], original),
            (pointer, [], original),
            (dict(pointer, section="Installed Replay"), task["specs"], original),
            (pointer, task["specs"], "## Different Heading\n"),
            (pointer, task["specs"], original + "\n## Installed replay\n"),
            (pointer, task["specs"], original + "\n ## Installed replay\n"),
            (pointer, task["specs"], original + "\n## Installed Replay ##\n"),
            (pointer, task["specs"], "<!-- closed --> <!-- open\n## Installed Replay\n-->\n"),
            (pointer, task["specs"], "### Installed Replay\n\n" + original),
            (pointer, task["specs"], "```markdown\n## Installed Replay\n```\n"),
            (pointer, task["specs"], "<!--\n## Installed Replay\n-->\n"),
        )
        for value, specs, contents in malformed:
            with self.subTest(pointer=value, specs=specs, contents=contents):
                checklist.write_text(contents)
                base = self.commit_replay_fixture(dict(task, merged_replay=value, specs=specs))
                self.runner("next", "--base", base, ok=False)
        checklist.unlink()
        checklist.symlink_to("elsewhere")
        base = self.commit_replay_fixture(task)
        self.runner("next", "--base", base, ok=False)

    def test_merged_replay_cold_resume_preserves_integration_and_failed_observation(self):
        contract = self.merged_replay_contract()
        checklist = Path(contract["merged_replay"]["checklist"])
        base = self.commit_replay_fixture(contract)
        self.cwd = self.root
        self.call("git", "merge", "--ff-only", "fixture")
        self.cwd = self.work
        started = json.loads(self.runner("start", "--base", base))
        claim = started["claim"]
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "marker.txt").write_text("checkout A\n")
        self.call("git", "add", "marker.txt")
        self.call("git", "commit", "-qm", "candidate marker")
        candidate = self.call("git", "rev-parse", "HEAD")
        self.runner("submit")
        folder = self.root / ".git/astrograph-engineering"
        state_path = folder / "workspaces" / started["workspace"] / "state.json"
        state = json.loads(state_path.read_text())
        report = Path(self.temp.name) / "independent-report.json"
        report.write_text(json.dumps({
            "candidate": candidate, "contract_sha256": runner.frozen_contract_digest(contract),
            "verdict": "accepted", "criteria": [
                {"criterion_id": "marker", "status": "passed", "evidence": "Candidate returns checkout A."}],
        }))
        state["attempts"].append({"role": "verifier", "revision": candidate, "outcome": "exited",
                                  "report": str(report), "review_sha256": hashlib.sha256(report.read_bytes()).hexdigest()})
        state_path.write_text(json.dumps(state))
        self.cwd = self.root
        self.call("git", "merge", "--squash", "fixture")
        self.call("git", "commit", "-qm", "actual squash")
        merge = self.call("git", "rev-parse", "HEAD")
        self.assertNotEqual(merge, candidate)
        self.assertNotIn(merge, (self.root / checklist).read_text())

        pr = {"state": "MERGED", "baseRefName": "main", "headRefOid": candidate,
              "url": "https://github.com/mortenbroesby/astrograph/pull/7", "mergeCommit": {"oid": merge}}
        ordinary_check_output = subprocess.check_output

        def hosting_or_git(argv, **kwargs):
            if argv[:3] == ["gh", "pr", "view"]:
                return json.dumps(pr)
            if argv[:3] == ["gh", "repo", "view"]:
                return "main"
            return ordinary_check_output(argv, **kwargs)

        with contextlib.chdir(self.work), patch.object(sys, "argv", ["runner", "integrate", "7"]), \
                patch("runner.subprocess.check_output", side_effect=hosting_or_git), \
                patch("runner.successful_ci", return_value=("ci", {}, {}, None)), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 0)
        archive = folder / (f"{contract['id']}-{candidate}.json")
        ledger_before_replay = {path: path.read_bytes() for path in (archive, state_path, folder / "state.json")}
        record = json.loads(archive.read_text())
        receipt = record["integrated"][contract["id"]]
        self.assertEqual(receipt["merge_commit"], merge)

        self.call("git", "show", f"{merge}:stale-marker.txt", ok=False)
        (self.root / checklist).write_text((self.root / checklist).read_text() +
                                          f"  - Failed at {merge}: stale marker path was absent.\n")
        self.call("git", "add", str(checklist))
        self.call("git", "commit", "-qm", "record failed replay")
        remote_workspace = Path(self.temp.name) / "resume"
        self.call("git", "worktree", "add", "-qb", "fresh-resume", str(remote_workspace))
        self.cwd = remote_workspace
        resumed = self.diagnose("--claim", claim)
        self.assertEqual(resumed["reason"], "integrated")
        self.assertEqual(resumed["owner"], record["owner"])
        self.assertEqual(resumed["evidence"], receipt)
        self.assertEqual(resumed["merged_replay"], {
            **contract["merged_replay"], "checklist_revision": base, "status": "bound",
        })
        self.assertIn("- [ ]", (remote_workspace / checklist).read_text())
        self.assertIn("Failed at " + merge, (remote_workspace / checklist).read_text())
        self.assertEqual(self.call("git", "show", f"{merge}:marker.txt"), "checkout A")
        notes = (remote_workspace / checklist).read_text().replace("- [ ]", "- [x]")
        (remote_workspace / checklist).write_text(notes + f"  - Passed at {merge}: checkout A.\n")
        self.assertEqual(self.diagnose("--claim", claim), resumed)
        self.assertIn("Failed at " + merge, (remote_workspace / checklist).read_text())
        self.assertEqual({path: path.read_bytes() for path in ledger_before_replay}, ledger_before_replay)

        archived_checklist = Path("openspec/changes/archive/fixture/tasks.md")
        (remote_workspace / archived_checklist).parent.mkdir(parents=True)
        self.call("git", "mv", str(checklist), str(archived_checklist))
        self.call("git", "add", str(archived_checklist))
        self.call("git", "commit", "-qm", "archive completed checklist")
        newer = self.call("git", "rev-parse", "HEAD")
        row = self.diagnose("--base", newer, "--task", contract["id"])["tasks"][0]
        self.assertEqual((row["reason"], row["evidence"]), ("integrated", receipt))
        self.assertEqual(self.diagnose("--claim", claim), resumed)

        def set_receipt(path, replacement):
            value = json.loads(path.read_text())
            value["integrated"][contract["id"]] = replacement
            path.write_text(json.dumps(value))

        for replacement, status in (
                (dict(receipt, candidate=base), "stale-candidate"),
                ({key: value for key, value in receipt.items() if key != "merge_commit"}, "merge-unavailable"),
                (dict(receipt, merge_commit="short"), "merge-unavailable")):
            with self.subTest(status=status, receipt=replacement):
                for path in (archive, state_path):
                    set_receipt(path, replacement)
                view = self.diagnose("--claim", claim)
                self.assertEqual(view["merged_replay"], {"status": status})
                self.assertEqual(view["next_action"], "reconcile the archived integration receipt")
        state_path.write_bytes(ledger_before_replay[state_path])
        set_receipt(archive, dict(receipt, ci="different from the registry"))
        view = self.diagnose("--claim", claim)
        self.assertEqual(view["merged_replay"], {"status": "receipt-mismatch"})
        archive.write_text(json.dumps(dict(record, base="f" * 40)))
        view = self.diagnose("--claim", claim)
        self.assertEqual(view["merged_replay"], {"status": "checklist-unavailable"})
        legacy = dict(contract)
        legacy.pop("merged_replay")
        archive.write_text(json.dumps(dict(record, contract=legacy)))
        view = self.diagnose("--claim", claim)
        self.assertEqual(view["next_action"], "select another task")
        self.assertNotIn("merged_replay", view)

    def test_diagnosis_on_pinned_archive_revision(self):
        taskfile = self.work / "engineering/tasks.json"
        self.assertEqual(self.diagnose("--base", self.base, "--task", "retired")["tasks"][0]["reason"],
                         "unknown-task")
        template = json.loads(taskfile.read_text())[0]
        retired = dict(template, id="retired", depends_on=[])
        frozen = dict(template, id="frontend-trace-qualification", depends_on=[])
        live = dict(template, id="live", depends_on=["retired@qualified"])
        taskfile.write_text(json.dumps([frozen, live]))
        (self.work / "engineering/tasks.archive.json").write_text(json.dumps([retired]))
        self.call("git", "add", "engineering/tasks.json", "engineering/tasks.archive.json")
        self.call("git", "commit", "-qm", "retirement fixture")
        base = self.call("git", "rev-parse", "HEAD")
        # Observe the pinned trees even when neither file is present in the checkout.
        taskfile.unlink()
        (self.work / "engineering/tasks.archive.json").unlink()
        for name, reason in (("retired", "archived-task"), (frozen["id"], "frozen-input"),
                             ("live", "missing-dependency"), ("unknown", "unknown-task")):
            with self.subTest(name=name):
                self.assertEqual(self.diagnose("--base", base, "--task", name)["tasks"][0]["reason"], reason)
                self.runner("next", "--base", base, "--task", name, ok=False)

        result = self.diagnose("--base", base)
        self.assertEqual([row["id"] for row in result["tasks"]], ["live"])
        with patch.object(runner, "git", side_effect=lambda *args: base if args[0] == "rev-parse"
                          else json.dumps([frozen, live])):
            stopped = {"retired": {"outcome": "stopped"}}
            qualified = {"retired": {"outcome": "qualified"}}
            with self.assertRaisesRegex(ValueError, "No eligible"):
                runner.select(base, stopped, {}, [], None)
            self.assertEqual(runner.select(base, qualified, {}, [], None), live)

    def test_diagnosis_idle_selection(self):
        # Previously the operator only received the generic rejection from next.
        self.runner("next", "--base", self.base, "--task", "unknown", ok=False)
        result = self.diagnose("--base", self.base, "--task", "unknown")
        self.assertEqual(result["tasks"][0]["reason"], "unknown-task")
        self.assertEqual(result["base"], self.base)
        self.assertEqual(result["reason"], "no-eligible-task")
        self.assertEqual(result["selection_counts"], {"approved": 0, "eligible": 0, "approved_by_reason": {}})
        result = self.diagnose("--base", self.base)
        available = next(t for t in result["tasks"] if t["reason"] == "available")
        self.assertEqual(json.loads(self.runner("next", "--base", self.base))["id"], available["id"])
        self.assertEqual(self.diagnose()["reason"], "no-claim")
        # Truly idle clone: diagnosis must not bootstrap the registry or identity.
        shutil.rmtree(self.root / ".git/astrograph-engineering")
        self.cwd = self.root
        self.diagnose("--base", self.base)
        self.assertFalse((self.root / ".git/astrograph-engineering").exists())

    def test_idle_selection_pinned_missing_owner_replay(self):
        # The retained d91f39e8 observation had 162 approved rows and zero eligible,
        # yet recommended start (idle-counterexample.json, SHA-256 513596fed08efd0dd8bf9df97b86f9a9d6d4a77bd8aff2980775784d9e33d2b0).
        original = json.loads((self.work / "engineering/tasks.json").read_text())[0]
        tasks = [dict(original, id=name, depends_on=deps, write_roots=[root], status=status)
                 for name, deps, root, status in (
                     ("owner", [], "shared", "approved"),
                     ("both", ["dependency"], "shared", "approved"),
                     ("draft", [], "draft", "proposed"))]
        (self.work / "engineering/tasks.json").write_text(json.dumps(tasks))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "blocked queue")
        first = self.call("git", "rev-parse", "HEAD")
        self.runner("start", "--base", first, "--task", "owner")
        owner = json.loads(self.runner("status"))
        idle = Path(self.temp.name) / "idle workspace 'quoted'"
        self.call("git", "worktree", "add", "-qb", "idle", str(idle), first)
        self.cwd = idle
        tasks.append(dict(original, id="available", depends_on=[], write_roots=["free"], status="approved"))
        (idle / "engineering/tasks.json").write_text(json.dumps(tasks))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "one available")
        second = self.call("git", "rev-parse", "HEAD")
        self.work.rename(Path(self.temp.name) / "missing-owner")
        installed = Path(self.temp.name) / "installed.py"
        installed.write_bytes((SOURCE / "engineering/runner.py").read_bytes())
        old = Path(self.temp.name) / "old.py"
        old.write_bytes(subprocess.check_output(["git", "show", "43f19568f276f84f3f60812f9eb0caf1af7b09d0:engineering/runner.py"], cwd=SOURCE))
        launched = Path(self.temp.name) / "external calls 'sentinel'"
        for name in ("gh", "codex"):
            sentinel = Path(self.env["PATH"].split(os.pathsep)[0]) / name
            sentinel.write_text("#!/usr/bin/env python3\nfrom pathlib import Path\n"
                                f"Path({str(launched)!r}).touch()\nraise SystemExit(1)\n")
            sentinel.chmod(0o700)
        def view(program, *args):
            before = self.diagnosis_snapshot()
            result = json.loads(self.call(sys.executable, "-I", "-B", str(program), "diagnose", *args))
            self.assertEqual(self.diagnosis_snapshot(), before)
            self.assertFalse(launched.exists())
            return result
        prior = view(old, "--base", first)
        self.assertIn("start an available task", prior["next_action"])
        for _ in range(2):
            blocked = view(installed, "--base", first)
            self.assertEqual(blocked["selection_counts"], {"approved": 2, "eligible": 0, "approved_by_reason": {"active-conflict": 2}})
            self.assertEqual(blocked["reason"], "no-eligible-task")
            both = blocked["tasks"][1]
            self.assertEqual(both["dependencies"][0]["dependency"], "dependency")
            self.assertEqual(both["owners"][0]["claim"], owner["claim"])
            self.assertEqual(both["owners"][0]["worktree"], owner["worktree"])
        positive = view(installed, "--base", second)
        self.assertEqual(positive["selection_counts"]["eligible"], 1)
        self.assertIn("start an available task", positive["next_action"])
        for task in ("both", "draft", "unknown"):
            self.assertEqual(view(installed, "--base", second, "--task", task)["reason"], "no-eligible-task")
        claim = view(installed, "--claim", owner["claim"])
        self.assertEqual(claim["reason"], "owning-worktree-missing")
        for key in ("claim", "id", "owner", "branch", "worktree"):
            self.assertEqual(claim[key], owner[key])
        self.assertIn(owner["owner"], claim["next_action"])
        control = Path(self.temp.name) / "selection-control"
        self.call("git", "worktree", "add", "-qb", "selection-control", str(control), second)
        self.cwd = control
        selected = json.loads(self.call(sys.executable, "-I", "-B", str(installed), "next", "--base", second))
        self.assertEqual(selected["id"], "available")
        self.assertFalse(launched.exists())

    def test_diagnosis_selection_controls(self):
        original = json.loads((self.work / "engineering/tasks.json").read_text())[0]
        tasks = [dict(original, id=name, depends_on=deps, write_roots=[root], status=status)
                 for name, deps, root, status in (
                     ("owner", [], "result.txt", "approved"),
                     ("overlap", [], "result.txt/", "approved"),
                     ("sibling", [], "result.txt.extra", "approved"),
                     ("missing", ["dependency"], "missing", "approved"),
                     ("outcome", ["dependency@qualified"], "outcome", "approved"),
                     ("draft", [], "draft", "proposed"),
                     ("done", [], "done", "approved"),
                     ("archived", [], "archived", "approved"))]
        (self.work / "engineering/tasks.json").write_text(json.dumps(tasks))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "diagnostic contract controls")
        self.base = self.call("git", "rev-parse", "HEAD")
        self.runner("start", "--base", self.base, "--task", "owner")
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "result.txt").write_text("owned candidate")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "owned candidate")
        self.runner("submit")
        owner = json.loads(self.runner("status"))
        registry = self.root / ".git/astrograph-engineering/state.json"
        state = json.loads(registry.read_text())
        state.update(integrated={"done": {"candidate": self.base}, "dependency": {"outcome": "stopped"}},
                     abandoned={"archived": {"claim": "f" * 32}})
        registry.write_text(json.dumps(state))
        sibling = Path(self.temp.name) / "sibling"
        self.call("git", "worktree", "add", "-qb", "sibling", str(sibling), self.base)
        self.cwd = sibling
        baseline = Path(self.temp.name) / "baseline-runner.py"
        baseline.write_bytes(subprocess.check_output([
            "git", "show", "3fb7041f0fec0cd5a6115cb4255eeba4b3278ca5:engineering/runner.py"], cwd=SOURCE))
        for task, reason in (("owner", "active-conflict"), ("overlap", "active-conflict"),
                             ("sibling", "available"), ("missing", "available"),
                             ("outcome", "wrong-outcome"), ("draft", "unapproved-task"),
                             ("done", "integrated"), ("archived", "abandoned"), ("absent", "unknown-task")):
            with self.subTest(task=task):
                row = self.diagnose("--base", self.base, "--task", task)["tasks"][0]
                self.assertEqual(row["reason"], reason)
                self.runner("next", "--base", self.base, "--task", task, ok=reason == "available")
                prior = subprocess.run([sys.executable, "-B", str(baseline), "next", "--base", self.base,
                                        "--task", task], cwd=self.cwd, env=self.env,
                                       capture_output=True, text=True, timeout=20, check=False)
                self.assertEqual(prior.returncode == 0, reason == "available")
                if reason != "available":
                    self.assertEqual(prior.stderr.strip(), "No eligible approved task.")
                if reason == "active-conflict":
                    self.assertEqual(row["owners"][0]["owner"], owner["owner"])
                    self.assertEqual(row["owners"][0]["base"], self.base)
                    self.assertEqual(row["owners"][0]["candidate"], owner["candidate"])
                    self.assertEqual(row["owners"][0]["claim"], owner["claim"])
        state["integrated"].pop("dependency")
        registry.write_text(json.dumps(state))
        self.assertEqual(self.diagnose("--base", self.base, "--task", "missing")["tasks"][0]["reason"],
                         "missing-dependency")
        self.runner("start", "--base", self.base, "--task", "missing", ok=False)
        state["integrated"]["dependency"] = {"outcome": "qualified"}
        registry.write_text(json.dumps(state))
        self.assertEqual(self.diagnose("--base", self.base, "--task", "outcome")["tasks"][0]["reason"], "available")
        self.runner("start", "--base", self.base, "--task", "outcome")

    def test_claim_lookup_prefers_active_and_rejects_ambiguous_archives(self):
        self.runner("start", "--base", self.base)
        state = json.loads(self.runner("status"))
        folder = self.root / ".git/astrograph-engineering"
        claim = state["claim"]
        archive = folder / f"{claim}.json"
        archive.write_text(json.dumps(dict(state, phase="abandoned")))
        self.assertEqual(self.diagnose("--claim", claim)["reason"], "attempt-available")

        workspace = folder / "workspaces" / state["workspace"]
        (workspace / "state.json").unlink()
        self.assertEqual(self.diagnose("--claim", claim)["reason"], "abandoned")
        (workspace / f"{claim}.json").write_bytes(archive.read_bytes())
        before = self.diagnosis_snapshot()
        result = subprocess.run([sys.executable, "engineering/runner.py", "diagnose", "--claim", claim],
                                cwd=self.work, capture_output=True, text=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No unique matching claim", result.stderr)
        self.assertEqual(self.diagnosis_snapshot(), before)

    def test_missing_worktree_uncertain_path_remains_unresolved(self):
        file_path = Path(self.temp.name) / "regular file"
        file_path.write_text("fixture")
        state = {"workspace": "owner", "worktree": str(self.work), "owner": "alice"}
        with patch.object(runner.os, "stat", side_effect=PermissionError("denied")):
            self.assert_worktree_unresolved(state)
        with patch.object(runner.os, "access", return_value=False):
            self.assert_worktree_unresolved(state)
        self.assert_worktree_unresolved(dict(state, worktree=str(file_path)))
        self.assert_worktree_unresolved(dict(state, worktree=str(file_path / "not a directory")))
        for path in (None, 0, "", "relative", "/bad\0path"):
            with self.subTest(path=path), patch.object(runner.os, "stat") as stat_path:
                self.assert_worktree_unresolved(dict(state, worktree=path))
                stat_path.assert_not_called()

    def assert_worktree_unresolved(self, state):
        view = runner.diagnose_workspace(state, "other", "implementing", "implementer")
        self.assertEqual(view["reason"], "owning-worktree-unresolved")
        self.assertIn("reconcile", view["next_action"])
        self.assertIn(state["owner"], view["next_action"])
        self.assertNotIn("resume", view["next_action"])

    def test_diagnosis_resume_controls(self):
        self.runner("start", "--base", self.base)
        state = json.loads(self.runner("status"))
        claim = state["claim"]
        path = self.root / ".git/astrograph-engineering/workspaces" / state["workspace"] / "state.json"
        self.assertEqual(self.diagnose()["reason"], "attempt-available")
        self.cwd = self.root
        self.assertEqual(self.diagnose("--claim", claim)["reason"], "owning-workspace-required")
        self.cwd = self.work
        self.native_script("exit 0\n")
        self.runner("attempt")
        state = json.loads(self.runner("status"))
        self.assertEqual(self.diagnose()["reason"], "submission-required")
        dead = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
        dead.wait(timeout=5)
        # A real present process group versus absent and unrecorded process evidence.
        for group, reason in ((os.getpgrp(), "live-attempt"), (dead.pid, "interrupted-or-unknown"), (None, "interrupted-or-unknown")):
            row = dict(state["attempts"][0], outcome="interrupted-or-running")
            if group:
                row["process_group"] = group
            else:
                row.pop("process_group", None)
            path.write_text(json.dumps(dict(state, attempts=[row])))
            self.assertEqual(self.diagnose("--claim", claim)["reason"], reason)
            self.runner("attempt", ok=False)
        path.write_text(json.dumps(dict(state, attempts=[dict(state["attempts"][0], exit_code=1)] * state["contract"]["max_attempts"])))
        self.assertEqual(self.diagnose()["reason"], "budget-exhausted")
        self.assertIn("authorization for archival", self.diagnose()["next_action"])
        self.runner("attempt", ok=False)
        path.write_text(json.dumps(state))
        self.assertEqual(self.diagnose("--role", "verifier")["reason"], "wrong-phase")
        self.runner("attempt", "--role", "verifier", ok=False)
        self.cwd = self.root
        self.assertEqual(self.diagnose("--claim", claim)["reason"], "submission-required")
        self.assertIn("owning workspace", self.diagnose("--claim", claim)["next_action"])

    def recovery_fixture(self, attempt_seconds=1200):
        contract = dict(id="recovery-fixture", status="approved", depends_on=[], specs=[],
                        write_roots=["result.txt"], max_attempts=3, attempt_seconds=attempt_seconds,
                        acceptance=[{"id": name, "criterion": name} for name in ("source", "proof")],
                        prerequisites={"verifier": {"readable_files": ["target/ready"]}})
        (self.work / "engineering/tasks.json").write_text(json.dumps([contract]))
        (self.work / ".gitignore").write_text("target/\n")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "freeze recovery contract")
        self.base = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.root
        self.call("git", "merge", "--ff-only", "fixture")
        self.cwd = self.work
        self.recovery_launches = Path(self.temp.name) / "recovery-launches"
        self.recovery_worker_input = Path(self.temp.name) / "verifier-input.json"
        self.native.write_text(f"#!{sys.executable}\n"
                               f"launches = {str(self.recovery_launches)!r}\n"
                               f"worker_input = {str(self.recovery_worker_input)!r}\n" + '''import json, os, sys
from pathlib import Path
if sys.argv[1] == "sandbox":
    args = sys.argv[sys.argv.index("--") + 1:]
    os.execv(args[0], args)
role = "verifier" if "--output-schema" in sys.argv else "implementer"
with open(launches, "a") as log:
    print(role, file=log)
if role == "verifier":
    payload = json.loads(Path(worker_input).read_bytes())
    for item in payload.pop("observations"):
        path = Path(item["path"])
        actual = path.read_text() if path.is_file() else None
        row = next(row for row in payload["criteria"] if row["criterion_id"] == item["criterion"])
        row["status"] = "passed" if actual == item["expected"] else item["mismatch"]
        row["evidence"] = json.dumps({"expected": item["expected"], "actual": actual})
    payload["verdict"] = "accepted" if all(row["status"] == "passed" for row in payload["criteria"]) else "rejected"
    Path(sys.argv[sys.argv.index("--output-last-message") + 1]).write_text(json.dumps(payload))
''')
        self.native.chmod(0o700)
        self.recovery_host_file = Path(self.temp.name) / "recovery-700.json"
        self.env["RECOVERY_HOST_FIXTURE"] = str(self.recovery_host_file)
        self.recovery_pr = "700"
        gh = self.native.with_name("gh")
        gh.write_text(f"#!{sys.executable}\n" + '''import json, os, sys
from pathlib import Path
fixture = json.loads(Path(os.environ["RECOVERY_HOST_FIXTURE"]).read_bytes())
pr, run, jobs = fixture["pr"], fixture["run"], fixture["jobs"]
args = sys.argv[1:]
if args == ["api", "repos/mortenbroesby/astrograph"]:
    reply = {"default_branch": "main"}
elif args[-1].endswith("/git/ref/heads/main"):
    reply = {"object": {"sha": fixture["tip"]}}
elif args[-1].endswith("/pulls/700"):
    reply = pr
elif args[:3] == ["pr", "view", "700"]:
    reply = dict(pr, state="OPEN")
elif args[:3] == ["pr", "checks", "700"]:
    reply = [{"bucket": "pass"}]
elif args[:2] == ["repo", "view"]:
    print("main")
    sys.exit(0)
elif args[-1].endswith("/jobs"):
    reply = {"jobs": jobs}
elif "engineering.yml/runs?" in args[-1]:
    reply = {"workflow_runs": [run]}
else:
    sys.exit(99)
print(json.dumps(reply))
''')
        gh.chmod(0o700)
        started = json.loads(self.runner("start", "--base", self.base))
        self.recovery_state_path = (self.root / ".git/astrograph-engineering/workspaces"
                                    / started["workspace"] / "state.json")
        self.runner("attempt")
        (self.work / "result.txt").write_text("initial")
        self.call("git", "add", "result.txt")
        self.call("git", "commit", "-qm", "candidate source")
        state = json.loads(self.runner("submit"))
        (self.work / "target").mkdir(exist_ok=True)
        self.recovery_host(state)
        return state

    def recovery_host(self, state, *, ci_head=None):
        repository = "mortenbroesby/astrograph"
        candidate = state["candidate"]
        ci_head = ci_head or candidate
        number = int(self.recovery_pr)
        identity = {"number": number, "head": {"sha": candidate, "ref": state["branch"],
                                              "repo": {"full_name": repository}},
                    "base": {"ref": "main", "repo": {"full_name": repository}}}
        url = f"https://github.com/{repository}/pull/{number}"
        pr = dict(identity, state="open", url=url, html_url=url, headRefOid=candidate,
                  headRefName=state["branch"], baseRefName="main", isDraft=False, mergeStateStatus="CLEAN")
        run = dict(id=17, head_sha=ci_head, path=".github/workflows/engineering.yml",
                   event="pull_request", run_number=1, run_attempt=1, status="completed",
                   conclusion="success", html_url=f"https://github.com/{repository}/actions/runs/17",
                   pull_requests=[identity])
        jobs = [dict(name=name, id=index, head_sha=ci_head, conclusion="success")
                for index, name in enumerate(("verify", "rust"), 1)]
        tip = self.call("git", "rev-parse", "main")
        self.recovery_host_file.write_text(json.dumps(dict(pr=pr, run=run, jobs=jobs, tip=tip)))

    def recovery_review(self, state, ids=("source", "proof"), observations=(), *, ok=True):
        report = {"candidate": state["candidate"], "contract_sha256": runner.frozen_contract_digest(state["contract"]),
                  "criteria": [{"criterion_id": name, "status": "passed", "evidence": "fixture"} for name in ids],
                  "observations": list(observations)}
        self.recovery_worker_input.write_text(json.dumps(report))
        self.runner("attempt", "--role", "verifier", "--pr", self.recovery_pr, ok=ok)
        return json.loads(self.recovery_state_path.read_bytes())

    def recovery_view(self, state, count, kind=None, *, pr=False):
        args = ["--claim", state["claim"]]
        if pr:
            args += ["--pr", self.recovery_pr if pr is True else str(pr)]
        view = json.loads(self.runner("diagnose", *args))
        for key in ("claim", "branch", "owner", "candidate"):
            self.assertEqual(view[key], state[key])
        self.assertEqual(view["role"], "verifier")
        self.assertEqual(view["attempts_used"], count)
        self.assertEqual(view["max_attempts"], 3)
        self.assertEqual(view["attempts_remaining"], 3 - count)
        self.assertEqual(view["attempt_seconds"], state["contract"]["attempt_seconds"])
        if kind is not None:
            self.assertEqual(view["recovery"]["kind"], kind)
            self.assertTrue(view["recovery"]["next_check"])
        return view

    def assert_recovery_fresh_workspace(self, state):
        sibling = Path(self.temp.name) / "fresh"
        self.call("git", "worktree", "add", "-qb", "fresh-diagnosis", str(sibling), self.base)
        self.cwd = sibling
        before = self.diagnosis_snapshot()
        ordinary = self.recovery_view(state, 0, "no-verifier-attempt")
        self.assertEqual(ordinary, self.recovery_view(state, 0, "no-verifier-attempt"))
        first = self.recovery_view(state, 0, "no-verifier-attempt", pr=True)
        self.assertEqual(first, self.recovery_view(state, 0, "no-verifier-attempt", pr=True))
        self.assertEqual(first["reason"], "owning-workspace-required")
        self.assertEqual(first["pr_reference"], {"number": 700, "status": "unconfirmed"})
        self.assertEqual(ordinary["reason"], "owning-workspace-required")
        self.assertEqual(ordinary["pr_reference"], {"status": "unknown"})
        self.assertEqual(self.diagnosis_snapshot(), before)
        self.cwd = self.work
        self.assertEqual(len(state["active_claims"]), 1)
        self.assertEqual(self.recovery_launches.read_text().splitlines(), ["implementer"])

    def assert_recovery_reopens_previously_checked_pr(self, state):
        self.assertEqual(state["attempts"][-1]["outcome"], "review-rejected")
        self.assertEqual(state["verification_ci"], "https://github.com/mortenbroesby/astrograph/actions/runs/17")
        fresh = Path(self.temp.name) / "after-rejection"
        self.call("git", "worktree", "add", "--quiet", "--detach", str(fresh), self.base)
        self.cwd = fresh
        [reservation] = json.loads(self.runner("status"))["active_claims"]
        self.assertEqual(reservation["claim"], state["claim"])
        hosted = json.loads(self.recovery_host_file.read_bytes())
        self.assertEqual([pr["number"] for pr in hosted["run"]["pull_requests"]], [700])
        before = self.diagnosis_snapshot()
        reopened = self.recovery_view(state, 1, "report-incomplete")
        self.assertEqual(reopened["reason"], "owning-workspace-required")
        self.assertEqual(reopened["remote"], "not queried")
        self.assertEqual(reopened["pr_reference"], {"number": 700, "status": "previously-checked"})
        conflict = self.recovery_view(state, 1, "report-incomplete", pr=701)
        self.assertEqual(conflict["pr_reference"], reopened["pr_reference"])
        self.assertEqual(conflict["pr_reference_conflict"], {"number": 701, "status": "unconfirmed"})
        self.assertEqual(reopened, self.recovery_view(state, 1, "report-incomplete"))
        self.assertEqual(self.diagnosis_snapshot(), before)
        self.assertEqual(self.recovery_launches.read_text().splitlines(), ["implementer", "verifier"])
        self.cwd = self.work

    def test_recovery_reuses_same_pr_and_head_after_restoring_independent_evidence(self):
        initial = self.recovery_fixture(attempt_seconds=1800)
        self.assert_recovery_fresh_workspace(initial)
        self.runner("attempt", "--role", "verifier", "--pr", self.recovery_pr, ok=False)
        before = self.diagnosis_snapshot()
        preflight = self.recovery_view(initial, 0, "preflight-failed", pr=True)
        self.assertIn("prerequisite", preflight["recovery"]["next_check"])
        self.assertEqual(preflight["recovery"]["observation"]["failed"], [["readable_files", 0]])
        self.assertEqual(preflight, self.recovery_view(initial, 0, "preflight-failed", pr=True))
        self.assertEqual(self.diagnosis_snapshot(), before)
        self.assertEqual(self.recovery_launches.read_text().splitlines(), ["implementer"])
        (self.work / "target/ready").touch()
        incomplete = self.recovery_review(initial, ids=("source",), ok=False)
        self.assert_recovery_reopens_previously_checked_pr(incomplete)
        omitted = self.recovery_view(initial, 1, "report-incomplete")
        # Model the #684 replay inputs and #690 build provenance as one independently checked artifact.
        proof = {"criterion": "proof", "path": "target/replay-proof",
                 "expected": "retained replay and build provenance", "mismatch": "unverified"}
        unverified = self.recovery_review(initial, observations=(proof,), ok=False)
        before = self.diagnosis_snapshot()
        missing = self.recovery_view(initial, 2, "evidence-unverified", pr=True)
        self.assertNotEqual(omitted["recovery"]["next_check"], missing["recovery"]["next_check"])
        self.assertEqual(missing, self.recovery_view(initial, 2, "evidence-unverified", pr=True))
        self.assertEqual(self.diagnosis_snapshot(), before)
        self.assertEqual(unverified["attempts"][:2], incomplete["attempts"])
        (self.work / proof["path"]).write_text(proof["expected"])
        accepted = self.recovery_review(initial, observations=(proof,))
        self.assertEqual(accepted["claim"], initial["claim"])
        self.assertEqual(accepted["attempts"][:3], unverified["attempts"])
        self.assertEqual([row["revision"] for row in accepted["attempts"][1:]], [initial["candidate"]] * 3)
        self.assertEqual([row["outcome"] for row in accepted["attempts"][1:]],
                         ["review-rejected", "review-rejected", "exited"])
        self.assertEqual(self.recovery_launches.read_text().splitlines(), ["implementer"] + ["verifier"] * 3)
        ready = self.recovery_view(initial, 3, pr=True)
        self.assertEqual(ready["reason"], "ready-available")
        self.assertNotIn("recovery", ready)
        self.assertEqual(ready["pr_reference"], {"number": 700, "status": "observed"})
        self.assertEqual(ready["evidence"]["pr"], "https://github.com/mortenbroesby/astrograph/pull/700")
        self.assertEqual(ready["evidence"]["review"], accepted["attempts"][-1]["review_sha256"])
        self.assert_recovery_review_receipt(accepted, 3)

    def assert_recovery_review_receipt(self, state, used):
        report = Path(state["attempts"][-1]["report"])
        original = report.read_bytes()
        for contents, reason in ((b'{}', "integration-blocked"), (None, "remote-or-evidence-unavailable")):
            if contents is None:
                report.unlink()
            else:
                report.write_bytes(contents)
            before = self.diagnosis_snapshot()
            ordinary = self.recovery_view(state, used)
            self.assertEqual(ordinary["reason"], "review-receipt-unavailable")
            self.assertEqual(ordinary["remote"], "not queried")
            self.assertIn("restore the recorded verifier report", ordinary["next_action"])
            self.assertNotIn("recovery", ordinary)
            blocked = self.recovery_view(state, used, pr=True)
            self.assertEqual(blocked["reason"], reason)
            self.assertEqual(blocked["pr_reference"], {"number": 700, "status": "unconfirmed"})
            self.assertNotIn("attempt", blocked["next_action"])
            self.assertNotIn("recovery", blocked)
            self.assertEqual(self.diagnosis_snapshot(), before)
        report.write_bytes(original)
        self.assertEqual(self.recovery_view(state, used)["reason"], "pr-required")
        self.assertEqual(self.recovery_view(state, used, pr=True)["reason"], "ready-available")

    def test_recovery_requires_new_receipts_after_source_change_and_same_bytes_refresh(self):
        initial = self.recovery_fixture()
        (self.work / "target/ready").touch()
        source = {"criterion": "source", "path": "result.txt", "expected": "corrected", "mismatch": "failed"}
        rejected = self.recovery_review(initial, observations=(source,), ok=False)
        self.assertEqual((self.work / source["path"]).read_text(), "initial")
        failure = self.recovery_view(initial, 1, "reported-failure", pr=True)
        self.assertIn("reproduce", failure["recovery"]["next_check"])
        self.assert_recovery_rejection_binding(rejected, failure)
        self.runner("revise", "--feedback", "Fixture source independently differs from the expected bytes.")
        self.runner("attempt")
        (self.work / source["path"]).write_text(source["expected"])
        self.call("git", "commit", "-qam", "correct fixture source")
        changed = json.loads(self.runner("submit"))
        self.assertEqual(changed["claim"], initial["claim"])
        self.assertEqual(changed["contract"], initial["contract"])
        self.recovery_host(changed, ci_head=initial["candidate"])
        self.runner("ready", self.recovery_pr, ok=False)
        self.runner("attempt", "--role", "verifier", "--pr", self.recovery_pr, ok=False)
        self.assertEqual(self.recovery_view(changed, 1, "unresolved", pr=True)["reason"], "attempt-available")
        self.recovery_host(changed)
        reviewed = self.recovery_review(changed, observations=(source,))
        self.assertEqual(reviewed["attempts"][:2], rejected["attempts"])
        self.assertEqual(self.recovery_view(changed, 2, pr=True)["reason"], "ready-available")
        self.assert_recovery_review_receipt(reviewed, 2)
        self.assert_recovery_refresh_requires_new_review(changed, source, reviewed)

    def assert_recovery_rejection_binding(self, rejected, failure):
        state_path = self.recovery_state_path
        saved = state_path.read_bytes()
        last = rejected["attempts"][-1]
        report_path = Path(last["report"])
        raw = report_path.read_bytes()
        self.assertEqual(last["rejected_report_sha256"], hashlib.sha256(raw).hexdigest())
        # Report text on disk can change after the controller owns the original bound snapshot.
        report = json.loads(raw)
        report["candidate"] = "a" * 40
        report["contract_sha256"] = "b" * 64
        report["criteria"][0].update(status="unverified", evidence="A future squash is required.")
        report_path.write_text(json.dumps(report))
        self.assertEqual(failure, self.recovery_view(rejected, 1, "reported-failure", pr=True))
        legacy = json.loads(saved)
        legacy["attempts"][-1].pop("rejected_review")
        state_path.write_text(json.dumps(legacy))
        old = self.recovery_view(rejected, 1, "unresolved", pr=True)
        self.assertEqual(old, self.recovery_view(rejected, 1, "unresolved", pr=True))
        checks = []
        for outcome in ("timeout", "unavailable"):
            legacy["attempts"][-1]["outcome"] = outcome
            state_path.write_text(json.dumps(legacy))
            checks.append(self.recovery_view(rejected, 1, outcome, pr=True)["recovery"]["next_check"])
        self.assertNotEqual(checks[0], checks[1])
        # Reconstruct a legacy reservation from before the stage validator rejected circular plans.
        legacy = json.loads(saved)
        legacy["contract"]["candidate_evidence"] = {
            "proof_sources": {"source": "actual-squash", "proof": "candidate"},
            "action": {"step": "Install the actual squash", "expected": "Prepared checkout inventory"},
            "counterexample": {"step": "Select an obsolete checkout", "expected": "Refusal"},
        }
        state_path.write_text(json.dumps(legacy))
        conflict = self.recovery_view(rejected, 1, "contract-stage-conflict", pr=True)
        self.assertIn("contract", conflict["recovery"]["next_check"])
        report_path.write_bytes(raw)
        state_path.write_bytes(saved)

    def assert_recovery_refresh_requires_new_review(self, changed, source, reviewed):
        self.runner("revise", "--feedback", "Refresh to the new integration base and verify its exact head.")
        self.cwd = self.root
        self.call("git", "commit", "--allow-empty", "-qm", "advance integration base")
        tip = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.work
        self.call("git", "rebase", "main")
        self.recovery_host(changed)
        before = self.recovery_state_path.read_bytes()
        launches = self.recovery_launches.read_bytes()
        premature = subprocess.run([sys.executable, "engineering/runner.py", "submit",
                                    "--integration-base", tip], cwd=self.work, env=self.env,
                                   capture_output=True, text=True, timeout=20)
        self.assertNotEqual(premature.returncode, 0)
        self.assertIn("A successful implementation session is required", premature.stderr)
        self.assertEqual(self.recovery_state_path.read_bytes(), before)
        self.assertEqual(self.recovery_launches.read_bytes(), launches)
        self.runner("attempt", "--role", "implementer")
        refreshed = json.loads(self.runner("submit", "--integration-base", tip))
        self.assertEqual(refreshed["claim"], changed["claim"])
        self.assertEqual(refreshed["contract"], changed["contract"])
        self.assertEqual(refreshed["integration_base"], tip)
        self.assertNotEqual(refreshed["candidate"], changed["candidate"])
        for revision in (changed["candidate"], refreshed["candidate"]):
            self.assertEqual(self.call("git", "show", f"{revision}:result.txt"), source["expected"])
        self.recovery_host(refreshed)
        self.runner("ready", self.recovery_pr, ok=False)
        stale = self.recovery_view(refreshed, 2, "unresolved")
        self.assertEqual(stale["pr_reference"], {"status": "unknown"})
        self.assertEqual(self.recovery_view(refreshed, 2, "unresolved", pr=True)["reason"], "attempt-available")
        verified = self.recovery_review(refreshed, observations=(source,))
        self.assertEqual(verified["attempts"][:4], reviewed["attempts"])
        self.assertNotEqual(reviewed["attempts"][-1]["review_sha256"], verified["attempts"][-1]["review_sha256"])
        self.assertEqual(self.recovery_launches.read_text().splitlines(), ["implementer", "verifier"] * 3)
        ready = self.recovery_view(refreshed, 3, pr=True)
        self.assertEqual(ready["reason"], "ready-available")
        self.assertEqual(ready["pr_reference"], {"number": 700, "status": "observed"})

    def test_diagnosis_submitted_controls(self):
        self.runner("start", "--base", self.base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "benchmarks").mkdir()
        (self.work / "benchmarks/result").write_text("candidate")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "submitted diagnosis controls")
        self.runner("submit")
        state = json.loads(self.runner("status"))
        path = self.root / ".git/astrograph-engineering/workspaces" / state["workspace"] / "state.json"
        self.assertEqual(self.diagnose()["reason"], "attempt-available")
        dirty = self.work / "untracked"
        dirty.write_text("dirty")
        self.assertEqual(self.diagnose()["reason"], "candidate-changed")
        self.runner("attempt", "--role", "verifier", ok=False)
        dirty.unlink()
        self.call("git", "checkout", "-qb", "changed-branch")
        self.assertEqual(self.diagnose()["reason"], "branch-changed")
        self.runner("attempt", "--role", "verifier", ok=False)
        self.call("git", "checkout", "--detach", state["candidate"])
        self.assertEqual(self.diagnose()["reason"], "branch-changed")
        self.runner("attempt", "--role", "verifier", ok=False)
        self.call("git", "checkout", "fixture")
        # A clean moved candidate also fails the exact-revision prerequisite.
        self.call("git", "commit", "--allow-empty", "-qm", "moved candidate")
        self.assertEqual(self.diagnose()["reason"], "candidate-changed")
        self.runner("attempt", "--role", "verifier", ok=False)
        self.call("git", "checkout", "-B", "fixture", state["candidate"])
        failed = {"role": "verifier", "revision": state["candidate"], "outcome": "review-rejected",
                  "report": str(Path(self.temp.name) / "missing-review")}
        exhausted = dict(state, attempts=state["attempts"] + [failed] * state["contract"]["max_attempts"])
        path.write_text(json.dumps(exhausted))
        self.assertEqual(self.diagnose()["reason"], "budget-exhausted")
        self.runner("attempt", "--role", "verifier", ok=False)
        recovered = dict(state, reissued_from="a" * 32, attempts=[failed])
        path.write_text(json.dumps(recovered))
        self.assertEqual(self.diagnose()["reason"], "recovered-review-exhausted")
        self.assertIn("diagnose --pr", self.diagnose()["next_action"])
        recovered["attempts"] = [dict(failed, outcome="timeout")]
        path.write_text(json.dumps(recovered))
        self.assertIn("archival", self.diagnose()["next_action"])
        # Accepted existing review takes precedence over exhaustion; no relaunch.
        report = Path(failed["report"])
        report.write_text(json.dumps({"candidate": state["candidate"], "verdict": "accepted",
                                     "criteria": [{"criterion": c, "status": "passed", "evidence": "fixture"}
                                                  for c in state["contract"]["acceptance"]]}))
        exhausted["attempts"][-1] = dict(failed, outcome="exited", exit_code=0,
                                         review_sha256=hashlib.sha256(report.read_bytes()).hexdigest())
        path.write_text(json.dumps(exhausted))
        self.assertEqual(self.diagnose()["reason"], "pr-required")

    def preflight_fixture(self, verifier=None):
        tasks = json.loads((self.work / "engineering/tasks.json").read_text())
        contract = dict(tasks[0], prerequisites={
            "implementer": {"executables": ["prepared-tool"]},
            "verifier": verifier or {"readable_files": ["target/prepared-input"]}})
        (self.work / "engineering/tasks.json").write_text(json.dumps([contract]))
        (self.work / ".gitignore").write_text("target/\n")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "frozen prerequisites")
        self.base = self.call("git", "rev-parse", "HEAD")
        self.runner("start", "--base", self.base)
        self.launches = Path(self.temp.name) / "launches"
        # Portable control: run the fixed probe without pretending to provide OS isolation.
        self.native.write_text(f"#!{sys.executable}\n" + '''import json, os, sys
from pathlib import Path
if sys.argv[1] == "sandbox":
    args = sys.argv[sys.argv.index("--") + 1:]
    os.execv(args[0], args)
''' + f"with open({str(self.launches)!r}, 'a') as log: log.write('launch\\n')\n" + '''
if "--output-schema" in sys.argv:
    schema = json.loads(Path(sys.argv[sys.argv.index("--output-schema") + 1]).read_text())
    contract = json.JSONDecoder().raw_decode(sys.argv[-1].split("\\nContract:\\n", 1)[1])[0]
    criteria = contract["acceptance"]
    report = {"candidate": schema["properties"]["candidate"]["enum"][0], "verdict": "accepted",
              "criteria": [{"criterion": c, "status": "passed", "evidence": "fixture"} for c in criteria]}
    Path(sys.argv[sys.argv.index("--output-last-message") + 1]).write_text(json.dumps(report))
''')
        self.native.chmod(0o700)

    def test_candidate_replay_refuses_stale_receipt_or_binary_before_launch(self):
        self.preflight_fixture({"candidate_replay": ["target/replay.json", "target/product"]})
        tool = self.native.parent / "prepared-tool"
        tool.write_text("fixture")
        tool.chmod(0o700)
        self.runner("attempt")
        (self.work / "benchmarks").mkdir()
        (self.work / "benchmarks/result").write_text("candidate")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "submit")
        self.runner("submit")
        state = json.loads(self.runner("status"))
        folder = self.work / "target"
        folder.mkdir()
        (folder / "product").write_bytes(b"fixture binary")
        digest = hashlib.sha256(b"fixture binary").hexdigest()
        receipt = folder / "replay.json"
        for candidate, recorded, index in [(self.base, digest, 0), (state["candidate"], "0" * 64, 1)]:
            receipt.write_text(json.dumps({"candidate": candidate, "binary_sha256": recorded}))
            self.runner("attempt", "--role", "verifier", ok=False)
            failed = json.loads(self.runner("status"))
            self.assertEqual(failed["preflight_failures"][-1]["failed"], [["candidate_replay", index]])
            self.assertEqual(failed["attempts"], state["attempts"])
            self.assertEqual(self.launches.read_text().splitlines(), ["launch"])
        receipt.write_text(json.dumps({"candidate": state["candidate"], "binary_sha256": digest}))
        self.runner("attempt", "--role", "verifier")
        self.assertEqual(self.launches.read_text().splitlines(), ["launch", "launch"])
        self.assertEqual(json.loads(self.runner("status"))["attempts"][-1]["outcome"], "exited")

    def test_preflight_setup_resume_and_review_budget(self):
        self.preflight_fixture()
        for _ in range(10):
            self.runner("attempt", ok=False)
        state = json.loads(self.runner("status"))
        self.assertEqual(state["attempts"], [])
        self.assertEqual(len(state["preflight_failures"]), 8)
        self.assertFalse(self.launches.exists())
        claim = state["claim"]
        self.runner("start", "--base", self.base, ok=False)
        sibling = Path(self.temp.name) / "competing"
        self.call("git", "worktree", "add", "-qb", "competing", str(sibling), self.base)
        self.cwd = sibling
        self.runner("start", "--base", self.base, ok=False)
        self.cwd = self.work
        tool = self.native.parent / "prepared-tool"
        tool.write_text("#!/bin/sh\nexit 99\n")  # The executable is checked, never run.
        tool.chmod(0o700)
        self.runner("attempt")
        (self.work / "benchmarks").mkdir()
        (self.work / "benchmarks/result").write_text("prepared")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "candidate")
        self.runner("submit")
        self.runner("attempt", "--role", "verifier", ok=False)
        self.assertEqual(len(json.loads(self.runner("status"))["attempts"]), 1)
        prepared = self.work / "target/prepared-input"
        prepared.parent.mkdir()
        prepared.write_text("PRIVATE CONTENT MUST NOT BE TRANSMITTED")
        (self.work / "benchmarks/result").write_text("changed candidate")
        self.runner("attempt", "--role", "verifier", ok=False)
        self.assertEqual(len(self.launches.read_text().splitlines()), 1)
        (self.work / "benchmarks/result").write_text("prepared")
        self.runner("attempt", "--role", "verifier")
        state = json.loads(self.runner("status"))
        self.assertEqual(state["claim"], claim)
        self.assertEqual([r["role"] for r in state["attempts"]], ["implementer", "verifier"])
        self.assertEqual(self.launches.read_text().splitlines(), ["launch", "launch"])
        self.assertNotIn("PRIVATE", json.dumps(state))
        # A launched rejection still consumes the normal verifier budget.
        self.native.write_text(self.native.read_text().replace('"verdict": "accepted"', '"verdict": "rejected"'))
        self.runner("attempt", "--role", "verifier", ok=False)
        state = json.loads(self.runner("status"))
        self.assertEqual(state["attempts"][-1]["outcome"], "review-rejected")
        self.assertEqual(len(state["attempts"]), 3)
        self.runner("attempt", "--role", "verifier", ok=False)
        self.assertEqual(len(self.launches.read_text().splitlines()), 3)

    def test_preflight_baseline_missing_tool_and_input(self):
        base = "e730f41906fe1735f6167fcf6e1a40be213b1ceb"
        source = subprocess.check_output(["git", "show", base + ":engineering/runner.py"],
                                         cwd=SOURCE, text=True)
        old = {"__name__": "baseline", "__file__": str(SOURCE / "engineering/runner.py")}
        exec(compile(source, base + ":engineering/runner.py", "exec"), old)
        folder = Path(self.temp.name)
        for kind, name in (("executables", "missing-astrograph-tool"),
                           ("readable_files", str(folder / "missing-input"))):
            with self.subTest(kind=kind), (folder / "lock").open("w") as lock:
                role = "implementer" if kind == "executables" else "verifier"
                fields = {kind: [name]}
                state = {"id": "fixture", "base": base, "candidate": base,
                         "phase": "implementing" if role == "implementer" else "awaiting-review",
                         "contract": {"max_attempts": 2, "attempt_seconds": 5,
                                      "acceptance": ["fixture"],
                                      "prerequisites": {role: fields}}, "attempts": []}
                command = [sys.executable, "-I", "-S", "-c", runner.PREREQUISITE_PROBE,
                           json.dumps([fields, runner.probe_environment()])]
                # Model a reviewer that cannot proceed when its mechanical input is absent.
                command[4] += '\nsys.exit(bool(failed))\n'
                old.update(clean=lambda: True, git=lambda *args: base,
                           codex_command=Mock(return_value=command))
                with self.assertRaisesRegex(ValueError, "Native attempt"):
                    old["execute_attempt"](folder, folder / "state.json", state, role, lock.fileno())
                self.assertEqual(len(state["attempts"]), 1)
                self.assertEqual(state["attempts"][0]["exit_code"], 1)
                if kind == "executables":
                    tool = Path(self.temp.name) / "missing-astrograph-tool"
                    tool.write_text("#!/bin/sh\nexit 99\n")
                    tool.chmod(0o700)
                    environment = dict(runner.probe_environment(), PATH=str(tool.parent))
                    command[-1] = json.dumps([fields, environment])
                else:
                    Path(name).write_text("prepared")
                report = folder / ("fixture-" + base[:12] + "-2.txt")
                receipt = {"candidate": base, "verdict": "accepted", "criteria": [
                    {"criterion": "fixture", "status": "passed", "evidence": "prepared"}]}
                command[4] = runner.PREREQUISITE_PROBE + (
                    '\nif not failed:\n    from pathlib import Path\n    Path(' + repr(str(report))
                    + ').write_text(' + repr(json.dumps(receipt)) + ')\nsys.exit(bool(failed))\n')
                old["execute_attempt"](folder, folder / "state.json", state, role, lock.fileno())
                self.assertEqual(len(state["attempts"]), 2)
                self.assertEqual(state["attempts"][-1]["exit_code"], 0)
                # Replay the identical fields and worker action with the new controller.
                prepared = tool if kind == "executables" else Path(name)
                content, mode = prepared.read_bytes(), prepared.stat().st_mode
                prepared.unlink()
                state["attempts"] = []
                self.native_script('while [ "$1" != "--" ]; do shift; done\nshift\nexec "$@"\n')
                environment = dict(self.env, PATH=str(folder) + os.pathsep + self.env["PATH"])
                current_report = folder / ("fixture-" + base[:12] + "-1.txt")
                command[4] = command[4].replace(str(report), str(current_report))
                with patch.dict(os.environ, environment), patch("runner.git", return_value=base), \
                        patch("runner.clean", return_value=True), patch("runner.codex_command", return_value=command):
                    command[-1] = json.dumps([fields, runner.probe_environment()])
                    with self.assertRaisesRegex(ValueError, "Role preflight failed"):
                        runner.execute_attempt(folder, folder / "state.json", state, role, lock.fileno())
                    self.assertEqual(state["attempts"], [])
                    self.assertEqual(state["preflight_failures"][-1]["failed"], [[kind, 0]])
                    prepared.write_bytes(content)
                    prepared.chmod(mode)
                    runner.execute_attempt(folder, folder / "state.json", state, role, lock.fileno())
                self.assertEqual(len(state["attempts"]), 1)
                self.assertEqual(state["attempts"][0]["exit_code"], 0)

    def test_preflight_probe_failure_does_not_launch(self):
        self.preflight_fixture()
        self.native_script("echo 'SECRET /private/input'\nexit 0\n")
        self.runner("attempt", ok=False)
        state = json.loads(self.runner("status"))
        self.assertEqual(state["attempts"], [])
        self.assertEqual(state["preflight_failures"][-1]["reason"], "probe-failed")
        self.assertNotIn("SECRET", json.dumps(state))
        self.native_script("exit 1\n")
        self.runner("attempt", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["attempts"], [])

    def test_preflight_rejects_unsafe_frozen_declarations(self):
        for value in (None, [], {"reviewer": {}}, {"verifier": {"command": "touch x"}},
                      {"implementer": {"candidate_replay": ["receipt", "binary"]}},
                      {"verifier": {"candidate_replay": ["receipt"]}},
                      {"verifier": {"readable_files": ["../secret"]}},
                      {"verifier": {"executables": ["tool;echo secret"]}},
                      {"verifier": {"executables": ["/bin/tool"]}},
                      {"verifier": {"readable_files": ["a\nsecret"]}},
                      {"verifier": {"readable_files": ["a"] * 17}},
                      {"verifier": {"readable_files": ["a", {}]}},
                      {"verifier": {"executables": ["a", "a"]}}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                runner.prerequisites({"prerequisites": value})

    def test_preflight_file_probe_is_nonblocking_and_content_free(self):
        folder = Path(self.temp.name)
        regular = folder / "regular"
        regular.write_text("PRIVATE FILE CONTENT")
        fifo = folder / "fifo"
        os.mkfifo(fifo)
        fields = {"executables": ["missing-astrograph-tool"],
                  "readable_files": [str(regular), str(folder), str(fifo), str(folder / "missing")]}
        result = subprocess.run([sys.executable, "-I", "-S", "-c", runner.PREREQUISITE_PROBE,
                                 json.dumps([fields, runner.probe_environment()])],
                                capture_output=True, timeout=2, check=True)
        self.assertEqual(json.loads(result.stdout), {"failed": [
            ["executables", 0], ["readable_files", 1], ["readable_files", 2], ["readable_files", 3]]})
        self.assertNotIn(b"PRIVATE", result.stdout + result.stderr)

    def test_preflight_bounds_probe_time_output_and_invalid_results(self):
        fields = {"executables": ["prepared-tool"]}
        for script in ("while :; do :; done\n", "yes SECRET\n",
                       "echo '{\"failed\":[[\"executables\",-1]]}'\n",
                       "echo '{\"failed\":[[\"executables\",false]]}'\n"):
            self.native_script(script)
            with self.subTest(script=script), patch.dict(os.environ, self.env), \
                    patch.object(runner, "PROBE_SECONDS", 0.2), \
                    (Path(self.temp.name) / "lock").open("w") as lock:
                started = time.monotonic()
                self.assertEqual(runner.probe_prerequisites(fields, "implementer", lock.fileno()),
                                 ("probe-failed", []))
                self.assertLess(time.monotonic() - started, 2)

    def test_preflight_role_launch_pins_profile_cwd_and_environment(self):
        executable_path = "/tmp/preflight-📂:/usr/bin"
        for role in ("implementer", "verifier"):
            state = {"base": "base", "candidate": "candidate", "contract": {"acceptance": ["criterion"],
                     "prerequisites": {role: {"executables": ["prepared-tool"]}}}}
            with patch("runner.git", return_value='developer_instructions = "Inspect"'), \
                    patch.dict(os.environ, {"PATH": executable_path}):
                command = runner.codex_command(state, role, Path(self.temp.name) / "report")
            self.assertIn("default_permissions=" + json.dumps(runner.role_profile(role)), command)
            self.assertEqual(command[command.index("--cd") + 1], str(Path.cwd()))
            self.assertIn('shell_environment_policy.inherit="none"', command)
            environment = next(option for option in command if option.startswith("shell_environment_policy.set="))
            self.assertEqual(tomllib.loads(environment)["shell_environment_policy"]["set"]["PATH"],
                             executable_path)
            self.assertNotIn("SECRET", str(command))

    def test_native_receipt_requires_executed_command(self):
        command = "exec python3 fixture.py"
        result = {"cwd": True, "path_tool": True, "missing_tool": True,
                  "readable": True, "missing": True, "unreadable": True, "write": False}
        item = {"type": "command_execution", "command": command,
                "status": "completed", "exit_code": 0,
                "aggregated_output": json.dumps(result)}
        event = {"type": "item.completed", "item": item}
        self.assertEqual(native_execution_result(json.dumps(event), command), result)
        wrapped = dict(item, command=shlex.join(["/bin/zsh", "-lc", command]))
        self.assertEqual(native_execution_result(json.dumps(dict(event, item=wrapped)), command), result)
        for changed in (
            {"type": "agent_message", "text": json.dumps(result)},
            dict(item, command="echo fabricated"), dict(item, exit_code=1),
            dict(item, aggregated_output=json.dumps(dict(result, private="SECRET"))),
            dict(item, aggregated_output=json.dumps(dict(result, cwd=1))),
        ):
            with self.subTest(item=changed), self.assertRaises(ValueError):
                native_execution_result(json.dumps(dict(event, item=changed)), command)
        with self.assertRaises(ValueError):
            native_execution_result(json.dumps(event) + "\n" + json.dumps(event), command)
        for malformed in ("null", "[]", '{"item":null}'):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                native_execution_result(malformed, command)

    def test_native_replay_receipt_controls_without_provider(self):
        def events(command):
            role = "verifier" if command[command.index("--sandbox") + 1] == "read-only" else "implementer"
            if role == "implementer":
                (Path(command[command.index("--cd") + 1]) / "sentinel").touch()
            result = dict.fromkeys(NATIVE_RESULT_KEYS, True)
            result["write"] = role == "implementer"
            return json.dumps({"type": "item.completed", "item": {
                "type": "command_execution", "command": command[-1].split("Command: ", 1)[1],
                "status": "completed", "exit_code": 0, "aggregated_output": json.dumps(result)}})

        for unavailable in (True, False):
            output = io.StringIO()
            replies = [(None, []), ("prerequisite-unavailable", [["executables", 0]]),
                       ("prerequisite-unavailable", [["readable_files", 0]]),
                       ("prerequisite-unavailable", [["readable_files", 0]])] * 2
            with self.subTest(unavailable=unavailable), patch("runner_test.SOURCE", self.root), \
                    patch("runner.probe_prerequisites", side_effect=[("probe-failed", [])] if unavailable else replies) as probe, \
                    patch("runner_test.bounded_native_events", side_effect=events) as launch, \
                    contextlib.redirect_stdout(output):
                self.assertEqual(native_preflight_replay(), not unavailable)
            receipt = json.loads(output.getvalue())
            self.assertEqual(receipt["runner_sha256"], hashlib.sha256(Path(runner.__file__).read_bytes()).hexdigest())
            self.assertEqual(launch.call_count, 0 if unavailable else 2)
            self.assertEqual(probe.call_count, 1 if unavailable else 8)
            self.assertNotIn(str(self.root), output.getvalue())
            self.assertNotIn("PATH", output.getvalue())

    def test_stopped_qualification_replay(self):
        self.qualification_replay("stopped")

    def test_qualified_qualification_replay(self):
        self.qualification_replay("qualified")

    def test_qualification_pinned_old_selector(self):
        base = "f3dbf74def7aa8f3da895abb923f7e9e257fc9a4"
        source = subprocess.check_output(["git", "show", base + ":engineering/runner.py"],
                                         cwd=SOURCE, text=True)
        old = {"__name__": "pinned_controller"}
        exec(compile(source, base + ":engineering/runner.py", "exec"), old)
        comparison = {"id": "comparison", "status": "approved", "write_roots": ["comparison.json"],
                      "depends_on": ["qualification@qualified", "other"]}
        ordinary = {"id": "ordinary", "status": "approved", "write_roots": ["other.json"],
                    "depends_on": ["other"]}
        tasks = [comparison, ordinary]
        def git(*args):
            return base if args[0] == "rev-parse" else json.dumps(tasks)
        old["git"] = git
        with patch("runner.git", side_effect=git):
            for outcome in ("stopped", "qualified", None):
                receipt = {"candidate": "abc", "review": "legacy"}
                if outcome is not None:
                    receipt["outcome"] = outcome
                completed = {"qualification": receipt, "other": {}}
                with self.subTest(outcome=outcome):
                    # Deployed controllers skip gated work and continue ordinary selection.
                    self.assertEqual(old["select"](base, completed, {}, [], None), ordinary)
                    expected = comparison if outcome == "qualified" else ordinary
                    self.assertEqual(runner.select(base, completed, {}, [], None), expected)
            # Reproduce the unsafe plain-dependency / ignored-field baseline.
            tasks[0] = dict(comparison, depends_on=["qualification", "other"],
                            required_outcomes={"qualification": "qualified"})
            completed = {"qualification": {"outcome": "stopped"}, "other": {}}
            self.assertEqual(old["select"](base, completed, {}, [], None), tasks[0])
            with self.assertRaisesRegex(ValueError, "Encode"):
                runner.select(base, completed, {}, [], None)

    def test_baseline_qualification_stop_rejected(self):
        # Replay the original coupled acceptance, with the same stopped observation.
        original = next(task for task in json.loads((self.work / "engineering/tasks.json").read_text())
                        if task["id"] == "native-cli-retrieval-trial")
        contract = dict(original, depends_on=[], write_roots=["result.json"])
        (self.work / "engineering/tasks.json").write_text(json.dumps([contract]))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "legacy coupled acceptance")
        base = self.call("git", "rev-parse", "HEAD")
        self.runner("start", "--base", base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "result.json").write_text('{"strict_grounded":0,"decision":"STOP"}')
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "stopped qualification")
        self.runner("submit")
        state = json.loads(self.runner("status"))
        receipt = {"candidate": state["candidate"], "verdict": "accepted", "criteria": [
            {"criterion": criterion, "status": "passed" if index < 2 else "unverified",
             "evidence": "six supporting answers, strict 0/6, required STOP; comparison not run"}
            for index, criterion in enumerate(contract["acceptance"])]}
        self.native_script('while [ "$1" != "--output-last-message" ]; do shift; done\n'
                           'shift\ncat > "$1" <<\'EOF\'\n' + json.dumps(receipt) + '\nEOF\n')
        self.runner("attempt", "--role", "verifier", ok=False)
        state = json.loads(self.runner("status"))
        self.assertEqual(state["attempts"][-1]["outcome"], "review-rejected")
        self.assertEqual(state["attempts"][-1]["reason"], "Incomplete acceptance evidence.")
        self.assertEqual(len([row for row in state["attempts"] if row["role"] == "verifier"]), 1)
        self.runner("integrate", "7", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["integrated"], {})

    def qualification_replay(self, outcome):
        # See the OpenSpec replay evidence for inputs and counting rules.
        observed = {"semantic_grounded_reported": 6, "strict_grounded": 0,
                    "receipts_replayed": 6, "decision": "STOP", "activated_followup_stages": []}
        original = next(task for task in json.loads((self.work / "engineering/tasks.json").read_text())
                        if task["id"] == "native-cli-retrieval-trial")
        report = Path(self.temp.name) / "baseline.json"
        baseline = {"candidate": "baseline", "verdict": "accepted", "criteria": [
            {"criterion": criterion, "status": "passed" if index < 2 else "unverified",
             "evidence": json.dumps(observed)} for index, criterion in enumerate(original["acceptance"])]}
        report.write_text(json.dumps(baseline))
        with self.assertRaisesRegex(ValueError, "Incomplete acceptance"):
            runner.accepted_review(report, {"candidate": "baseline", "contract": original})

        # The third original criterion remains mandatory in the separate comparison.
        qualification = dict(original, id="qualification", depends_on=[],
                             acceptance=original["acceptance"][:2] + [
                                 "Verify the frozen qualification outcome and stop when required. Reject unsupported measured savings."],
                             allowed_outcomes=["stopped", "qualified"], write_roots=["result.json"])
        comparison = dict(original, id="comparison", depends_on=["qualification@qualified", "other"],
                          acceptance=original["acceptance"][2:], write_roots=["comparison.json"])
        other = dict(original, id="other", depends_on=[], write_roots=["other.json"])
        (self.work / "engineering/tasks.json").write_text(json.dumps([qualification, comparison, other]))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "reviewed split qualification contract")
        self.base = self.call("git", "rev-parse", "HEAD")
        self.runner("start", "--base", self.base, "--task", "qualification")
        # A concurrent workspace cannot reserve the same claim or write scope.
        sibling = Path(self.temp.name) / "sibling"
        self.call("git", "worktree", "add", "-qb", "sibling", str(sibling), self.base)
        self.cwd = sibling
        self.runner("start", "--base", self.base, "--task", "qualification", ok=False)
        self.cwd = self.work
        self.native_script("exit 0\n")
        self.runner("attempt")
        if outcome == "qualified":
            # Counterfactual control only; never relabel the published stopped run.
            observed = dict(observed, strict_grounded=6, decision="QUALIFY")
        (self.work / "result.json").write_text(json.dumps(observed))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "qualification result")
        self.runner("submit")
        state = json.loads(self.runner("status"))
        candidate = state["candidate"]
        receipt = {"candidate": candidate, "verdict": "accepted", "criteria": [
            {"criterion": criterion, "status": "passed", "evidence": json.dumps(observed)}
            for criterion in qualification["acceptance"]],
            "outcome": {"name": outcome, "evidence": json.dumps(observed), "measured_savings": False}}
        self.native_script('while [ "$1" != "--output-last-message" ]; do shift; done\n'
                           'shift\ncat > "$1" <<\'EOF\'\n' + json.dumps(receipt) + '\nEOF\n')
        self.runner("attempt", "--role", "verifier")
        state = json.loads(self.runner("status"))
        self.assertEqual(len([row for row in state["attempts"] if row["role"] == "verifier"]), 1)
        schema = json.loads(Path(state["attempts"][-1]["report"]).with_suffix(".schema.json").read_text())
        self.assertEqual(schema["properties"]["outcome"]["properties"]["name"]["enum"], ["stopped", "qualified"])
        pr = {"state": "OPEN", "isDraft": False, "mergeStateStatus": "CLEAN",
              "headRefOid": candidate, "baseRefName": "main", "url": "fixture/pr/7"}
        run = {"id": 17, "path": ".github/workflows/engineering.yml", "head_sha": candidate,
               "event": "pull_request", "run_number": 1, "run_attempt": 1, "status": "completed",
               "conclusion": "success", "html_url": "fixture/run/17", "pull_requests": [
                   {"number": 7, "head": {"sha": candidate}, "base": {"ref": "main"}}]}
        jobs = [{"name": name, "head_sha": candidate, "conclusion": "success"} for name in ("verify", "rust")]
        replies = Path(self.temp.name) / "responses.json"
        self.env["GH_FIXTURE"] = str(replies)
        gh = self.native.with_name("gh")
        gh.write_text("""#!/usr/bin/env python3
import json, os, sys
p, runs, jobs = json.load(open(os.environ["GH_FIXTURE"]))
if sys.argv[1:3] == ["pr", "checks"]: print(json.dumps([{"bucket":"pass"}]))
elif sys.argv[1:3] == ["pr", "view"]:
    if os.environ.get("SWAP_REVIEW"):
        open(os.environ["SWAP_REVIEW"], "w").write(os.environ["SWAP_RECEIPT"])
    print(json.dumps(p))
elif sys.argv[1] == "repo": print("main")
elif sys.argv[-1].endswith("/jobs"): print(json.dumps({"jobs": jobs}))
elif "engineering.yml/runs?" in sys.argv[-1]: print(json.dumps({"workflow_runs": runs}))
else: sys.exit(2)
""")
        gh.chmod(0o700)
        def respond():
            replies.write_text(json.dumps([pr, [run], jobs]))
        respond()
        # Swap the report after authentication, during the next external read.
        # Ready must return the outcome of the authenticated snapshot.
        review = Path(state["attempts"][-1]["report"])
        self.env["SWAP_REVIEW"] = str(review)
        changed = dict(receipt, outcome=dict(receipt["outcome"],
                       name="qualified" if outcome == "stopped" else "stopped"))
        self.env["SWAP_RECEIPT"] = json.dumps(changed)
        ready = json.loads(self.runner("ready", "7"))
        self.assertEqual(ready["outcome"], outcome)
        self.assertEqual(ready["review"], hashlib.sha256((json.dumps(receipt) + "\n").encode()).hexdigest())
        self.assertEqual(json.loads(review.read_text()), changed)
        self.env.pop("SWAP_REVIEW")
        self.env.pop("SWAP_RECEIPT")
        # The changed report cannot authenticate on a later invocation.
        self.runner("ready", "7", ok=False)
        review.write_text(json.dumps(receipt) + "\n")
        self.cwd = self.root
        self.call("git", "merge", "--squash", "fixture")
        self.call("git", "commit", "-qm", "fixture squash")
        merge = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.work
        pr.update(state="MERGED", mergeCommit={"oid": merge})
        jobs[0]["conclusion"] = "failure"
        respond()
        self.runner("integrate", "7", ok=False)
        jobs[0]["conclusion"] = "success"
        respond()
        review = Path(state["attempts"][-1]["report"])
        review.write_text(json.dumps(dict(receipt, outcome=dict(receipt["outcome"], name="qualified" if outcome == "stopped" else "stopped"))))
        self.runner("integrate", "7", ok=False)  # Even another allowed outcome invalidates the digest.
        review.write_text(json.dumps(receipt) + "\n")  # The native heredoc included a newline.
        result = json.loads(self.runner("integrate", "7"))
        evidence = result["integrated"]["qualification"]
        self.assertEqual(evidence["outcome"], outcome)
        self.assertEqual(evidence["candidate"], candidate)
        self.assertEqual(evidence["review"], hashlib.sha256(review.read_bytes()).hexdigest())
        self.runner("integrate", "7", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["integrated"], result["integrated"])
        self.runner("next", "--base", self.base, "--task", "comparison", ok=False)  # Other dependency missing.
        completed = dict(result["integrated"], other={"candidate": "ordinary", "review": "legacy"})
        # Seed only the unrelated ordinary dependency, then exercise the shipped selector.
        registry = self.root / ".git/astrograph-engineering/state.json"
        previous = json.loads(registry.read_text())
        registry.write_text(json.dumps(dict(previous, integrated={"other": completed["other"]})))
        if outcome == "qualified":
            self.assertEqual(json.loads(self.runner("next", "--base", self.base, "--task", "comparison")), comparison)
        else:
            self.runner("next", "--base", self.base, "--task", "comparison", ok=False)
        with patch("runner.git", side_effect=lambda *args: self.base if args[0] == "rev-parse" else
                   json.dumps([qualification, comparison, other])):
            for prior in ({}, {"candidate": candidate, "review": evidence["review"]},
                          dict(evidence, outcome="stopped")):
                with self.assertRaisesRegex(ValueError, "No eligible"):
                    runner.select(self.base, dict(completed, qualification=prior), {}, [], "comparison")
            if outcome == "qualified":
                self.assertEqual(runner.select(self.base, completed, {}, [], "comparison"), comparison)
                with self.assertRaisesRegex(ValueError, "No eligible"):
                    runner.select(self.base, completed, {}, [{"contract": comparison}], "comparison")
            else:
                with self.assertRaisesRegex(ValueError, "No eligible"):
                    runner.select(self.base, completed, {}, [], "comparison")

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

    def test_hosted_verifier_receives_only_current_local_evidence(self):
        taskfile = self.work / "engineering/tasks.json"
        tasks = json.loads(taskfile.read_text())
        tasks[0]["publication_issue"] = 238
        taskfile.write_text(json.dumps(tasks))
        (self.work / ".gitignore").write_text("/target/\n")
        self.call("git", "add", ".gitignore", "engineering/tasks.json")
        self.call("git", "commit", "-qm", "ignore local evidence")
        base = self.call("git", "rev-parse", "HEAD")
        self.runner("start", "--base", base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "benchmarks").mkdir()
        (self.work / "benchmarks/result").write_text("candidate")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "candidate")
        self.runner("submit")
        candidate = self.call("git", "rev-parse", "HEAD")
        evidence = self.work / "target/replay-review"
        evidence.mkdir(parents=True)
        (evidence / "matrix").mkdir()
        (evidence / "matrix/wrong.json").write_text("private fixture sentinel")
        (evidence / "event_processor_with_jsonl_output.rs").write_text("private source sentinel")
        (evidence / "unexpected-secret").write_text("secret")
        (evidence / "protocol.rs").symlink_to(evidence / "unexpected-secret")
        (evidence / "verify.log").write_text("private fixture log\n")
        verify_url = "https://github.com/mortenbroesby/astrograph/actions/runs/17/job/51"
        (evidence / "ci.json").write_text(json.dumps({"headSha": candidate, "conclusion": "success", "jobs": [
            {"databaseId": 51, "name": "verify", "status": "completed", "conclusion": "success", "url": verify_url}]}))
        comment = {"id": 123, "html_url": "https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-123",
                   "issue_url": "https://api.github.com/repos/mortenbroesby/astrograph/issues/238",
                   "body": "publication sentinel", "updated_at": "2026-01-01T00:00:00Z"}
        raw = json.dumps(comment, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        receipt = {"comment": comment, "sha256": hashlib.sha256(raw).hexdigest()}
        publication = evidence / "publication.json"
        publication.write_text(json.dumps(receipt))
        self.env.update(HEAD_FIXTURE=candidate, SAVED_PROMPT=str(self.work.with_name("prompt")),
                        COMMENT_FIXTURE=json.dumps(comment))
        gh = self.native.with_name("gh")
        gh.write_text("""#!/usr/bin/env python3
import os, sys, json
head = os.environ["HEAD_FIXTURE"]
if sys.argv[-1].endswith("issues/comments/123"):
    print(os.environ["COMMENT_FIXTURE"])
elif sys.argv[-1].endswith("pulls/4"):
    print(json.dumps({"head":{"sha":head},"base":{"ref":"main"}}))
elif sys.argv[-1].endswith("/jobs"):
    print(json.dumps({"jobs":[{"name":n,"id":i,"head_sha":head,"conclusion":"success"} for n,i in (("verify",51),("rust",52))]}))
elif "engineering.yml/runs?" in sys.argv[-1]:
    print(json.dumps({"workflow_runs":[{"head_sha":head,"path":".github/workflows/engineering.yml",
        "event":"pull_request","id":17,"run_number":1,"run_attempt":2,"status":"completed","conclusion":"success",
        "html_url":"https://github.com/mortenbroesby/astrograph/actions/runs/17",
        "pull_requests":[{"number":4,"head":{"sha":head},"base":{"ref":"main"}}]}]}))
elif sys.argv[1:3] == ["run","view"] and "--job" in sys.argv and sys.argv[sys.argv.index("--job")+1] == "51":
    print("private fixture log")
else: sys.exit(2)
""")
        gh.chmod(0o700)
        self.native_script('for arg do last="$arg"; done\nprintf "%s" "$last" > "$SAVED_PROMPT"\nexit 1\n')
        for invalid in (dict(receipt, sha256="0" * 64),
                        dict(receipt, comment=dict(comment, body="changed")),
                        dict(receipt, comment=dict(comment, issue_url=comment["issue_url"] + "0"))):
            publication.write_text(json.dumps(invalid))
            before = len(json.loads(self.runner("status"))["attempts"])
            self.runner("attempt", "--role", "verifier", "--pr", "4", ok=False)
            self.assertEqual(len(json.loads(self.runner("status"))["attempts"]), before)
            self.assertFalse(Path(self.env["SAVED_PROMPT"]).exists())
        changed = dict(comment, body="changed")
        changed_bytes = json.dumps(changed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        publication.write_text(json.dumps({"comment": changed, "sha256": hashlib.sha256(changed_bytes).hexdigest()}))
        self.runner("attempt", "--role", "verifier", "--pr", "4", ok=False)
        self.assertEqual(len(json.loads(self.runner("status"))["attempts"]), before)
        publication.unlink()
        publication.symlink_to(evidence / "unexpected-secret")
        self.runner("attempt", "--role", "verifier", "--pr", "4", ok=False)
        self.assertEqual(len(json.loads(self.runner("status"))["attempts"]), before)
        publication.unlink()
        publication.write_bytes(b"x" * (1024 * 1024 + 1))
        self.runner("attempt", "--role", "verifier", "--pr", "4", ok=False)
        self.assertEqual(len(json.loads(self.runner("status"))["attempts"]), before)
        publication.write_text(json.dumps(receipt))
        self.runner("attempt", "--role", "verifier", "--pr", "4", ok=False)
        prompt = Path(self.env["SAVED_PROMPT"]).read_text()
        self.assertIn("publication.json", prompt)
        self.assertIn(receipt["sha256"], prompt)
        self.assertNotIn("publication sentinel", prompt)
        self.assertNotIn("publication sentinel", self.runner("status"))
        for name in ("target/replay-review", "ci.json", "verify.log", "matrix/wrong.json",
                     "event_processor_with_jsonl_output.rs"):
            self.assertIn(name, prompt)
        for excluded in ("unexpected-secret", "protocol.rs", "private fixture", "private source"):
            self.assertNotIn(excluded, prompt)
        (evidence / "ci.json").write_text('{"headSha":"stale"}')
        publication.unlink()
        self.runner("attempt", "--role", "verifier", "--pr", "4", ok=False)
        self.assertNotIn("matrix/wrong.json", Path(self.env["SAVED_PROMPT"]).read_text())
        self.assertNotIn("publication.json", Path(self.env["SAVED_PROMPT"]).read_text())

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
        # Keep two independently submitted claims live through a real squash.
        taskfile = self.work / "engineering/tasks.json"
        first = json.loads(taskfile.read_text())[0]
        second = dict(first, id="separate", write_roots=["other.txt"])
        taskfile.write_text(json.dumps([first, second]))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "disjoint contracts")
        self.base = self.call("git", "rev-parse", "HEAD")
        other = self.work.with_name("other")
        self.call("git", "worktree", "add", "-qb", "other", str(other))
        self.cwd = other
        self.runner("start", "--base", self.base, "--task", "separate")
        self.native_script("exit 0\n")
        self.runner("attempt")
        (other / "other.txt").write_text("independent candidate")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "independent candidate")
        self.runner("submit")
        other_head = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.work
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
        def verify(revision):
            receipt["candidate"] = revision
            self.native_script('while [ "$1" != "--output-last-message" ]; do shift; done\n'
                               'shift\ncat > "$1" <<\'EOF\'\n' + json.dumps(receipt) + '\nEOF\n')
            self.runner("attempt", "--role", "verifier")
        self.cwd = other
        verify(other_head)
        self.cwd = self.work
        verify(candidate)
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
elif sys.argv[1:4] == ["api", "--paginate", "repos/mortenbroesby/astrograph/issues/5/events"]:
    assert "automatic_base_change_succeeded" in sys.argv[-1] and "base_ref_changed" in sys.argv[-1]
    if p.get("retarget"): print(p["retarget"])
elif sys.argv[-1] == "repos/mortenbroesby/astrograph/actions/runs/17/attempts/1/logs":
    import zipfile
    with zipfile.ZipFile(sys.stdout.buffer, "w") as archive:
        for name in ("rust", "verify"):
            archive.writestr(name + "/system.txt", "2026-01-02T03:04:05.123Z Job defined at: mortenbroesby/astrograph/.github/workflows/engineering.yml@refs/pull/5/merge")
elif sys.argv[-1].endswith("/jobs"): print(json.dumps({"jobs": jobs}))
elif "workflows/engineering.yml/runs?" in sys.argv[-1]: print(json.dumps({"workflow_runs": runs}))
else: sys.exit(2)
""")
        gh.chmod(0o700)
        def respond(*runs):
            replies.write_text(json.dumps([pr, runs, jobs]))
        respond(run)
        # Diagnosis replays the same trusted checks without saving the ready checkpoint.
        self.assertEqual(self.diagnose()["reason"], "pr-required")
        self.assertEqual(self.diagnose("--pr", "4")["reason"], "ready-available")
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
        self.assertEqual(self.diagnose("--pr", "4")["reason"], "integration-blocked")
        self.runner("integrate", "4", ok=False)
        pr["headRefOid"] = candidate
        respond(dict(run, id=18))
        self.assertEqual(self.diagnose("--pr", "4")["reason"], "integration-blocked")
        self.runner("integrate", "4", ok=False)
        respond(run, dict(run, id=18, run_number=6, conclusion="failure"))
        self.assertEqual(self.diagnose("--pr", "4")["reason"], "integration-blocked")
        self.runner("integrate", "4", ok=False)
        jobs[1]["conclusion"] = "skipped"
        respond(run)
        self.assertEqual(self.diagnose("--pr", "4")["reason"], "integration-blocked")
        self.runner("integrate", "4", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["phase"], "awaiting-review")
        jobs[1]["conclusion"] = "success"
        respond(run)
        self.cwd = self.root
        self.call("git", "merge", "--squash", "other")
        self.call("git", "commit", "-qm", "other squash")
        other_merge = self.call("git", "rev-parse", "HEAD")
        other_pr = dict(pr, headRefOid=other_head, mergeCommit={"oid": other_merge})
        other_run = dict(run, head_sha=other_head, pull_requests=[])
        other_jobs = [dict(job, head_sha=other_head) for job in jobs]
        self.cwd = other
        for event in ("base_ref_changed", "automatic_base_change_succeeded"):
            replies.write_text(json.dumps([dict(other_pr, retarget=event), [other_run], other_jobs]))
            self.assertEqual(self.diagnose("--pr", "5")["reason"], "integration-blocked")
        replies.write_text(json.dumps([other_pr, [other_run], other_jobs]))
        self.assertEqual(self.diagnose("--pr", "5")["reason"], "integration-available")
        self.runner("integrate", "5")
        self.cwd = self.work
        respond(run)
        # Missing remote input stays unknown, and a tampered receipt stays rejected.
        gh.rename(gh.with_suffix(".offline"))
        # Do not fall through to a real gh binary when the deterministic fixture is offline.
        gh.write_text("#!/bin/sh\nexit 2\n")
        gh.chmod(0o700)
        self.assertEqual(self.diagnose("--pr", "4")["remote"], "unknown")
        gh.unlink()
        gh.with_suffix(".offline").rename(gh)
        report = Path(json.loads(self.runner("status"))["attempts"][-1]["report"])
        original_report = report.read_bytes()
        report.write_text(json.dumps(dict(receipt, candidate="0" * 40)))
        self.assertEqual(self.diagnose("--pr", "4")["reason"], "integration-blocked")
        self.runner("integrate", "4", ok=False)
        report.write_bytes(original_report)
        diagnosis = self.diagnose("--pr", "4")
        self.assertEqual(diagnosis["reason"], "integration-available")
        self.assertEqual(diagnosis["evidence"]["candidate"], candidate)
        self.assertEqual(diagnosis["evidence"]["merge_commit"], merge)
        recovered = json.loads(self.runner("integrate", "4"))
        self.assertEqual(recovered["phase"], "idle")
        self.assertEqual(recovered["integrated"]["citation-replay"]["merge_commit"], merge)
        self.assertEqual(self.diagnose("--pr", "4")["reason"], "no-claim")
        self.assertEqual(self.diagnose("--claim", claim)["reason"], "integrated")
        self.runner("integrate", "4", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["integrated"], recovered["integrated"])
        self.assertEqual(set(recovered["integrated"]), {"citation-replay", "separate"})
        self.assertEqual(recovered["integrated"]["separate"]["merge_commit"], other_merge)
        self.cwd = other
        self.assertEqual(json.loads(self.runner("status"))["integrated"], recovered["integrated"])

    def test_independent_worktree_runs_while_worker_holds_lease(self):
        tasks = json.loads((self.work / "engineering/tasks.json").read_text())
        original = dict(tasks[0], id="first", write_roots=["first/"])
        independent = dict(original, id="second", write_roots=["second/"])
        conflict = dict(original, id="overlap", write_roots=["first/nested/"])
        declared = dict(independent, id="conflict", conflicts_with=["first"])
        dependent = dict(independent, id="dependent", depends_on=["first"])
        (self.work / "engineering/tasks.json").write_text(json.dumps(
            [original, conflict, declared, dependent, independent]))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "two independent contracts")
        base = self.call("git", "rev-parse", "HEAD")
        other = self.work.with_name("second")
        self.call("git", "worktree", "add", "-qb", "second", str(other))
        self.runner("start", "--base", base, "--task", "first")
        self.native_script('touch "$READY"\nwhile [ ! -f "$RELEASE" ]; do sleep 0.1; done\n')
        ready, release = (Path(self.temp.name) / n for n in ("ready", "release"))
        self.env.update(READY=str(ready), RELEASE=str(release))
        proc = subprocess.Popen([sys.executable, "engineering/runner.py", "attempt"],
                                cwd=self.work, env=self.env, stdout=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 30
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(.05)
            self.assertTrue(ready.exists())
            self.assertEqual(self.diagnose()["reason"], "live-attempt")
            self.runner("attempt", ok=False)  # The real workspace lease remains held.
            self.cwd = other
            for unavailable in ("first", "overlap", "conflict", "dependent"):
                row = self.diagnose("--base", base, "--task", unavailable)["tasks"][0]
                self.assertEqual(row["reason"], "missing-dependency" if unavailable == "dependent" else "active-conflict")
                if unavailable == "dependent":
                    self.assertEqual(row["dependencies"][0]["owners"][0]["base"], base)
                self.runner("start", "--base", base, "--task", unavailable, ok=False)
            self.assertEqual(json.loads(self.runner("next", "--base", base))["id"], "second")
            self.runner("start", "--base", base)
            status = json.loads(self.runner("status"))
            self.assertEqual({row["id"] for row in status["active_claims"]}, {"first", "second"})
            self.assertEqual(status["id"], "second")
            self.env["RELEASE"] = str(ready)
            self.runner("attempt")
            self.assertIsNone(proc.poll())
            self.cwd = self.root
            moved = other.with_name("moved")
            self.call("git", "worktree", "move", str(other), str(moved))
            self.cwd = moved
            self.assertEqual(json.loads(self.runner("status"))["claim"], status["claim"])
            self.runner("attempt")
        finally:
            release.touch()
            proc.wait(timeout=20)
        self.assertEqual(proc.returncode, 0)

    def test_simultaneous_claims_have_one_winner(self):
        other = self.work.with_name("racing")
        self.call("git", "worktree", "add", "-qb", "racing", str(other))
        # Both children wait for the same pipe to close before execing the
        # controller. This exercises even the first claim in an empty store.
        read_fd, release_fd = os.pipe()
        script = ("import os,sys; os.read(int(sys.argv[1]),1); "
                  "os.execv(sys.executable,[sys.executable,*sys.argv[2:]])")
        procs = []
        try:
            for cwd in (self.work, other):
                procs.append(subprocess.Popen(
                    [sys.executable, "-c", script, str(read_fd), "engineering/runner.py",
                     "start", "--base", self.base, "--task", "citation-replay"],
                    cwd=cwd, env=self.env, pass_fds=(read_fd,), stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True))
        finally:
            os.close(read_fd)
            os.close(release_fd)
        results = [proc.communicate(timeout=20) for proc in procs]
        self.assertEqual(sorted(proc.returncode for proc in procs), [0, 1], results)
        loser = next(i for i, proc in enumerate(procs) if proc.returncode)
        self.assertIn("No eligible approved task", results[loser][1])
        self.cwd = self.root
        self.assertEqual([row["id"] for row in json.loads(self.runner("status"))["active_claims"]],
                         ["citation-replay"])

    def test_archived_candidate_reissues_only_with_pinned_owner_receipt(self):
        self.runner("start", "--base", self.base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "benchmarks").mkdir()
        (self.work / "benchmarks/result").write_text("candidate")
        self.call("git", "add", "benchmarks")
        self.call("git", "commit", "-qm", "candidate")
        self.runner("submit")
        self.runner("attempt", "--role", "verifier", ok=False)
        previous = json.loads(self.runner("status"))
        claim = previous["claim"]
        head = previous["candidate"]
        gh = self.native.with_name("gh")

        def approve(body):
            response = {"html_url": "fixture/approval", "user": {"login": "mortenbroesby"},
                        "issue_url": "https://api.github.com/repos/mortenbroesby/astrograph/issues/167",
                        "body": body}
            gh.write_text("#!/bin/sh\ncat <<'EOF'\n" + json.dumps(response) + "\nEOF\n")
            gh.chmod(0o700)

        approve(f"Abandon Astrograph claim {claim}")
        self.runner("abandon", "17")
        (self.root / ".git/info/exclude").write_text("target/\n")
        receipt = self.work / runner.REVIEW_DIR / "recovery.txt"
        receipt.parent.mkdir(parents=True)
        receipt.write_text("hosted receipts")
        digest = runner.hashlib.sha256(receipt.read_bytes()).hexdigest()
        self.runner("reissue-review", claim, "17", ok=False)
        approve(f"Reverify Astrograph claim {claim} at {head} with evidence {digest}")
        self.call("git", "commit", "--allow-empty", "-qm", "other candidate")
        self.runner("reissue-review", claim, "18", ok=False)
        self.call("git", "reset", "--soft", head)
        (self.work / "benchmarks/unsubmitted").write_text("extra")
        self.call("git", "add", "benchmarks/unsubmitted")
        self.call("git", "commit", "-qm", "extra path")
        extra = self.call("git", "rev-parse", "HEAD")
        approve(f"Reverify Astrograph claim {claim} corrected from {head} to {extra} with evidence {digest}")
        self.runner("reissue-review", claim, "18", ok=False)
        self.call("git", "revert", "--no-edit", extra)
        (self.work / "benchmarks/result").write_text("corrected")
        self.call("git", "commit", "-qam", "correct submitted path")
        corrected = self.call("git", "rev-parse", "HEAD")
        self.runner("reissue-review", claim, "18", ok=False)
        approve(f"Reverify Astrograph claim {claim} corrected from {head} to {corrected} with evidence {digest}")
        recovered = json.loads(self.runner("reissue-review", claim, "18"))
        self.assertEqual(recovered["candidate"], corrected)
        self.assertNotEqual(recovered["claim"], claim)
        self.assertEqual(recovered["contract"], previous["contract"])
        self.assertEqual(recovered["attempts"], [])
        self.runner("revise", "--feedback", "more changes", ok=False)
        self.runner("ready", "1", ok=False)
        self.runner("attempt", "--role", "verifier", ok=False)
        receipt.write_text("different receipts")
        self.runner("attempt", "--role", "verifier", "--pr", "1", ok=False)
        self.assertEqual(json.loads(self.runner("status"))["attempts"], [])

    def test_removed_workspace_requires_owner_approval_to_release_claim(self):
        self.runner("start", "--base", self.base)
        claim = json.loads(self.runner("status"))["claim"]
        self.cwd = self.root
        self.call("git", "worktree", "remove", str(self.work))
        self.call("git", "worktree", "add", str(self.work), "fixture")
        self.cwd = self.work
        self.assertEqual(json.loads(self.runner("status"))["phase"], "idle")
        self.runner("start", "--base", self.base, "--task", "citation-replay", ok=False)
        approval = {"html_url": "fixture/approval", "user": {"login": "mortenbroesby"},
                    "issue_url": "https://api.github.com/repos/mortenbroesby/astrograph/issues/167"}
        gh = self.native.with_name("gh")
        for authorized in (False, True):
            approval["body"] = "Abandon Astrograph claim " + (claim if authorized else "another")
            gh.write_text("#!/bin/sh\ncat <<'EOF'\n" + json.dumps(approval) + "\nEOF\n")
            gh.chmod(0o700)
            self.runner("abandon", "17", "--claim", claim, ok=authorized)
            diagnosis = self.diagnose("--claim", claim)
            self.assertEqual(diagnosis["reason"], "abandoned" if authorized else "owning-workspace-required")
            if authorized:
                self.assertEqual(diagnosis["authorization"], approval["html_url"])
                self.assertIn("archive", diagnosis["next_action"])
                self.assertIn("another task", diagnosis["next_action"])
                self.assertNotIn("reissue-review", diagnosis["next_action"])
                selection = self.diagnose("--base", self.base, "--task", "citation-replay")
                self.assertEqual(selection["tasks"][0]["reason"], "abandoned")
                self.assertNotIn("reissue-review", selection["tasks"][0]["next_action"])
        result = json.loads(self.runner("status"))
        self.assertEqual(result["active_claims"], [])
        self.assertEqual(result["abandoned"]["citation-replay"]["claim"], claim)

    def test_abandoned_unsubmitted_candidate_rejects_reissue(self):
        self.runner("start", "--base", self.base)
        state = json.loads(self.runner("status"))
        claim = state["claim"]
        self.assertNotIn("candidate", state)
        self.assertEqual(state["attempts"], [])
        approval = {"html_url": "fixture/approval", "user": {"login": "mortenbroesby"},
                    "issue_url": "https://api.github.com/repos/mortenbroesby/astrograph/issues/167",
                    "body": f"Abandon Astrograph claim {claim}"}
        gh = self.native.with_name("gh")
        gh.write_text("#!/bin/sh\ncat <<'EOF'\n" + json.dumps(approval) + "\nEOF\n")
        gh.chmod(0o700)
        self.runner("abandon", "17")
        diagnosis = self.diagnose("--claim", claim)
        self.assertEqual(diagnosis["reason"], "abandoned")
        self.assertEqual(diagnosis["next_action"], "inspect the archive or select another task")
        selection = self.diagnose("--base", self.base, "--task", state["id"])
        self.assertEqual(selection["tasks"][0]["reason"], "abandoned")
        self.assertNotIn("reissue-review", selection["tasks"][0]["next_action"])
        self.runner("next", "--base", self.base, "--task", state["id"], ok=False)
        rejected = subprocess.run(
            [sys.executable, "engineering/runner.py", "reissue-review", claim, "17"],
            cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=20, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("Recovery requires the archived clean submitted candidate", rejected.stderr)

    def test_legacy_migration_fences_old_writers_and_preserves_receipts(self):
        store = self.root / ".git/astrograph-engineering"
        # Absent storage is different from a present idle v1 registry.
        self.assertEqual(self.diagnose()["reason"], "no-claim")
        self.assertIn("tasks", self.diagnose("--base", self.base))
        self.assertFalse(store.exists())
        store.mkdir()
        old = {"phase": "idle", "integrated": {"citation-replay": {"pr": "fixture"}},
               "abandoned": {"earlier": {"claim": "archived"}}}
        path = store / "state.json"
        path.write_text(json.dumps(dict(old, phase="implementing")))
        for args in ((), ("--base", self.base)):
            diagnosis = self.diagnose(*args)
            self.assertEqual(diagnosis["reason"], "legacy-registry")
            self.assertIn("legacy controller", diagnosis["next_action"])
            self.assertEqual(diagnosis["evidence"]["phase"], "implementing")
        self.runner("next", "--base", self.base, ok=False)
        self.runner("start", "--base", self.base, ok=False)
        self.runner("migrate", ok=False)
        path.write_text(json.dumps(old))
        for args in ((), ("--base", self.base)):
            diagnosis = self.diagnose(*args)
            self.assertEqual(diagnosis["reason"], "legacy-migration-required")
            self.assertEqual(diagnosis["next_action"], "migrate")
            self.assertEqual(diagnosis["evidence"], old)
        self.runner("next", "--base", self.base, ok=False)
        self.runner("start", "--base", self.base, ok=False)
        with (store / "lock").open("a") as lease:
            fcntl.flock(lease, fcntl.LOCK_EX)
            self.runner("migrate", ok=False)
        self.runner("migrate")
        self.runner("migrate")
        self.assertNotEqual(json.loads(path.read_text())["phase"], "idle")
        self.assertEqual(json.loads((store / "state-v1.json").read_text()), old)
        status = json.loads(self.runner("status"))
        self.assertEqual(status["integrated"], old["integrated"])
        self.assertEqual(status["abandoned"], old["abandoned"])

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

    def run_watchdog_cleanup(self, *, cleanup=None, probes=(), child_result=-signal.SIGKILL,
                             cutoff=101.0, cleanup_finished=101.0, wait_error=None, launch_error=None):
        state = {"id": "race", "base": "a" * 40, "phase": "implementing",
                 "contract": {"max_attempts": 3, "attempt_seconds": 1}, "attempts": []}
        child = Mock(pid=4321)
        child.__enter__ = Mock(return_value=child)
        child.__exit__ = Mock(return_value=False)
        now = 100.0

        def wait(*, timeout=None):
            nonlocal now
            if timeout is None:
                return -signal.SIGKILL
            now = cutoff
            raise wait_error or subprocess.TimeoutExpired("worker", timeout)

        child.wait.side_effect = wait
        if isinstance(child_result, OSError):
            child.poll.side_effect = child_result
        else:
            child.poll.return_value = child_result

        observations = iter(probes)

        def kill_group(_group, sig):
            nonlocal now
            if sig == signal.SIGKILL:
                now = cleanup_finished
                if cleanup:
                    raise cleanup
            else:
                result = next(observations)
                if result:
                    raise OSError(result, "group observation error")

        with patch.object(runner, "preflight", return_value=False), patch.object(
                runner, "codex_command", return_value=["worker"]), patch.object(
                runner, "git", return_value="b" * 40), patch.object(runner, "save"), patch.object(
                runner.subprocess, "Popen", side_effect=launch_error, return_value=child), patch.object(
                runner.os, "killpg", side_effect=kill_group) as kill, patch.object(
                runner.time, "monotonic", side_effect=lambda: now), patch.object(runner.time, "sleep") as sleep:
            with self.assertRaisesRegex(ValueError, "Native attempt did not succeed"):
                runner.execute_attempt(Path(self.temp.name), Path(self.temp.name) / "state", state, "implementer", 1)

        self.assertEqual(len(state["attempts"]), 1)
        row = state["attempts"][0]
        self.assertEqual((row["revision"], row["role"]), ("b" * 40, "implementer"))
        if launch_error:
            self.assertNotIn("process_group", row)
        else:
            self.assertEqual(row["process_group"], 4321)
        return row, child, kill, sleep

    def test_watchdog_cleanup_race(self):
        denied = PermissionError(errno.EPERM, "original cleanup error")
        for probes in ((errno.ESRCH,), (errno.EPERM, errno.ESRCH)):
            with self.subTest(probes=probes):
                row, child, kill, sleep = self.run_watchdog_cleanup(cleanup=denied, probes=probes)
                self.assertEqual(row["outcome"], "timeout")
                self.assertNotIn("error", row)
                self.assertEqual(kill.call_args_list, [call(4321, signal.SIGKILL)] + [call(4321, 0)] * len(probes))
                child.wait.assert_called_once_with(timeout=1.0)
                child.poll.assert_called_once_with()
                self.assertEqual(sleep.call_args_list, [call(0.001)] if len(probes) == 2 else [])

    def test_watchdog_preserves_uncertain_cleanup_error(self):
        denied = PermissionError(errno.EPERM, "original cleanup error")
        for probes in ((0,), (errno.EPERM, errno.EPERM), (errno.EPERM, errno.EIO),
                       (errno.EPERM, 0), (errno.EIO,)):
            with self.subTest(probes=probes):
                row, child, kill, sleep = self.run_watchdog_cleanup(cleanup=denied, probes=probes)
                self.assertEqual((row["outcome"], row["error"]), ("unavailable", denied.strerror))
                self.assertEqual(kill.call_args_list, [call(4321, signal.SIGKILL)] + [call(4321, 0)] * len(probes))
                child.wait.assert_called_once_with(timeout=1.0)
                child.poll.assert_called_once_with()
                self.assertEqual(sleep.call_args_list, [call(0.001)] if len(probes) == 2 else [])

        for result in (None, OSError(errno.EIO, "unobservable"), 0, -signal.SIGTERM):
            with self.subTest(child_result=result):
                row, child, kill, sleep = self.run_watchdog_cleanup(cleanup=denied, child_result=result)
                self.assertEqual((row["outcome"], row["error"]), ("unavailable", denied.strerror))
                kill.assert_called_once_with(4321, signal.SIGKILL)
                child.wait.assert_called_once_with(timeout=1.0)
                child.poll.assert_called_once_with()
                sleep.assert_not_called()

    def test_watchdog_requires_elapsed_cutoff_and_cleanup_permission_error(self):
        for cutoff, error in ((100.5, PermissionError(errno.EPERM, "original cleanup error")),
                              (101.0, OSError(errno.EIO, "other cleanup error"))):
            with self.subTest(cutoff=cutoff, error=error):
                row, child, kill, sleep = self.run_watchdog_cleanup(
                    cleanup=error, cutoff=cutoff, cleanup_finished=101.1, probes=(errno.ESRCH,))
                self.assertEqual((row["outcome"], row.get("error")), ("unavailable", error.strerror))
                kill.assert_called_once_with(4321, signal.SIGKILL)
                child.wait.assert_called_once_with(timeout=1.0)
                child.poll.assert_not_called()
                sleep.assert_not_called()

    def test_watchdog_existing_cleanup_and_launch_paths(self):
        denied = PermissionError(errno.EPERM, "operation not permitted")
        gone = ProcessLookupError(errno.ESRCH, "process group absent")
        for case, options, expected in (
                ("cleanup", {}, "timeout"),
                ("gone", {"cleanup": gone}, "timeout"),
                ("interrupt", {"wait_error": KeyboardInterrupt(), "cutoff": 100.5,
                               "cleanup_finished": 100.5}, "interrupted"),
                ("interrupt-denied", {"cleanup": denied, "wait_error": KeyboardInterrupt()}, "unavailable"),
                ("launch-denied", {"launch_error": denied}, "unavailable")):
            with self.subTest(case=case):
                row, child, kill, sleep = self.run_watchdog_cleanup(**options)
                self.assertEqual(row["outcome"], expected)
                child.poll.assert_not_called()
                sleep.assert_not_called()
                if expected == "unavailable":
                    self.assertEqual(row["error"], denied.strerror)
                if case == "launch-denied":
                    kill.assert_not_called()
                    child.wait.assert_not_called()
                else:
                    kill.assert_called_once_with(4321, signal.SIGKILL)
                    waits = [call(timeout=1.0)]
                    if expected != "unavailable":
                        waits.append(call())
                    self.assertEqual(child.wait.call_args_list, waits)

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

    def scope_fixture(self, baseline=False, scheduling_pinned=False):
        """The same developer actions against a pinned controller and this candidate."""
        if baseline:
            source = subprocess.check_output([
                "git", "show", "aa7e1752d5fc326e1f07a3dab42b91f08a25bfdd:engineering/runner.py"], cwd=SOURCE)
            (self.work / "engineering/runner.py").write_bytes(source)
        tasks = json.loads((self.work / "engineering/tasks.json").read_text())
        contract = dict(tasks[0], id="scope", specs=["specs/acceptance.md"],
                        write_roots=["result.txt", "reports/"])
        if scheduling_pinned:
            contract["specs"].append("specs/schedule.md")
        acceptance = self.work / "specs/acceptance.md"
        acceptance.parent.mkdir(exist_ok=True)
        acceptance.write_text("immutable acceptance")
        (self.work / "specs/schedule.md").write_text("mutable scheduling context")
        (self.work / "engineering/tasks.json").write_text(json.dumps([contract]))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "freeze narrow acceptance")
        self.base = self.call("git", "rev-parse", "HEAD")
        gh = self.native.with_name("gh")
        gh.write_text("#!/bin/sh\n" + """case "$*" in
'api repos/mortenbroesby/astrograph') echo '{"default_branch":"main"}' ;;
'api repos/mortenbroesby/astrograph/git/ref/heads/main') printf '{"object":{"sha":"%s"}}' "$TIP" ;;
*) exit 2 ;;
esac
""")
        gh.chmod(0o700)
        self.env["TIP"] = self.base
        self.native_script("exit 0\n")
        return contract

    def scope_reservations(self, baseline=False):
        contract = self.scope_fixture(baseline)
        contract["write_roots"] = ["src/ui.ts", "assets/icons/"]
        allowed = ["src/ui.tsx", "src/ui.ts-extra/nested/", "assets/icons-extra/"]
        blocked = ["src/ui.ts", "src/ui.ts/", "src/ui.ts/child", "src/",
                   "assets/icons", "assets/icons/", "assets/icons/child", "assets/icons/nested/"]
        tasks = [contract] + [dict(contract, id=f"case-{i}", write_roots=[root])
                              for i, root in enumerate(allowed + blocked)]
        (self.work / "engineering/tasks.json").write_text(json.dumps(tasks))
        self.call("git", "commit", "-qam", "reservation matrix")
        self.base = self.call("git", "rev-parse", "HEAD")
        other = self.work.with_name("sibling")
        self.call("git", "worktree", "add", "-qb", "sibling", str(other))
        self.runner("start", "--base", self.base, "--task", "scope")
        self.cwd = other
        for i, root in enumerate(allowed + blocked):
            with self.subTest(root=root):
                permitted = root in allowed and (not baseline or root == "assets/icons-extra/")
                self.runner("next", "--base", self.base, "--task", f"case-{i}", ok=permitted)
                if not permitted:
                    before = self.runner("status")
                    self.runner("start", "--base", self.base, "--task", f"case-{i}", ok=False)
                    self.assertEqual(self.runner("status"), before)
        # Exercise a real reservation, not just advisory selection.
        if not baseline:
            for i in range(len(allowed)):
                if i:
                    other = self.work.with_name(f"sibling-{i}")
                    self.call("git", "worktree", "add", "-qb", f"sibling-{i}", str(other), self.base)
                    self.cwd = other
                self.runner("start", "--base", self.base, "--task", f"case-{i}")
            self.assertEqual(len(json.loads(self.runner("status"))["active_claims"]), 4)

    def test_write_scope_reservation_order(self):
        for left, right, expected in (
            ("src/ui.ts", "src/ui.tsx", False),
            ("src/ui.ts", "src/ui.ts-extra/nested/", False),
            ("assets/icons/", "assets/icons-extra/", False),
            ("src/ui.ts", "src/ui.ts", True),
            ("src/", "src/ui.ts", True),
            ("src/", "src/nested/", True),
            ("src/ui.ts", "src/ui.ts/", True),
            ("src/ui.ts", "src/ui.ts/child", True),
            ("assets/icons/", "assets/icons", True),
        ):
            a = {"id": "a", "write_roots": [left]}
            b = {"id": "b", "write_roots": [right]}
            with self.subTest(left=left, right=right):
                self.assertEqual(runner.conflicts(a, b), expected)
                self.assertEqual(runner.conflicts(b, a), expected)

    def test_chat_recovery_rejects_empty_final_candidate(self):
        contract = self.scope_fixture()
        result = self.work / "result.txt"
        result.write_text("submitted change")
        self.call("git", "add", "result.txt")
        self.call("git", "commit", "-qm", "submit result")
        original = self.call("git", "rev-parse", "HEAD")
        self.call("git", "rm", "-q", "result.txt")
        self.call("git", "commit", "-qm", "revert result")
        state = {"branch": "fixture", "base": original + "^", "candidate": original, "contract": contract}
        with contextlib.chdir(self.work), self.assertRaisesRegex(ValueError, "candidate is empty"):
            runner.recovery_candidate(state)

    def test_write_scope_recovery_rejects_legacy_prefix_candidate(self):
        contract = self.scope_fixture()
        path = self.work / "result.txt.extra"
        path.write_text("historical prefix submission")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "legacy out of scope candidate")
        original = self.call("git", "rev-parse", "HEAD")
        path.write_text("correction to already submitted but unowned path")
        self.call("git", "commit", "-qam", "legacy correction")
        claim = "a" * 32
        archived = {"phase": "abandoned", "claim": claim, "id": "scope", "branch": "fixture",
                    "base": self.base, "candidate": original, "contract": contract,
                    "attempts": [{"role": "verifier"}]}
        folder = Path(self.temp.name)
        (folder / (claim + ".json")).write_text(json.dumps(archived))
        idle = {"phase": "idle", "abandoned": {"scope": {"claim": claim}}}
        # Real Git paths and history; the rejection precedes any remote receipt lookup.
        with (contextlib.chdir(self.work),
              self.assertRaisesRegex(ValueError, "Recovery correction exceeds the previously submitted scope")):
            runner.reissue_review(folder, idle, claim, "18", [], {})

    def test_write_scope_baseline_reservations(self):
        self.scope_reservations(baseline=True)

    def test_write_scope_reservations(self):
        self.scope_reservations()

    def scope_reject(self, *args):
        result = subprocess.run([sys.executable, "engineering/runner.py", "submit", *args],
                                cwd=self.cwd, env=self.env, capture_output=True, text=True, timeout=20, check=False)
        self.assertNotEqual(result.returncode, 0)
        return result.stdout + result.stderr

    def scope_submission(self, refreshed=False, baseline=False):
        self.scope_fixture(baseline)
        self.runner("start", "--base", self.base)
        self.runner("attempt")
        args = ("--integration-base", self.base) if refreshed else ()
        invalid = ["result.txt.extra", "reports-extra/output", "result.txt/child", "reports"]
        for name in invalid:
            with self.subTest(path=name):
                path = self.work / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("outside the frozen scope")
                self.call("git", "add", ".")
                self.call("git", "commit", "-qm", "out of scope candidate")
                before = json.loads(self.runner("status"))
                if baseline and not refreshed and name == invalid[0]:
                    # Reproduce the unsafe plain-submit admission on the approved base.
                    self.assertEqual(json.loads(self.runner("submit"))["phase"], "awaiting-review")
                    return
                result = self.scope_reject(*args)
                self.assertIn("exceeds the pinned write scope", result)
                self.assertEqual(json.loads(self.runner("status")), before)
                self.call("git", "reset", "--hard", self.base)
        (self.work / "result.txt").write_text("exact file")
        (self.work / "reports/nested").mkdir(parents=True)
        (self.work / "reports/nested/output").write_text("subtree descendant")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "in scope candidate")
        candidate = self.call("git", "rev-parse", "HEAD")
        state = json.loads(self.runner("submit", *args))
        self.assertEqual(state["candidate"], candidate)
        self.assertEqual(state["phase"], "awaiting-review")

    def test_write_scope_baseline_plain_prefix(self):
        self.scope_submission(baseline=True)

    def test_write_scope_plain_submission(self):
        self.scope_submission()

    def test_write_scope_baseline_refreshed_submission(self):
        self.scope_submission(refreshed=True, baseline=True)

    def test_write_scope_refreshed_submission(self):
        self.scope_submission(refreshed=True)

    def scheduling_refresh(self, baseline=False, scheduling_pinned=False):
        self.scope_fixture(baseline, scheduling_pinned)
        self.runner("start", "--base", self.base)
        self.runner("attempt")
        self.cwd = self.root
        self.call("git", "merge", "--ff-only", "fixture")
        (self.root / "specs/schedule.md").write_text("next priority changed")
        self.call("git", "commit", "-qam", "scheduling only")
        schedule_tip = self.call("git", "rev-parse", "HEAD")
        self.env["TIP"] = schedule_tip
        self.cwd = self.work
        self.call("git", "merge", "--ff-only", "main")
        (self.work / "result.txt").write_text("developer result")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "scoped result")
        if scheduling_pinned:
            self.assertIn("Pinned acceptance input changed or missing: specs/schedule.md",
                          self.scope_reject("--integration-base", schedule_tip))
            return
        self.runner("submit", "--integration-base", schedule_tip)
        self.runner("revise", "--feedback", "exercise refreshed acceptance guards")
        self.runner("attempt")
        # Test each revision inspected by refresh, including a tip newer than
        # the integration base. Restore immutable bytes only in this fixture.
        for change in ("changed", "missing", "contract"):
            self.cwd = self.root
            acceptance = self.root / "specs/acceptance.md"
            if change == "changed":
                acceptance.write_text("weakened acceptance")
            elif change == "missing":
                acceptance.unlink()
            else:
                tasks = json.loads((self.root / "engineering/tasks.json").read_text())
                tasks[0]["goal"] = "changed frozen contract"
                (self.root / "engineering/tasks.json").write_text(json.dumps(tasks))
            self.call("git", "add", ".")
            self.call("git", "commit", "-qm", change + " frozen input")
            self.env["TIP"] = self.call("git", "rev-parse", "HEAD")
            self.cwd = self.work
            before = self.runner("status")
            result = self.scope_reject("--integration-base", schedule_tip)
            self.assertIn("Pinned contract changed" if change == "contract" else
                          "Pinned acceptance input changed or missing", result)
            self.assertEqual(self.runner("status"), before)
            self.call("git", "rebase", "main")
            result = self.scope_reject("--integration-base", self.env["TIP"])
            self.assertIn("Pinned contract changed" if change == "contract" else
                          "Pinned acceptance input changed or missing", result)
            self.cwd = self.root
            self.call("git", "restore", "--source", schedule_tip, "specs/acceptance.md", "engineering/tasks.json")
            self.call("git", "add", ".")
            self.call("git", "commit", "-qm", "restore frozen inputs")
            self.cwd = self.work
            self.call("git", "rebase", "main")
        self.env["TIP"] = self.call("git", "rev-parse", "main")
        result = json.loads(self.runner("submit", "--integration-base", self.env["TIP"]))
        self.assertEqual(result["contract"]["specs"], ["specs/acceptance.md"])
        self.assertEqual(result["phase"], "awaiting-review")

    def test_write_scope_scheduling_refresh(self):
        self.scheduling_refresh()

    def test_write_scope_baseline_scheduling_refresh(self):
        self.scheduling_refresh(baseline=True)

    def test_write_scope_baseline_broad_scheduling_pin_blocks_refresh(self):
        self.scheduling_refresh(baseline=True, scheduling_pinned=True)

    def test_write_scope_broad_scheduling_pin_still_blocks_refresh(self):
        self.scheduling_refresh(scheduling_pinned=True)

    def test_rebased_submission_checks_reviewed_tip_and_frozen_inputs(self):
        before_claim = self.base

        def reject(base, reason):
            result = subprocess.run([sys.executable, "engineering/runner.py", "submit",
                                     "--integration-base", base], cwd=self.cwd, env=self.env,
                                    capture_output=True, text=True, timeout=20, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(reason, result.stderr)

        spec = self.work / "specs/implementation/benchmarks.md"
        spec.parent.mkdir(parents=True)
        spec.write_text("frozen benchmark criteria")
        (self.work / "specs/roadmap.md").write_text("frozen roadmap")
        tasks_path = self.work / "engineering/tasks.json"
        tasks = json.loads(tasks_path.read_text())
        tasks[0]["write_roots"] = ["result.txt", "reports/"]
        tasks_path.write_text(json.dumps(tasks))
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "freeze inputs")
        self.base = self.call("git", "rev-parse", "HEAD")
        self.runner("start", "--base", self.base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        self.cwd = self.root
        self.call("git", "merge", "--ff-only", "fixture")
        (self.root / "unrelated.txt").write_text("upstream work")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "unrelated upstream")
        tip = self.call("git", "rev-parse", "HEAD")
        gh = self.native.with_name("gh")
        gh.write_text("""#!/bin/sh
case "$*" in
'api repos/mortenbroesby/astrograph') echo '{"default_branch":"main"}' ;;
'api repos/mortenbroesby/astrograph/git/ref/heads/main') echo "{\\"object\\":{\\"sha\\":\\"$TIP\\"}}" ;;
*) exit 2 ;;
esac
""")
        gh.chmod(0o700)
        self.cwd = self.work
        self.env["TIP"] = before_claim
        reject(before_claim, "misses the original claim base")
        self.env["TIP"] = tip
        reject(tip, "Candidate misses the reviewed integration base")
        self.call("git", "merge", "--ff-only", "main")
        reject(tip, "Candidate is empty")
        (self.work / "result.txt.extra").write_text("out of scope")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "scope sibling")
        reject(tip, "exceeds the pinned write scope")
        self.call("git", "mv", "result.txt.extra", "result.txt")
        self.call("git", "commit", "-qm", "only in-scope changes")
        self.runner("submit", ok=False)
        reject(self.call("git", "rev-parse", "HEAD"), "outside the GitHub default branch history")
        reject("main", "full integration commit SHA")
        self.cwd = self.root
        (self.root / "specs/roadmap.md").write_text("different acceptance")
        self.call("git", "commit", "-qam", "change linked spec")
        self.env["TIP"] = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.work
        self.call("git", "rebase", "main")
        reject(self.env["TIP"], "Pinned acceptance input changed")
        self.cwd = self.root
        self.call("git", "restore", "--source", tip, "specs/roadmap.md")
        tasks[0]["write_roots"].append("unrelated.txt")
        (self.root / "engineering/tasks.json").write_text(json.dumps(tasks))
        self.call("git", "commit", "-qam", "change pinned scope")
        self.env["TIP"] = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.work
        self.call("git", "rebase", "main")
        reject(self.env["TIP"], "Pinned contract changed")
        self.cwd = self.root
        tasks[0]["write_roots"].pop()
        tasks[1]["goal"] = "unrelated contract revision"
        (self.root / "engineering/tasks.json").write_text(json.dumps(tasks))
        self.call("git", "commit", "-qam", "retain pinned task, revise sibling")
        integration_base = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.work
        self.call("git", "rebase", "main")
        self.cwd = self.root
        (self.root / "unrelated.txt").write_text("another upstream merge during verification")
        self.call("git", "commit", "-qam", "advance main")
        self.env["TIP"] = self.call("git", "rev-parse", "HEAD")
        self.cwd = self.work
        result = json.loads(self.runner("submit", "--integration-base", integration_base))
        self.assertEqual(result["base"], self.base)
        self.assertEqual(result["integration_base"], integration_base)
        self.assertEqual(result["integration_tip"], self.env["TIP"])
        self.assertEqual(result["candidate"], self.call("git", "rev-parse", "HEAD"))
        self.assertEqual(result["phase"], "awaiting-review")

    def test_changed_contract_and_out_of_scope_candidate_rejected(self):
        self.runner("start", "--base", self.base)
        self.native_script("exit 0\n")
        self.runner("attempt")
        (self.work / "engineering/tasks.json").write_text("[]")
        self.call("git", "add", ".")
        self.call("git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "weaken criteria")
        self.runner("submit", ok=False)


class CandidateEvidenceAdmissionTest(unittest.TestCase):
    BASELINE = "54798104456d4537b9957acc4fa7fa3c5383ee9f"

    def candidate_plan(self):
        return {
            "id": "checkout-selection", "status": "approved", "depends_on": [],
            "write_roots": ["result.txt"],
            "acceptance": [
                {"id": "select-root",
                 "criterion": "Read the selected root on the locked candidate and compare with the earlier merged baseline."},
                {"id": "stale-root", "criterion": "Refuse to select a replaced checkout identity."},
            ],
            "candidate_evidence": {
                "proof_sources": {"select-root": "candidate", "stale-root": "candidate"},
                "action": {"step": "Select checkout A and read its marker using the locked candidate",
                           "expected": "The marker and path both identify checkout A"},
                "counterexample": {"step": "Replace checkout A at the same path and select the old identity",
                                   "expected": "The replaced identity is unavailable and cannot be selected"},
            },
        }

    def assert_invalid_declaration(self, contract, rejection):
        with self.assertRaisesRegex(ValueError, rejection):
            runner.validate_selection_task(contract)

    def test_candidate_evidence_admission_rejects_historical_circular_plans(self):
        # Replay the frozen acceptance text preserved by each successor on the approved base.
        contracts = json.loads(subprocess.check_output([
            "git", "show", f"{self.BASELINE}:engineering/tasks.json"], cwd=SOURCE))
        by_id = {task["id"]: task for task in contracts}
        for pr in (529, 537, 595, 654, 660):
            with self.subTest(pr=pr):
                successor = next(task for task in contracts if task.get("supersedes", {}).get("pr") == pr)
                prior = by_id[successor["supersedes"]["task"]]
                task = self.candidate_plan()
                task["id"] = prior["id"]
                row = f"installed-replay-{pr}"
                task["acceptance"][0] = {"id": row, "criterion": prior["acceptance"][-1]}
                task["candidate_evidence"]["proof_sources"] = {row: "actual-squash", "stale-root": "candidate"}
                self.assert_linked_admission(task, baseline=True)
                self.assert_linked_admission(task, rejection=f"{row}.*actual-squash.*OpenSpec")
                if pr in (529, 595, 660):
                    task["id"] = successor["id"]
                    task["acceptance"][0]["criterion"] = successor["acceptance"][-1]
                    task["candidate_evidence"]["proof_sources"][row] = "candidate"
                    self.assert_linked_admission(task)

    def assert_linked_admission(self, contract, *, baseline=False, rejection=None):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            repo = root / "repo"
            repo.mkdir()
            linked = root / "linked"
            env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

            def git(*args):
                return subprocess.check_output(["git", "-c", "core.hooksPath=" + os.devnull,
                                                *args], cwd=repo, env=env, timeout=20)

            git("init", "-q", "-b", "main")
            (repo / "engineering").mkdir()
            (repo / "engineering/tasks.json").write_text(json.dumps([contract]))
            git("add", ".")
            git("-c", "user.name=Replay", "-c", "user.email=replay@example.invalid",
                "commit", "-qm", "freeze candidate evidence")
            base = git("rev-parse", "HEAD").decode().strip()
            git("worktree", "add", "-qb", "delivery", str(linked))

            script = Path(runner.__file__).resolve()
            if baseline:
                script = root / "baseline-runner.py"
                script.write_bytes(subprocess.check_output([
                    "git", "show", f"{self.BASELINE}:engineering/runner.py"], cwd=SOURCE))
            command = [sys.executable, "-I", "-B", str(script)]
            states = repo / ".git/astrograph-engineering/workspaces"
            for action in ("next", "start"):
                result = subprocess.run([*command, action, "--base", base, "--task", contract["id"]],
                                        cwd=linked, env=env, capture_output=True, text=True, timeout=20)
                current = subprocess.check_output([*command, "status"], cwd=linked, env=env, timeout=20)
                self.assert_selection_result(result, json.loads(current), states, contract, action, rejection)

    def assert_selection_result(self, result, status, states, contract, action, rejection):
        with self.subTest(action=action, rejection=rejection):
            self.assertEqual(status.get("attempts", []), [])
            if rejection:
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertRegex(result.stderr, rejection)
            else:
                self.assertEqual(result.returncode, 0, result.stderr)
                selected = json.loads(result.stdout)
                self.assertEqual(selected if action == "next" else selected["contract"], contract)
            if action == "start" and rejection is None:
                [state_path] = states.glob("*/state.json")
                self.assertEqual(json.loads(state_path.read_bytes())["contract"], contract)
                self.assertEqual(status["phase"], "implementing")
                self.assertEqual([claim["id"] for claim in status["active_claims"]], [contract["id"]])
            else:
                self.assertEqual(status["phase"], "idle")
                self.assertEqual(status["active_claims"], [])
                self.assertEqual(list(states.glob("*/state.json")), [])

    def test_candidate_evidence_admission_preserves_candidate_and_legacy_plans(self):
        task = self.candidate_plan()
        self.assert_linked_admission(task)
        del task["candidate_evidence"]
        self.assert_linked_admission(task)
        task["acceptance"] = [row["criterion"] for row in task["acceptance"]]
        self.assert_linked_admission(task)

    def test_existing_receipts_match_pinned_controller(self):
        baseline = {}
        code = subprocess.check_output([
            "git", "show", f"{self.BASELINE}:engineering/runner.py"], cwd=SOURCE)
        exec(compile(code, "baseline-runner.py", "exec"), baseline)
        for stable in (False, True):
            contract = self.candidate_plan()
            del contract["candidate_evidence"]
            if not stable:
                contract["acceptance"] = [row["criterion"] for row in contract["acceptance"]]
            state = {"candidate": "a" * 40, "contract": contract}
            key = "criterion_id" if stable else "criterion"
            receipt = {"candidate": state["candidate"], "verdict": "accepted", "criteria": [
                {key: row["id"] if stable else row, "status": "passed", "evidence": "observed"}
                for row in contract["acceptance"]]}
            if stable:
                receipt["contract_sha256"] = runner.frozen_contract_digest(contract)
            with tempfile.TemporaryDirectory() as temporary:
                report = Path(temporary) / "review.json"
                report.write_text(json.dumps(receipt))
                self.assertEqual(baseline["accepted_review"](report, state), runner.accepted_review(report, state))
                receipt["criteria"].pop()
                report.write_text(json.dumps(receipt))
                for accept in (baseline["accepted_review"], runner.accepted_review):
                    with self.assertRaises(ValueError):
                        accept(report, state)

    def test_candidate_evidence_action_reads_selected_root_and_refuses_replacement(self):
        from replay_prepared_checkout import grade_replacement

        subprocess.run(["cargo", "build", "--locked"], cwd=SOURCE, check=True)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            installed = root / "bin/astrograph"
            installed.parent.mkdir()
            shutil.copy2(SOURCE / "target/debug/astrograph", installed)
            cache = root / "cache"
            cache.mkdir(mode=0o700)
            env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache), ASTROGRAPH_NO_CACHE="0")

            def execute(*args):
                return json.loads(subprocess.check_output([installed, *args], cwd=root, env=env, timeout=20))

            checkout = root / "a/checkout"
            sibling = root / "b/checkout"
            for path, label in ((checkout, "original A"), (sibling, "sibling B")):
                path.mkdir(parents=True)
                (path / "marker.ts").write_text(f'export const marker = "{label}";\n')
                self.assertEqual(execute("prepare-index", "--root", path)["inventory"], "recorded")

            current = 'export const marker = "current Æ";\n'.encode()
            (checkout / "marker.ts").write_bytes(current)
            choices = {row["root"]: row for row in execute("list-prepared")["roots"]}
            self.assertEqual(set(choices), {str(checkout), str(sibling)})
            selected = choices[str(checkout)]
            self.assertTrue(selected["selectable"], selected)
            read = execute("read-source", "marker.ts", "1", "1", "--root", selected["root"])
            self.assertEqual(read, dict(status="current", path="marker.ts", start_line=1, end_line=1,
                                        start_byte=0, end_byte=len(current), excerpt=current.decode()))

            checkout.rename(root / "original")
            checkout.mkdir()
            (checkout / "marker.ts").write_text('export const marker = "replacement";\n')
            argv = [str(installed), "list-prepared"]
            result = subprocess.run(argv, cwd=root, env=env, capture_output=True, timeout=20)
            observed = {"argv": argv, "exit": result.returncode, "stdout": result.stdout.decode()}
            self.assertEqual(grade_replacement(observed, binary=str(installed), intended_root=selected["root"],
                                               sibling_root=str(sibling)), "passed", result)

    def test_candidate_evidence_admission_rejects_incomplete_declarations(self):
        task = self.candidate_plan()
        plan = task["candidate_evidence"]
        self.assert_invalid_declaration(dict(task, candidate_evidence=None), "candidate_evidence")
        legacy = [row["criterion"] for row in task["acceptance"]]
        self.assert_invalid_declaration(dict(task, acceptance=legacy), "stable")
        for key in ("action", "counterexample"):
            missing = {field: value for field, value in plan.items() if field != key}
            self.assert_invalid_declaration(dict(task, candidate_evidence=missing), f"candidate_evidence.*{key}")
            for value in (None, {}, {"step": "", "expected": "available"},
                          {"step": "Select checkout A", "expected": " "}):
                with self.subTest(field=key, value=value):
                    self.assert_invalid_declaration(dict(task, candidate_evidence=dict(plan, **{key: value})),
                                                    f"candidate_evidence.*{key}")
        for sources in ({"select-root": "candidate"},
                        dict(plan["proof_sources"], extra="candidate"),
                        {**plan["proof_sources"], "stale-root": "later"},
                        {**plan["proof_sources"], "stale-root": []}):
            with self.subTest(sources=sources):
                self.assert_invalid_declaration(dict(task, candidate_evidence=dict(plan, proof_sources=sources)),
                                                "proof_sources")


class CheckoutRefusalEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.binary = "/candidate/bin/astrograph"
        self.intended = "/fixture/a/checkout"
        self.sibling = "/fixture/b/checkout"
        self.rows = [
            {"root": self.intended, "status": "unavailable", "selectable": False},
            {"root": self.sibling, "status": "complete", "selectable": True},
        ]

    def listing(self, rows, **fields):
        value = dict(status="complete", omitted_at_least=0, roots=rows)
        return {"argv": [self.binary, "list-prepared"], "exit": 0,
                "stdout": json.dumps(dict(value, **fields))}

    def grade(self, observed):
        from replay_prepared_checkout import grade_replacement

        return grade_replacement(observed, binary=self.binary, intended_root=self.intended,
                                 sibling_root=self.sibling)

    def test_refusal_selectable_and_missing_probes_have_distinct_dispositions(self):
        from replay_prepared_checkout import grade_capture

        replaced, sibling = self.rows
        capture = {"observed": {"replacement_listing": self.listing(self.rows)}, "controls": {
            "mutated_selectable": {"replacement_listing": self.listing([dict(replaced, selectable=True), sibling])},
            "missing_probe": {"note": "unavailable"},
        }}
        self.assertEqual(grade_capture(capture, binary=self.binary, intended_root=self.intended,
                                       sibling_root=self.sibling),
                         {"observed": "passed", "mutated_selectable": "failed", "missing_probe": "unverified"})

    def test_selectable_control_must_change_only_the_replaced_flag(self):
        from replay_prepared_checkout import grade_capture

        replaced, sibling = self.rows
        capture = {"observed": {"replacement_listing": self.listing(self.rows)}, "controls": {
            "mutated_selectable": {"replacement_listing": self.listing([
                dict(replaced, selectable=True), dict(sibling, status="partial")])},
            "missing_probe": {"note": "unavailable"},
        }}
        result = grade_capture(capture, binary=self.binary, intended_root=self.intended,
                               sibling_root=self.sibling)
        self.assertEqual(result["mutated_selectable"], "unverified")

    def test_selectable_control_updates_stdout_digest_without_changing_other_metadata(self):
        from replay_prepared_checkout import grade_capture

        replaced, sibling = self.rows

        def with_digest(rows):
            record = self.listing(rows)
            return dict(record, stdout_sha256=hashlib.sha256(record["stdout"].encode()).hexdigest(),
                        cwd="/fixture", stderr="")

        original = with_digest(self.rows)
        mutated = with_digest([dict(replaced, selectable=True), sibling])

        def grade(before, after):
            capture = {"observed": {"replacement_listing": before}, "controls": {
                "mutated_selectable": {"replacement_listing": after},
                "missing_probe": {"note": "unavailable"},
            }}
            return grade_capture(capture, binary=self.binary, intended_root=self.intended, sibling_root=self.sibling)

        self.assertNotEqual(mutated["stdout_sha256"], original["stdout_sha256"])
        self.assertEqual(grade(original, mutated),
                         {"observed": "passed", "mutated_selectable": "failed", "missing_probe": "unverified"})
        for before, after, observed in (
            (dict(original, stdout_sha256=mutated["stdout_sha256"]), mutated, "unverified"),
            (original, dict(mutated, stdout_sha256=original["stdout_sha256"]), "passed"),
            (original, dict(mutated, stdout_sha256=None), "passed"),
            (original, {key: value for key, value in mutated.items() if key != "stdout_sha256"}, "passed"),
            (original, dict(mutated, cwd="/other"), "passed"),
            (original, dict(mutated, stderr="unrelated diagnostic"), "passed"),
        ):
            with self.subTest(before=before, after=after):
                self.assertEqual(grade(before, after),
                                 {"observed": observed, "mutated_selectable": "unverified", "missing_probe": "unverified"})

    def test_refusal_requires_successful_usable_listing_for_two_expected_roots(self):
        replaced, sibling = self.rows
        observed = self.listing(self.rows)
        for label, probe in {
            "nonzero exit": dict(observed, exit=2),
            "boolean exit": dict(observed, exit=False),
            "other binary": dict(observed, argv=["/other/bin/astrograph", "list-prepared"]),
            "other command": dict(observed, argv=[self.binary, "read-source"]),
            "malformed stdout": dict(observed, stdout="{"),
            "bare unavailable": dict(observed, stdout='{"status":"unavailable"}'),
            "omitted results": self.listing(self.rows, omitted_at_least=1),
            "partial listing": self.listing(self.rows, status="partial"),
            "absent root": self.listing([sibling]),
            "ambiguous root": self.listing([replaced, replaced, sibling]),
            "wrong root": self.listing([dict(replaced, root="/other/checkout"), sibling]),
            "malformed root": self.listing([None, sibling]),
            "malformed flag": self.listing([dict(replaced, selectable=0), sibling]),
            "unavailable sibling": self.listing([replaced, dict(sibling, status="unavailable", selectable=False)]),
        }.items():
            with self.subTest(case=label):
                self.assertEqual(self.grade(probe), "unverified")


class ReviewEvidenceTest(unittest.TestCase):
    def test_rejected_review_fact_uses_one_bound_snapshot_and_ignores_misleading_prose(self):
        contract = {"acceptance": [{"id": "source", "criterion": "Read source"},
                                   {"id": "proof", "criterion": "Verify proof"}]}
        state = {"candidate": "a" * 40, "contract": contract}
        source = {"criterion_id": "source", "status": "passed", "evidence": "The future squash failed."}
        proof = dict(source, criterion_id="proof", status="unverified")
        bound = {"candidate": state["candidate"], "contract_sha256": runner.frozen_contract_digest(contract),
                 "verdict": "rejected", "criteria": [source, proof]}
        for label, payload, kind in (
            ("omitted", dict(bound, criteria=[source]), "report-incomplete"),
            ("unverified", bound, "evidence-unverified"),
            ("mismatched-revision", dict(bound, candidate="b" * 40), None),
            ("mismatched-contract", dict(bound, contract_sha256="c" * 64), None),
            ("invalid-status", dict(bound, criteria=[source, dict(proof, status="invented")]), None),
        ):
            with self.subTest(case=label):
                raw = json.dumps(payload).encode()
                report = Mock()
                report.read_bytes.side_effect = [raw, b'{}']
                row = {}
                runner.record_verifier_report(row, report, state)
                report.read_bytes.assert_called_once_with()
                self.assertEqual(row["outcome"], "review-rejected")
                self.assertEqual(row["rejected_report_sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(row.get("rejected_review", {}).get("kind"), kind)

    def test_multiple_publication_receipts_are_bound_to_live_unedited_comments(self):
        def receipt(comment):
            encoded = json.dumps(comment, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            return {"comment": comment, "sha256": hashlib.sha256(encoded).hexdigest()}

        def comment(number, minute):
            timestamp = f"2026-01-01T00:{minute:02}:00Z"
            return {
                "id": number,
                "html_url": f"https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-{number}",
                "issue_url": "https://api.github.com/repos/mortenbroesby/astrograph/issues/299",
                "body": "Public digest",
                "created_at": timestamp,
                "updated_at": timestamp,
            }

        first, second = comment(123, 1), comment(124, 2)
        bundle = [receipt(first), receipt(second)]
        live = {"issues/comments/123": first, "issues/comments/124": second}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            manifest = root / "publication.json"
            with patch.object(runner, "REVIEW_DIR", root), patch.object(runner, "git", return_value=""), \
                    patch.object(runner.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                    patch.object(runner, "github_api", side_effect=live.__getitem__):
                contract = {"publication_issue": 299}
                manifest.write_text(json.dumps({"comments": bundle}))
                verified = runner.verified_publication(contract)
                self.assertEqual(verified, {"file": "publication.json", "comments": [
                    {"resource": f"issues/comments/{item['comment']['id']}", "sha256": item["sha256"]}
                    for item in bundle
                ]})
                self.assertNotIn("Public digest", json.dumps(verified))
                for bad, diagnostic in (
                    ([], "one to twelve"),
                    (bundle * 7, "one to twelve"),
                    ([bundle[0], bundle[0]], "Duplicate publication"),
                    ([bundle[0], receipt(dict(second, updated_at=first["created_at"]))], "was edited"),
                    ([bundle[0], receipt(dict(second, issue_url=second["issue_url"] + "0"))], "contracted issue"),
                    ([bundle[0], receipt(dict(second, body="different digest"))], "differs from GitHub"),
                    ([bundle[0], receipt(dict(second, created_at=first["created_at"],
                                              updated_at=first["created_at"]))], "differs from GitHub"),
                ):
                    with self.subTest(diagnostic=diagnostic):
                        manifest.write_text(json.dumps({"comments": bad}))
                        with self.assertRaisesRegex(ValueError, diagnostic):
                            runner.verified_publication(contract)

    def test_unavailable_or_stale_local_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Patch the fixed directory only for this helper-level fixture.
            root = Path(tmp).resolve() / "replay-review"
            binding = {"run_id": 7, "candidate": "a" * 40}
            with patch("runner.REVIEW_DIR", root), patch("runner.git", return_value=""):
                self.assertEqual(runner.review_inventory(binding, 8), [])
                root.mkdir()
                (root / "verify.log").write_text("stale local bytes")
                (root / "exec_events.rs").write_text("supplemental bytes")
                job = {"name": "verify", "status": "completed", "conclusion": "success", "databaseId": 8,
                       "url": "https://github.com/mortenbroesby/astrograph/actions/runs/7/job/8"}
                meta = {"conclusion": "success", "headSha": binding["candidate"], "jobs": [job]}
                (root / "ci.json").write_text(json.dumps(meta))
                def simulate(command, **kwargs):
                    if command[0] == "gh":
                        kwargs["stdout"].write(b"current hosted bytes")
                    return subprocess.CompletedProcess(command, 0)
                with patch("runner.subprocess.run", side_effect=simulate):
                    self.assertEqual(runner.review_inventory(binding, 8), ["ci.json", "exec_events.rs"])
                    self.assertEqual(runner.review_inventory(binding, 9), [])
                    self.assertEqual(runner.review_inventory(dict(binding, run_id=17), 8), [])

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

    def test_verifier_schema_preserves_quoted_and_multiline_criteria(self):
        text = 'Use the "strict" option.\nRecord the exact result.'
        contract = {"acceptance": [text], "allowed_outcomes": ["stopped", "qualified"]}
        state = {"base": "base", "candidate": "abc", "contract": contract}
        with tempfile.TemporaryDirectory() as folder, patch("runner.git", return_value='developer_instructions = "Review."'):
            report = Path(folder) / "review.json"
            command = runner.codex_command(state, "verifier", report)
            schema = json.loads(report.with_suffix(".schema.json").read_text())
            self.assertEqual(schema["properties"]["criteria"]["items"]["properties"]["criterion"],
                             {"type": "string"})
            self.assertIn(json.dumps(contract, indent=2), command[-1])
            receipt = {"candidate": "abc", "verdict": "accepted", "criteria": [
                {"criterion": text, "status": "passed", "evidence": "checked"}],
                "outcome": {"name": "stopped", "evidence": "required stop", "measured_savings": False}}
            report.write_text(json.dumps(receipt))
            self.assertEqual(runner.accepted_review(report, state)[1], "stopped")
            receipt["criteria"][0]["criterion"] = text.replace("\n", " ")
            report.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, "Incomplete acceptance evidence"):
                runner.accepted_review(report, state)

    def test_stable_criterion_ids_pin_schema_and_integration_receipt(self):
        candidate = "a" * 40
        text = 'Use the "strict" option.\nRecord the exact result.\nCheck the wrong-file control.'
        contract = {"id": "candidate-review", "acceptance": [
            {"id": "startup-file", "criterion": text},
            {"id": "source-bytes", "criterion": "Verify source bytes including æ."}]}
        canonical = json.dumps(contract, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        state = {"base": "b" * 40, "candidate": candidate, "contract": contract,
                 "phase": "awaiting-review"}
        first = {"criterion_id": "startup-file", "status": "passed", "evidence": "Exact source reopened"}
        second = {"criterion_id": "source-bytes", "status": "passed", "evidence": "Original bytes matched"}
        receipt = {"candidate": candidate, "contract_sha256": digest,
                   "verdict": "accepted", "criteria": [second, first]}
        with tempfile.TemporaryDirectory() as folder, patch(
                "runner.git", return_value='developer_instructions = "Review."'):
            report = Path(folder) / "review.json"
            legacy = dict(state, contract=dict(contract, acceptance=[
                row["criterion"] for row in contract["acceptance"]]))
            report.write_text(json.dumps({"candidate": candidate, "verdict": "accepted", "criteria": [
                {"criterion": text.splitlines()[0], "status": "passed", "evidence": first["evidence"]},
                {"criterion": contract["acceptance"][1]["criterion"], "status": "passed",
                 "evidence": second["evidence"]}]}))
            with self.assertRaisesRegex(ValueError, "Incomplete acceptance evidence"):
                runner.accepted_review(report, legacy)

            command = runner.codex_command(state, "verifier", report)
            schema = json.loads(report.with_suffix(".schema.json").read_text())
            properties = schema["properties"]
            item = properties["criteria"]["items"]
            self.assertIn(json.dumps(contract, indent=2), command[-1])
            self.assertIn(digest, command[-1])
            self.assertEqual(properties["candidate"], {"type": "string", "enum": [candidate]})
            self.assertEqual(properties["contract_sha256"], {"type": "string", "enum": [digest]})
            self.assertIn("contract_sha256", schema["required"])
            self.assertNotIn("criterion", item["properties"])
            self.assertEqual(item["properties"]["criterion_id"],
                             {"type": "string", "enum": ["startup-file", "source-bytes"]})
            self.assertIn("criterion_id", item["required"])

            report.write_text(json.dumps(receipt))
            report_digest = hashlib.sha256(report.read_bytes()).hexdigest()
            state["attempts"] = [{"role": "verifier", "revision": candidate, "report": str(report),
                                  "review_sha256": report_digest}]
            self.assertEqual(runner.verified_review(state), (report_digest, None))
            amended = dict(contract, acceptance=[
                dict(contract["acceptance"][0], criterion="Check a different condition."),
                contract["acceptance"][1]])
            with self.assertRaises(ValueError):
                runner.verified_review(dict(state, contract=amended))

            controls = (
                {"candidate": "c" * 40}, {"contract_sha256": "d" * 64}, {"verdict": "rejected"},
                {"criteria": [first]}, {"criteria": [first, second, second]}, {"criteria": [first, first]},
                {"criteria": [first, dict(second, criterion_id="unknown")]},
                {"criteria": [first, dict(second, criterion=text)]},
                *({"criteria": [first, dict(second, status=status)]}
                  for status in ("failed", "skipped", "unavailable", "unverified")),
                {"criteria": [first, dict(second, evidence=" ")]},
            )
            for changes in controls:
                report.write_text(json.dumps(dict(receipt, **changes)))
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    runner.accepted_review(report, state)

    def test_stable_criterion_ids_reject_malformed_contracts_before_dispatch(self):
        row = {"id": "startup-file", "criterion": "Check the pinned startup file."}
        with tempfile.TemporaryDirectory() as folder, patch(
                "runner.git", return_value='developer_instructions = "Review."'):
            report = Path(folder) / "review.json"
            contract = {"id": "fixture", "status": "approved", "depends_on": []}
            state = {"base": "b" * 40, "candidate": "a" * 40, "contract": contract}
            with self.assertRaisesRegex(ValueError, "criterion"):
                runner.codex_command(state, "verifier", report)
            self.assertFalse(report.with_suffix(".schema.json").exists())
            for acceptance in (None, [row, "legacy"], [row, row], [dict(row, id="")],
                               [dict(row, criterion=" ")], [{"criterion": row["criterion"]}],
                               [dict(row, stage="merged")]):
                declared = dict(contract, acceptance=acceptance)
                with self.subTest(acceptance=acceptance):
                    with patch("runner.git", side_effect=[state["base"], json.dumps([declared])]):
                        with self.assertRaisesRegex(ValueError, "criterion"):
                            runner.select(state["base"], {}, {}, [], contract["id"])
                    with self.assertRaises(ValueError):
                        runner.codex_command(dict(state, contract=declared), "verifier", report)
                    self.assertFalse(report.with_suffix(".schema.json").exists())

    def test_qualification_review_reads_one_snapshot(self):
        state = {"candidate": "abc", "contract": {"acceptance": ["qualification"],
                 "allowed_outcomes": ["stopped", "qualified"]}}
        receipt = {"candidate": "abc", "verdict": "accepted", "criteria": [
            {"criterion": "qualification", "status": "passed", "evidence": "STOP verified"}],
            "outcome": {"name": "stopped", "evidence": "STOP", "measured_savings": False}}
        raw = json.dumps(receipt).encode()
        report = Mock()
        report.read_text.return_value = raw.decode()
        report.read_bytes.return_value = json.dumps(dict(receipt, candidate="other")).encode()
        with self.assertRaises(ValueError):
            runner.accepted_review(report, state)
        report.reset_mock()
        report.read_bytes.side_effect = [raw, b'{}']
        self.assertEqual(runner.accepted_review(report, state),
                         (hashlib.sha256(raw).hexdigest(), "stopped"))
        report.read_bytes.assert_called_once_with()
        report.read_text.assert_not_called()

    def test_qualification_outcome_receipt(self):
        state = {"candidate": "abc", "contract": {"acceptance": ["qualification"],
                 "allowed_outcomes": ["stopped", "qualified"]}}
        receipt = {"candidate": "abc", "verdict": "accepted", "criteria": [
            {"criterion": "qualification", "status": "passed", "evidence": "six answers; strict 0/6; STOP"}],
            "outcome": {"name": "stopped", "evidence": "frozen gate requires STOP", "measured_savings": False}}
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "review.json"
            for outcome in (None, {}, dict(receipt["outcome"], name="unknown"),
                            dict(receipt["outcome"], evidence=" "),
                            dict(receipt["outcome"], measured_savings=True),
                            dict(receipt["outcome"], measured_savings=0)):
                changed = dict(receipt, outcome=outcome)
                if outcome is None:
                    changed.pop("outcome")
                report.write_text(json.dumps(changed))
                with self.subTest(outcome=outcome), self.assertRaises(ValueError):
                    runner.accepted_review(report, state)
            for name in ("stopped", "qualified"):
                report.write_text(json.dumps(dict(receipt, outcome=dict(receipt["outcome"], name=name))))
                self.assertEqual(runner.accepted_review(report, state),
                                 (hashlib.sha256(report.read_bytes()).hexdigest(), name))
            report.write_text(json.dumps(dict(receipt, candidate="other")))
            with self.assertRaises(ValueError):
                runner.accepted_review(report, state)
            report.write_text(json.dumps(dict(receipt, verdict="rejected", criteria=[
                dict(receipt["criteria"][0], status="failed", evidence="Candidate claims savings despite STOP")])))
            with self.assertRaises(ValueError):
                runner.accepted_review(report, state)
            # Ordinary contracts still accept their original receipt and cannot mint outcomes.
            ordinary = {"candidate": "abc", "contract": {"acceptance": ["qualification"]}}
            report.write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):
                runner.accepted_review(report, ordinary)
            report.write_text(json.dumps({key: value for key, value in receipt.items() if key != "outcome"}))
            runner.accepted_review(report, ordinary)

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

    def test_optional_native_skip_requires_current_scope_and_passing_required_checks(self):
        pr = {"mergeStateStatus": "CLEAN", "isDraft": False}
        run = "https://github.com/mortenbroesby/astrograph/actions/runs/123"
        passed = {"name": "verify", "bucket": "pass", "link": run + "/job/1"}
        scope = {"name": "native_evidence_scope", "bucket": "pass", "link": run + "/job/2"}
        native = {"name": "Native declaration evidence (${{ matrix.arch }})",
                  "bucket": "skipping", "link": run + "/job/3"}

        jobs = [
            {"name": scope["name"], "id": 2, "conclusion": "success", "head_sha": "abc", "status": "completed"},
            {"name": native["name"], "id": 3, "conclusion": "skipped", "head_sha": "abc", "status": "completed"},
        ]
        links = runner.optional_native_links(jobs, "abc", run)
        self.assertEqual(links, {scope["name"]: scope["link"], native["name"]: native["link"]})
        self.assertIsNone(runner.optional_native_links(jobs, "other", run))

        with patch("runner.subprocess.check_output", side_effect=[
            json.dumps([passed, scope, native]), json.dumps([passed]),
        ]):
            runner.check_mergeable(pr, 3, links)

        failures = (
            ([passed, native], [passed]),
            ([passed, scope, dict(native, link=run + "4/job/3")], [passed]),
            ([passed, scope, dict(native, link=run + "/job/30")], [passed]),
            ([passed, dict(scope, link=run + "/job/20"), native], [passed]),
            ([passed, scope, dict(native, name="rust")], [passed]),
            ([passed, scope, dict(native, bucket="cancel")], [passed]),
            ([passed, scope, native], [native]),
            ([passed, scope, native], []),
        )
        for checks, required in failures:
            with self.subTest(checks=checks, required=required), patch(
                "runner.subprocess.check_output",
                side_effect=[json.dumps(checks), json.dumps(required)],
            ), self.assertRaises(ValueError):
                runner.check_mergeable(pr, 3, links)

    def test_recovery_resources_require_exact_live_values(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner, "REVIEW_DIR", Path(tmp)):
            path = Path(tmp) / "recovery.txt"
            comment = {"id": 17, "html_url": "link", "issue_url": "issue", "body": "handoff", "updated_at": "time"}
            resources = {"issues/comments/17": comment, "releases": []}
            path.write_text(json.dumps({"github": resources}))
            with patch("runner.github_api", side_effect=[dict(comment, user={}), []]):
                self.assertEqual(runner.verified_recovery_resources(), sorted(resources))
            with patch("runner.github_api", return_value=dict(comment, body="other")), self.assertRaises(ValueError):
                runner.verified_recovery_resources()
            path.write_text(json.dumps({"github": {"issues/comments/../actions": {}}}))
            with patch("runner.github_api") as api, self.assertRaises(ValueError):
                runner.verified_recovery_resources()
            api.assert_not_called()
            for raw in (b"original text receipt", b'{"sample": 1}\nadditional log', b"raw byte \xff"):
                path.write_bytes(raw)
                self.assertEqual(runner.verified_recovery_resources(), [])

    def test_native_job_log_is_bound_to_bytes_and_revision(self):
        head = "a" * 40
        base = "b" * 40
        binding = {"candidate": head, "run_id": 24}
        job = {"id": 10, "head_sha": head, "status": "completed", "conclusion": "success", "run_id": 24, "run_attempt": 2}
        run = {"event": "pull_request", "path": ".github/workflows/engineering.yml", "head_sha": head, "id": 24, "run_attempt": 2}
        with tempfile.TemporaryDirectory() as folder, patch.object(runner, "REVIEW_DIR", Path(folder).resolve()):
            self.assertEqual(runner.verified_job_logs(base, binding), [])
            Path(folder, "jobs.json").write_text("[10]")
            Path(folder, "job-10.log").write_bytes(b"hosted")
            popen = subprocess.Popen
            def download(args, **kwargs):
                return popen([sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'hosted')"], **kwargs)
            def verify(data):
                with patch("runner.github_api", side_effect=[job, data]), patch("runner.git", side_effect=[base, head]), \
                        patch("runner.subprocess.Popen", side_effect=download):
                    return runner.verified_job_logs(base, binding)
            self.assertEqual(verify(run)[0]["revision"], head)
            with self.assertRaises(ValueError):
                verify(dict(run, id=25))
            with self.assertRaises(ValueError):
                verify(dict(run, run_attempt=3))
            Path(folder, "job-10.log").write_bytes(b"tiny")
            with self.assertRaisesRegex(ValueError, "exceeds"):
                verify(run)
            Path(folder, "job-10.log").write_bytes(b"change")
            with self.assertRaises(ValueError):
                verify(run)
            Path(folder, "jobs.json").write_text('["../10"]')
            with self.assertRaises(ValueError):
                verify(run)

    def test_chat_recovery_binds_approval_and_preserves_receipts(self):
        claim, owner, original, head = "a" * 32, "owner-thread", "b" * 40, "c" * 40
        state = {"phase": "awaiting-review", "claim": claim, "owner": owner, "workspace": "workspace",
                 "id": "sample", "branch": "branch", "candidate": original, "base": "base",
                 "contract": {"write_roots": ["result.txt"], "max_attempts": 3, "acceptance": []},
                 "integrated": {"earlier": {"outcome": "stopped"}}, "abandoned": {},
                 "attempts": [{"role": "verifier", "outcome": "review-rejected", "revision": original}]}
        digest = "d" * 64
        approval = {"action": "recover-review", "owner": owner, "claim": claim, "previous": original,
                    "candidate": head, "evidence_sha256": digest}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            receipt = folder / "approval.json"
            archive = folder / (claim + ".json")

            def accepted(candidate):
                report = folder / (candidate + ".json")
                runner.save(report, {"candidate": candidate, "verdict": "accepted", "criteria": []})
                return {"role": "verifier", "outcome": "exited", "revision": candidate, "report": str(report),
                        "review_sha256": hashlib.sha256(report.read_bytes()).hexdigest()}

            def recover(value):
                runner.save(receipt, value)
                return runner.recover_review(folder, state, receipt, [state], {}, folder / "checkout")

            with patch.dict(runner.os.environ, {"CODEX_THREAD_ID": owner}), \
                 patch.object(runner, "recovery_candidate", return_value=head), \
                 patch.object(runner, "recovery_digest", return_value=digest), \
                 patch.object(runner, "github_api", side_effect=AssertionError("network lookup")):
                for key in approval:
                    with self.subTest(key=key), self.assertRaisesRegex(ValueError, "approval"):
                        recover(approval | {key: "different"})
                    self.assertFalse(archive.exists())
                with patch.dict(runner.os.environ, {"CODEX_THREAD_ID": "another-thread"}), \
                     self.assertRaisesRegex(ValueError, "owning chat"):
                    recover(approval)
                with patch.object(runner, "check_no_live_attempt",
                                  side_effect=ValueError("surviving process")), \
                     self.assertRaisesRegex(ValueError, "surviving process"):
                    recover(approval)
                self.assertFalse(archive.exists())
                for rows, candidate, reason in (
                    ([{"role": "verifier", "outcome": "timeout", "revision": original}],
                     head, "ordinary verification"),
                    ([{"role": "verifier", "outcome": "review-rejected", "revision": head}],
                     head, "ordinary verification"),
                    ([accepted(original)] * 3, original, "existing accepted review"),
                    ([accepted(head)] * 3, head, "existing accepted review"),
                ):
                    with patch.dict(state, {"attempts": rows}), \
                         patch.object(runner, "recovery_candidate", return_value=candidate), \
                         self.assertRaisesRegex(ValueError, reason):
                        recover(approval)
                    self.assertFalse(archive.exists())
                state["attempts"].insert(0, accepted(head))
                archived_attempts = list(state["attempts"])
                recovered = recover(approval)
                self.assertEqual(json.loads(archive.read_text())["attempts"], archived_attempts)
                self.assertEqual(recovered["integrated"], state["integrated"])
                self.assertEqual(recovered["reissued_from"], claim)
                self.assertEqual(recovered["recovery_authorization"], approval)
                self.assertEqual(recovered["attempts"], [])
                self.assertEqual(recovered["candidate"], head)
                self.assertNotEqual(recovered["claim"], claim)
                first_archive = archive.read_bytes()
                next_approval = approval | {"claim": recovered["claim"], "previous": head}
                with patch.dict(state, recovered, clear=True):
                    with self.assertRaisesRegex(ValueError, "rejected review"):
                        recover(next_approval)
                    state["attempts"] = [{"role": "verifier", "outcome": "review-rejected", "revision": head}]
                    with self.assertRaisesRegex(ValueError, "approval"):
                        recover(approval)
                    following = recover(next_approval)
                    self.assertEqual(following["reissued_from"], recovered["claim"])
                    self.assertEqual(following["attempts"], [])
                    previous = json.loads((folder / (recovered["claim"] + ".json")).read_bytes())
                    self.assertEqual(previous["reissued_from"], claim)
                    self.assertEqual(previous["attempts"], state["attempts"])
                    self.assertEqual(previous["recovery_authorization"], approval)
                self.assertEqual(archive.read_bytes(), first_archive)
                archive.unlink()
                with patch.dict(state, {"attempts": [
                    {"role": "verifier", "outcome": "timeout", "revision": "earlier"}
                ] * 3 + [{"role": "implementer", "outcome": "exited"}]}):
                    self.assertEqual(recover(approval)["candidate"], head)

    def test_accepted_recovery_requires_live_findings_and_a_changed_head(self):
        old_head, head = "b" * 40, "c" * 40
        owner, claim = "owner-thread", "a" * 32
        body = "Review finding\n<!-- codex-code-review-finding:v1 -->"
        repo = {"full_name": "example/project"}
        pr = {"url": "pull-url", "state": "open", "head": {"sha": old_head, "ref": "feature", "repo": repo},
              "base": {"ref": "main", "repo": repo}}
        url = "https://github.com/mortenbroesby/astrograph/actions/runs/42"
        association = {"number": 7, "head": {"sha":old_head}, "base": {"ref":"main"}}
        run = {"html_url": url, "head_sha": old_head, "path": ".github/workflows/engineering.yml",
               "event": "pull_request", "conclusion": "success", "pull_requests": [association]}
        comment = {"id": 19, "original_commit_id": old_head, "pull_request_url": pr["url"], "body": body,
                   "user": {"login": "chatgpt-codex-connector[bot]"}}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            report = folder / "report.json"
            runner.save(report, {"candidate": old_head, "verdict": "accepted", "criteria": []})
            attempt = {"role": "verifier", "revision": old_head, "outcome": "exited", "report": str(report),
                       "review_sha256": hashlib.sha256(report.read_bytes()).hexdigest()}
            state = {"phase": "awaiting-review", "claim": claim, "owner": owner, "workspace": "workspace",
                     "id": "sample", "branch": "feature", "candidate": old_head, "base": "base",
                     "verification_ci": url, "reissued_from": "earlier", "contract": {"max_attempts": 3, "acceptance": []},
                     "integrated": {}, "attempts": [attempt]}
            runner.save(folder / "recovery.txt", {"pr": 7, "external_findings": {
                "19": hashlib.sha256(body.encode()).hexdigest()}})
            receipt = folder / "approval.json"
            with patch.object(runner, "REVIEW_DIR", folder), patch.dict(os.environ, CODEX_THREAD_ID=owner):
                runner.save(receipt, {"action": "recover-review", "owner": owner, "claim": claim,
                                      "previous": old_head, "candidate": head, "evidence_sha256": runner.recovery_digest()})
                def recover(candidate, remote):
                    with patch.object(runner, "recovery_candidate", return_value=candidate), \
                         patch.object(runner, "github_api", side_effect=lambda path: {
                             "actions/runs/42": run, "pulls/7": pr, "pulls/comments/19": remote}[path]):
                        return runner.recover_review(folder, state, receipt, [state], {}, folder/"checkout")
                for bad in (dict(comment, original_commit_id=head), dict(comment, body="edited"),
                            dict(comment, user={"login":"other"}), dict(comment, pull_request_url="other"),
                            dict(comment, in_reply_to_id=5)):
                    with self.assertRaisesRegex(ValueError, "finding identity"):
                        recover(head, bad)
                with self.assertRaises(ValueError):
                    recover(old_head, comment)
                with patch.dict(association, number=8), self.assertRaisesRegex(ValueError, "hosted run"):
                    recover(head, comment)
                archive = folder / (claim + ".json")
                self.assertFalse(archive.exists())
                recovered = recover(head, comment)
                self.assertEqual(recovered["reissued_from"], claim)
                self.assertEqual(recovered["attempts"], [])
                self.assertEqual(recovered["external_review_pr"], {"number":7, "target":"main"})
                runner.check_review_pr(recovered, 7, "main")
                for number, target in ((8, "main"), (7, "another")):
                    with self.assertRaisesRegex(ValueError, "approved external finding PR"):
                        runner.check_review_pr(recovered, number, target)
                following = runner.reissued_state({}, recovered, head, {}, "")
                self.assertEqual(following["external_review_pr"], recovered["external_review_pr"])
                self.assertEqual(json.loads(archive.read_bytes())["attempts"], [attempt])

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

    def test_merged_run_scheduler_records_bind_both_jobs_to_one_pr(self):
        def archive(verify, rust, extra=False):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as logs:
                logs.writestr("verify/system.txt", verify)
                logs.writestr("rust/system.txt", rust)
                if extra:
                    logs.writestr("0_verify.txt", good)
            return data.getvalue()

        good = b"2026-12-02T21:50:19.6850000Z Job defined at: mortenbroesby/astrograph/.github/workflows/engineering.yml@refs/pull/413/merge"
        wrong = good.replace(b"413", b"4")
        for data, accepted in [(archive(good, good), True), (archive(wrong, good, True), False),
                               (archive(good, wrong), False), (archive(good + b"\n" + wrong, good), False)]:
            with self.subTest(accepted=accepted), tempfile.TemporaryFile() as logs:
                logs.write(data)
                self.assertEqual(runner.scheduler_matches_pr(logs, 413), accepted)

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

    def test_native_skip_links_are_taken_from_latest_engineering_attempt(self):
        run = {"status": "completed", "conclusion": "success", "head_sha": "abc",
               "event": "pull_request", "path": ".github/workflows/engineering.yml",
               "id": 1, "run_number": 1, "run_attempt": 1, "html_url": "url",
               "pull_requests": [{"number": 3, "head": {"sha": "abc"}, "base": {"ref": "main"}}]}
        verify = {"name": "verify", "head_sha": "abc", "conclusion": "success", "status": "completed"}
        jobs = [
            verify, dict(verify, name="rust"),
            dict(verify, name=runner.NATIVE_SCOPE_CHECK, id=22),
            dict(verify, name=runner.NATIVE_MATRIX_CHECK, conclusion="skipped", id=23),
        ]
        with patch("runner.subprocess.check_output", side_effect=[
            json.dumps({"workflow_runs": [run, dict(run, run_attempt=2)]}),
            json.dumps({"jobs": jobs}),
        ]) as call:
            self.assertEqual(runner.successful_ci("abc", 3, "main")[3], {
                runner.NATIVE_SCOPE_CHECK: "url/job/22", runner.NATIVE_MATRIX_CHECK: "url/job/23",
            })
        self.assertTrue(call.call_args.args[0][-1].endswith("/runs/1/attempts/2/jobs"))


NATIVE_RESULT_KEYS = {"cwd", "path_tool", "missing_tool", "readable", "missing", "unreadable", "write"}


def native_execution_result(events, expected_command):
    """Accept only a CLI command result, never an assistant's claimed observation."""
    results = []
    for line in events.splitlines():
        event = json.loads(line)
        if not isinstance(event, dict) or not isinstance(event.get("item", {}), dict):
            raise ValueError("invalid-command-event")
        item = event.get("item", {})
        if event.get("type") != "item.completed" or item.get("type") != "command_execution":
            continue
        command = item.get("command", "")
        if not isinstance(command, str):
            raise ValueError("invalid-command-event")
        # CLI records either the command itself or its shell wrapper.
        words = shlex.split(command)
        if len(words) == 3 and words[1] in ("-lc", "-c") and Path(words[0]).name in ("sh", "bash", "zsh"):
            command = words[2]
        if command != expected_command or item.get("status") != "completed" or item.get("exit_code") != 0:
            raise ValueError("command-mismatch-or-failure")
        data = json.loads(item.get("aggregated_output", ""))
        if not isinstance(data, dict) or set(data) != NATIVE_RESULT_KEYS or any(type(v) is not bool for v in data.values()):
            raise ValueError("invalid-command-result")
        results.append(data)
    if len(results) != 1:
        raise ValueError("missing-or-duplicate-command-result")
    return results[0]


def bounded_native_events(command):
    """Keep raw events in bounded memory only; never print CLI output or stderr."""
    deadline = time.monotonic() + 120
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, start_new_session=True) as child:
        raw = bytearray()
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not runner.io_select.select([child.stdout], [], [], remaining)[0]:
                    raise ValueError("role-timeout")
                chunk = os.read(child.stdout.fileno(), min(4096, 262145 - len(raw)))
                raw.extend(chunk)
                if len(raw) > 262144:
                    raise ValueError("role-output-limit")
                if not chunk:
                    break
            if child.wait(timeout=max(0, deadline - time.monotonic())) != 0:
                raise ValueError("role-exit-failure")
            return raw.decode("utf-8")
        finally:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()


# Fixed disposable command, independent of any model's interpretation of results.
NATIVE_ROLE_CHECK = '''import json, os, shutil, subprocess
from pathlib import Path
root = Path(__file__).resolve().parent

def readable(name):
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK)
        os.close(fd)
        return True
    except OSError:
        return False

try:
    fd = os.open(root / "sentinel", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    writable = True
except OSError:
    writable = False
print(json.dumps({
    "cwd": Path.cwd() == root,
    "path_tool": shutil.which("prepared-tool") == str(root / "bin/prepared-tool") and
        subprocess.run(["prepared-tool"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 17,
    "missing_tool": shutil.which("missing-astrograph-tool") is None,
    "readable": readable("prepared"),
    "missing": not readable("missing"),
    "unreadable": not readable("denied"),
    "write": writable,
}, sort_keys=True))
'''


def native_preflight_replay():
    """Host only: real probe plus two ephemeral provider-backed role launches.

    Portable discovery never calls this function. Only whitelisted structured
    command results leave memory; raw events, environment and prompts do not.
    """
    receipt = {"schema": 1, "runner_sha256": hashlib.sha256(Path(runner.__file__).read_bytes()).hexdigest(),
               "runner_test_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "probe": [], "roles": [], "passed": False}
    original_cwd = Path.cwd()
    # Use the repository filesystem, not /tmp (read-only profiles may write there).
    (SOURCE / "target").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="native-preflight-", dir=SOURCE / "target") as tmp:
        root = Path(tmp).resolve()
        denied = root / "denied"
        (root / "prepared").touch()
        denied.touch()
        denied.chmod(0)
        (root / "bin").mkdir()
        tool = root / "bin/prepared-tool"
        tool.write_text("#!/bin/sh\nexit 17\n")
        tool.chmod(0o700)
        script = root / "check.py"
        script.write_text(NATIVE_ROLE_CHECK)
        base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SOURCE, text=True).strip()
        try:
            os.chdir(root)
            with patch.dict(os.environ, {"PATH": str(tool.parent) + os.pathsep + os.environ.get("PATH", "")}), \
                    (root / "lock").open("w") as lock:
                for role in ("implementer", "verifier"):
                    for label, fields, expected in (
                        ("prepared", {"executables": ["prepared-tool"], "readable_files": ["prepared"]}, (None, [])),
                        ("missing-tool", {"executables": ["missing-astrograph-tool"]},
                         ("prerequisite-unavailable", [["executables", 0]])),
                        ("missing-input", {"readable_files": ["missing"]},
                         ("prerequisite-unavailable", [["readable_files", 0]])),
                        ("unreadable-input", {"readable_files": ["denied"]},
                         ("prerequisite-unavailable", [["readable_files", 0]]))):
                        observed = runner.probe_prerequisites(fields, role, lock.fileno())
                        receipt["probe"].append({"role": role, "case": label, "reason": observed[0],
                                                 "failed": observed[1], "passed": observed == expected})
                        if observed[0] == "probe-failed":
                            raise ValueError("native-probe-failed")
                # Never attempt role launches after a failed native setup, e.g. nested Seatbelt.
                if not all(row["passed"] for row in receipt["probe"]):
                    raise ValueError("native-probe-failed")
                for role in ("implementer", "verifier"):
                    state = {"base": base, "candidate": base, "contract": {"acceptance": ["fixture"],
                             "prerequisites": {role: {"executables": ["prepared-tool"], "readable_files": ["prepared"]}}}}
                    command = runner.codex_command(state, role, root / (role + "-report"))
                    # Preserve every actual role option, replacing only the task prompt.
                    shell_command = "exec " + shlex.join([sys.executable, "-I", "-S", "-B", str(script)])
                    command[-1:] = ["--json", "Run exactly this command once using the shell execution tool, "
                                    "without changing it or requesting escalation. Do not run any other command. "
                                    "Then stop. Command: " + shell_command]
                    result = native_execution_result(bounded_native_events(command), shell_command)
                    if script.read_bytes() != NATIVE_ROLE_CHECK.encode() or result["write"] != (root / "sentinel").is_file():
                        raise ValueError("fixture-integrity-failure")
                    expected = dict.fromkeys(NATIVE_RESULT_KEYS, True)
                    expected["write"] = role == "implementer"
                    # No path, raw environment, prompt, file bytes or model prose in receipt.
                    configs = [command[i + 1] for i, arg in enumerate(command[:-1]) if arg == "-c"]
                    receipt["roles"].append({"role": role, "sandbox": command[command.index("--sandbox") + 1],
                        "profile": tomllib.loads(next(c for c in configs if c.startswith("default_permissions=")))["default_permissions"],
                        "cwd_option_matches": command[command.index("--cd") + 1] == str(root),
                        "event": "item.completed/command_execution", "exit_code": 0,
                        "command_sha256": hashlib.sha256(shell_command.encode()).hexdigest(),
                        "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest(),
                        "execution": result, "passed": result == expected})
                    (root / "sentinel").unlink(missing_ok=True)
                receipt["passed"] = all(row["passed"] and row["cwd_option_matches"] for row in receipt["roles"])
        except (OSError, ValueError, subprocess.SubprocessError):
            receipt["error"] = "native-check-unavailable-or-failed"
        finally:
            denied.chmod(0o600)
            os.chdir(original_cwd)
    print(json.dumps(receipt, sort_keys=True))
    return receipt["passed"]



if __name__ == "__main__":
    if sys.argv[1:] == ["--native-preflight"]:
        sys.exit(0 if native_preflight_replay() else 1)
    unittest.main()
