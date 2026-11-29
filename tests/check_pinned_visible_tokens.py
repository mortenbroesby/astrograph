"""Optional tokenizer contract. Run explicitly with pinned tiktoken and vocabulary."""
from importlib.metadata import version
import unittest

from benchmarks import visible_tokens
from tests import test_visible_tokens as fixtures


class PinnedVisibleTokens(unittest.TestCase):
    def test_o200k_base_multi_call_fallback(self):
        try:
            import tiktoken
        except ModuleNotFoundError as error:
            if error.name != "tiktoken":
                raise
            self.skipTest("Requires the optional benchmark dependency tiktoken==0.14.0.")
        self.assertEqual(version("tiktoken"), "0.14.0")
        fixture = fixtures.VisibleTokens()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.build_fallback_trace()
        encoder = tiktoken.get_encoding("o200k_base")
        result = visible_tokens.measure(fixture.root, lambda text: len(encoder.encode_ordinary(text)))
        self.assertEqual([schema["tokens"] for schema in result["schemas"]], [14])
        self.assertEqual([call["argument_tokens"] for call in result["calls"]], [1, 1, 1])
        self.assertEqual([call["observed_result_tokens"] for call in result["calls"]], [2, 1, None])
        self.assertEqual(result["messages"][0]["part_tokens"], [2])


class PinnedCaptureLifecycle(unittest.TestCase):
    def test_public_cli_with_fixture_codex_cleans_success_and_failure_and_replays_retained_success(self):
        """Only the Codex executable is a fixture. Capture, grading, tokenization and cleanup run normally."""
        import hashlib
        import json
        import os
        from pathlib import Path
        import subprocess
        import sys
        import tempfile

        try:
            import tiktoken
        except ModuleNotFoundError as error:
            if error.name != "tiktoken":
                raise
            self.skipTest("Requires the optional benchmark dependency tiktoken==0.14.0.")
        self.assertEqual(version("tiktoken"), "0.14.0")

        template = fixtures.VisibleTokens()
        template.setUp()
        self.addCleanup(template.doCleanups)
        sentinel = template.build_fallback_trace()
        template.event("rollout_ended", status="completed")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            client = root / "codex"
            client.write_text("#!" + sys.executable + "\n" + '''
import json
import os
from pathlib import Path
import shutil
import sys

if sys.argv[1:] == ["--version"]:
    print("codex-cli 0.162.1")
    sys.exit(0)

target = Path(os.environ["CODEX_ROLLOUT_TRACE_ROOT"])
Path(os.environ["TRACE_LOCATION"]).write_text(str(target))
bundle = target / "trace-test"
shutil.copytree(os.environ["TRACE_TEMPLATE"], bundle)
print('{"type":"thread.started"}')
if os.environ["TRIAL_OUTCOME"] == "failure":
    (bundle / "trace.jsonl").write_text(os.environ["PRIVATE_SENTINEL"])
    print(os.environ["PRIVATE_SENTINEL"], file=sys.stderr)
    sys.exit(7)
source = Path("price.ts").read_text().splitlines()
answer = dict(answer="3", path="price.ts", start=3, end=3, excerpt=source[2])
Path(sys.argv[sys.argv.index("-o") + 1]).write_text(json.dumps(answer))
print(json.dumps(dict(type="turn.completed", usage=dict(input_tokens=11, cached_input_tokens=3,
      cache_write_input_tokens=0, output_tokens=2, reasoning_output_tokens=0))))
''')
            client.chmod(0o700)
            marker = root / "trace-location"
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ["PATH"],
                       TRACE_LOCATION=str(marker), TRACE_TEMPLATE=str(template.bundle),
                       PRIVATE_SENTINEL=sentinel)
            entry = [sys.executable, "-B", str(visible_tokens.ROOT / "visible_tokens.py")]
            for outcome, retain in (("success", False), ("failure", False), ("success", True), ("failure", True)):
                with self.subTest(outcome=outcome, retain=retain):
                    marker.unlink(missing_ok=True)
                    retained = root / ("retained-" + outcome)
                    command = entry + ["capture", "tiny-unit-price", "1"]
                    if retain:
                        command.extend(["--retain", str(retained)])
                    run = subprocess.run(command, capture_output=True, text=True, timeout=90,
                                         env=dict(env, TRIAL_OUTCOME=outcome))
                    self.assertEqual(run.returncode, int(outcome == "failure"), run.stderr)
                    self.assertNotIn(sentinel, run.stdout + run.stderr)
                    report = json.loads(run.stdout)
                    self.assertEqual(report["native"]["launcher_sha256"], hashlib.sha256(client.read_bytes()).hexdigest())
                    traced = Path(marker.read_text())
                    if not retain:
                        self.assertFalse(traced.exists())
                    if outcome == "failure":
                        self.assertEqual(report["native"]["process_status"], 7)
                        self.assertEqual(report["native"]["verdict"], "failed")
                        self.assertIsNone(report["portable"])
                    else:
                        self.assertEqual(report["native"]["verdict"], "passed")
                        self.assertEqual(report["native"]["normalized_tokens"]["total"], 13)
                        self.assertEqual(report["portable"]["observed_schema_tokens"], 14)
                    if retain:
                        self.assertEqual(traced.resolve(), retained.resolve())
                        self.assertEqual(traced.stat().st_mode & 0o777, 0o700)
                        self.assertIn(sentinel, (traced / "trace-test/payloads/1.json").read_text())
                        replay = subprocess.run(entry + ["replay", str(traced)], env=env, text=True,
                                                capture_output=True, timeout=90)
                        self.assertNotIn(sentinel, replay.stdout + replay.stderr)
                        if outcome == "failure":
                            self.assertEqual(replay.returncode, 1)
                        else:
                            self.assertEqual(replay.returncode, 0, replay.stderr)
                            self.assertEqual(json.loads(replay.stdout)["portable"], report["portable"])
                            replay_again = subprocess.run(entry + ["replay", str(traced)], env=env, text=True,
                                                          capture_output=True, timeout=90)
                            self.assertEqual(replay_again.returncode, 0, replay_again.stderr)
                            self.assertEqual(replay.stdout, replay_again.stdout)
                            self.assertNotIn(sentinel, replay_again.stdout + replay_again.stderr)
