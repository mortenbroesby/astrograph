import json
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import native_trial, replay


class NativeCounterTests(unittest.TestCase):
    def test_repeated_positive_final_snapshot_is_ambiguous_in_memory(self):
        first = dict(input_tokens=11, output_tokens=2)
        observations = [first, dict(first)]
        row = dict(client='codex', version=native_trial.PINNED_CODEX, process_status=0,
                   event_stream_complete=True, final_usage_observed=True, usage_observations=observations)
        self.assertIsNone(native_trial.normalized_tokens(row))
        self.assertEqual(row['usage_observations'], [first, first])

    def test_invalid_and_default_zero_counters_in_memory(self):
        first = dict(input_tokens=11, cached_input_tokens=1, output_tokens=2)
        last = dict(input_tokens=20, cached_input_tokens=3, output_tokens=4, reasoning_output_tokens=2)
        row = dict(client='codex', version=native_trial.PINNED_CODEX, process_status=0,
                   event_stream_complete=True, final_usage_observed=True, usage_observations=[first, last])
        self.assertEqual(native_trial.normalized_tokens(row)['total'], 24)
        for invalid in (dict(last, input_tokens=True), dict(last, input_tokens=-1),
                        dict(last, cached_input_tokens=21), dict(last, reasoning_output_tokens=5),
                        dict(last, input_tokens=10), {}, None):
            with self.subTest(invalid=invalid):
                self.assertIsNone(native_trial.normalized_tokens(dict(row, usage_observations=[first, invalid])))
        self.assertIsNone(native_trial.normalized_tokens(dict(row, usage_observations=[
            dict(input_tokens=0, output_tokens=0, cached_input_tokens=0)])))


class NativeTrialTests(unittest.TestCase):
    def setUp(self):
        self.question = json.loads((replay.ROOT / 'questions.json').read_text())[0]
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        (self.run / 'events').write_text('')

    def summarize(self):
        return native_trial.summary('codex', self.question, 1, self.run, 0, 1.0, 'test')

    def test_failed_parsed_response_is_retained_without_extra_fields(self):
        payload = {'answer': 'wrong', 'path': 'price.ts', 'start': 3, 'end': 3,
                   'excerpt': 'wrong', 'secret': 'do not retain'}
        (self.run / 'answer').write_text(json.dumps(payload))
        result = self.summarize()
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(result['response'], {k: v for k, v in payload.items() if k != 'secret'})

    def test_malformed_event_produces_sanitized_failure(self):
        (self.run / 'events').write_text('{secret malformed event')
        result = self.summarize()
        self.assertEqual(result['status'], 'failed')
        self.assertNotIn('secret', json.dumps(result))

    def test_nonzero_preserves_emitted_usage(self):
        usage = {"input_tokens": 20, "output_tokens": 4}
        (self.run / "events").write_text(json.dumps({"type": "turn.completed", "usage": usage}) + "\n")
        result = native_trial.summary("codex", self.question, 1, self.run, 1, 1.0, "codex-cli 0.162.1")
        self.assertEqual(result["native_usage"], usage)
        self.assertEqual(result["status"], "failed")

    def test_real_process_preserves_nonzero_and_timeout_usage(self):
        script = self.run / "fake-client"
        script.write_text("#!/usr/bin/env python3\nimport json, sys, time\n"
                          "print(json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 20, 'cached_input_tokens': 3, 'output_tokens': 4}}), flush=True)\n"
                          "time.sleep(30) if 'timeout' in sys.argv else None\n"
                          "sys.exit(1)\n")
        script.chmod(0o755)
        for mode in ("failure", "timeout"):
            with self.subTest(mode=mode), patch.object(native_trial, "command", return_value=[sys.executable, str(script), mode]), \
                    patch.object(native_trial.subprocess, "check_output", return_value="codex-cli 0.162.1\n"):
                original_run = native_trial.subprocess.run
                def bounded(*args, **kwargs):
                    kwargs["timeout"] = 5 if mode == "timeout" else 20
                    return original_run(*args, **kwargs)
                with patch.object(native_trial.subprocess, "run", side_effect=bounded):
                    result = native_trial.run_client("codex", self.question, 1, self.run, self.run, "")
                self.assertEqual(result["native_usage"]["input_tokens"], 20)
                self.assertFalse(result["usage_complete"])
                self.assertIsNone(result["normalized_tokens"])
                self.assertEqual(result["process_status"], "timeout" if mode == "timeout" else 1)

    def test_missing_answer_produces_failure(self):
        self.assertEqual(self.summarize()['status'], 'failed')

    def test_oversized_and_nested_response_is_not_retained(self):
        (self.run / 'answer').write_text(json.dumps({'answer': 'x' * 100000, 'path': {'secret': 'x'}}))
        result = self.summarize()
        self.assertEqual(result['status'], 'failed')
        self.assertNotIn('secret', json.dumps(result))
        self.assertLess(len(json.dumps(result)), 10000)

    def test_cumulative_snapshots_and_invalid_counters(self):
        def capture(values):
            (self.run / 'events').write_text('\n'.join(json.dumps(
                {'type': 'turn.completed', 'usage': v}) for v in values))
            return native_trial.summary('codex', self.question, 1, self.run, 0, 1, 'codex-cli 0.162.1')
        first = dict(input_tokens=11, cached_input_tokens=1, output_tokens=2)
        last = dict(input_tokens=20, cached_input_tokens=3, output_tokens=4, reasoning_output_tokens=2)
        result = capture([first, last])
        self.assertEqual(result['normalized_tokens']['total'], 24)
        for invalid in (dict(last, input_tokens={'private': 'secret'}), dict(last, input_tokens=True),
                        dict(last, cached_input_tokens=21), dict(last, reasoning_output_tokens=5),
                        dict(last, input_tokens=10), {}, None, dict(last, cache_write_input_tokens=-1)):
            with self.subTest(invalid=invalid):
                row = capture([first, invalid])
                self.assertIsNone(row['normalized_tokens'])
                self.assertFalse(row['usage_complete'])
                self.assertNotIn('secret', json.dumps(row))
        self.assertIsNone(capture([dict(input_tokens=0, output_tokens=0, cached_input_tokens=0)])['normalized_tokens'])

    def test_real_clients_and_offline_replay(self):
        from benchmarks import fresh_native_replay as offline
        import os
        from copy import deepcopy
        executable = self.run / "codex"
        answer = json.loads((replay.ROOT / "runs/targeted-read.json").read_text())[0]
        run_dir = self.run / "private"
        run_dir.mkdir()
        fixture = """import json, os, pathlib, sys, time
if sys.argv[1:] == ["--version"]:
    print("codex-cli 0.162.1")
    sys.exit()
mode = os.environ["SCENARIO"]
for usage in [{"input_tokens":11,"cached_input_tokens":1,"output_tokens":2},
              {"input_tokens":20,"cached_input_tokens":3,"output_tokens":4}]:
    print(json.dumps({"type":"turn.completed","usage":usage}), flush=True)
path = pathlib.Path(sys.argv[sys.argv.index("-o")+1])
data = json.loads(os.environ["ANSWER"])
if mode == "wrong":
    data["answer"] = "wrong"
if mode == "malformed":
    print("private-sentinel")
if mode == "timeout":
    time.sleep(30)
path.write_text(json.dumps(data) if mode != "bad-answer" else "invalid")
sys.exit(17 if mode == "nonzero" else 0)
"""
        executable.write_text("#!" + sys.executable + "\n" + fixture)
        executable.chmod(0o700)
        rows = []
        for trial, mode in enumerate(("passed", "wrong", "malformed", "nonzero", "timeout", "bad-answer", "missing"), 1):
            with self.subTest(mode=mode):
                if mode == "missing":
                    executable.unlink()
                with patch.dict(os.environ, {"PATH": str(self.run), "SCENARIO": mode, "ANSWER": json.dumps(answer)}), \
                        patch.object(native_trial, "MODEL_TIMEOUT_SECONDS", 5 if mode == "timeout" else 20):
                    row = native_trial.run_client("codex", self.question, trial, run_dir, self.run, "private-sentinel")
                expected = "passed" if mode == "passed" else "unavailable" if mode == "missing" else "failed"
                self.assertEqual(row["verdict"], expected)
                self.assertEqual(row["usage_complete"], mode in ("passed", "wrong", "bad-answer"))
                self.assertNotIn("private-sentinel", json.dumps(row))
                self.assertEqual(row["usage_observations"] != [], mode != "missing")
                self.assertEqual(row["model_command_seconds"] is None, mode == "missing")
                self.assertEqual(row["source_sha256"], self.question["sha256"])
                rows.append(row)
        export = os.environ.get("ASTROGRAPH_MATRIX_EXPORT")
        if export:
            directory = Path(export)
            for mode, row in zip(("passed", "wrong", "malformed", "nonzero", "timeout", "bad-answer", "missing"), rows):
                (directory / (mode + ".json")).write_text(json.dumps(row, indent=2) + "\n")
        report = offline.summarize(rows)
        group = next(g for g in report["groups"] if g["version"])
        self.assertEqual((group["attempts"], group["grounded_successes"]), (6, 1))
        self.assertIsNone(group["tokens_per_grounded_success"])
        self.assertEqual(offline.summarize(rows[:2])["groups"][0]["tokens_per_grounded_success"], 48)
        for field, value in (("usage_complete", False), ("verdict", "failed"), ("schema_version", True),
                             ("suite", "native-full-corpus"), ("source_sha256", None), ("elapsed_seconds", 99)):
            wrong = deepcopy(rows[0])
            wrong[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                offline.summarize([wrong])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            offline.summarize([rows[0], rows[0]])
        record_file = self.run / "record.json"
        record_file.write_text(json.dumps(rows[0]))
        import subprocess
        result = subprocess.run([sys.executable, "-B", str(replay.ROOT / "fresh_native_replay.py"), str(record_file)],
                                text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout)["groups"][0]["tokens_per_grounded_success"], 24)

    def test_known_totals_with_unknown_subsets_and_unpinned_writer(self):
        (self.run / "events").write_text("\n".join(json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": i, "output_tokens": o}}) for i, o in ((11, 2), (20, 4))))
        row = native_trial.summary("codex", self.question, 1, self.run, 0, 1, native_trial.PINNED_CODEX)
        self.assertEqual(row["normalized_tokens"]["total"], 24)
        self.assertIsNone(row["normalized_tokens"]["uncached_input"])
        self.assertIsNone(row["normalized_tokens"]["reasoning_output"])
        unknown = native_trial.summary("codex", self.question, 1, self.run, 0, 1, "other version")
        self.assertEqual(row["usage_observations"], unknown["usage_observations"])
        self.assertIsNone(unknown["normalized_tokens"])

    def test_copilot_usage_reports_only_known_numeric_fields(self):
        data = {"tokenDetails": {"cache_read": {"tokenCount": 12, "private": "sentinel"},
                                 "output": {"tokenCount": {"sentinel": 5}}, "secret": "sentinel"},
                "totalNanoAiu": {"sentinel": 2}, "totalPremiumRequestCost": 1,
                "modelMetrics": {"gpt-6-luna": {}, "private sentinel": {"key": "sentinel"}}}
        (self.run / "usage").write_text(json.dumps(data))
        row = native_trial.summary("copilot", self.question, 1, self.run, 17, 1, "test")
        self.assertNotIn("sentinel", json.dumps(row))
        self.assertEqual(row["model"], ["gpt-6-luna"])
        self.assertEqual(row["native_usage"]["tokenDetails"]["cache_read"], {"tokenCount": 12})
        self.assertIsNone(row["native_usage"]["tokenDetails"]["output"]["tokenCount"])
        self.assertIsNone(row["normalized_tokens"])
