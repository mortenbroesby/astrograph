import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from benchmarks import visible_tokens as visible


class VisibleTokens(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bundle = self.root / "trace-test"
        (self.bundle / "payloads").mkdir(parents=True)
        self.write("manifest.json", dict(schema_version=1, rollout_id="r", root_thread_id="t"))
        self.events = []

    def write(self, path, value):
        (self.bundle / path).write_text(json.dumps(value))

    def event(self, kind, **fields):
        seq = len(self.events) + 1
        self.events.append(dict(schema_version=1, seq=seq, thread_id="t", rollout_id="r",
                                payload=dict(type=kind, **fields)))
        (self.bundle / "trace.jsonl").write_text("".join(json.dumps(e) + "\n" for e in self.events))

    def inference(self, request, response):
        n = len(self.events) + 1
        for offset, (body, kind, phase) in enumerate(((request, "request", "started"),
                                                      (response, "response", "completed"))):
            path = f"payloads/{n+offset}.json"
            self.write(path, body)
            ref = dict(path=path, kind=dict(type="inference_" + kind), raw_payload_id=f"raw_payload:{n+offset}")
            self.event("inference_" + phase, inference_call_id=str(n), **{kind + "_payload": ref})

    def build_fallback_trace(self):
        sentinel = "PRIVATE sentinel"
        schema = {"type": "namespace", "tools": [{"description": sentinel}]}
        self.inference({"input": [{"type": "message", "role": "user", "content": [{"type": "input_text", "text": sentinel}]},
                                  {"type": "additional_tools", "tools": [schema]}]}, {"output_items": [
            {"type": "function_call", "call_id": "a", "arguments": "find"},
            {"type": "custom_tool_call", "call_id": "b", "input": "probe"}]})
        self.event("code_cell_started", runtime_cell_id="cell", model_visible_call_id="a")
        self.event("tool_call_started", tool_call_id="internal", requester={"runtime_cell_id": "cell"})
        self.event("tool_call_runtime_ended", tool_call_id="internal", status="failed")
        self.inference({"input": [{"type": "function_call_output", "call_id": "a", "output": sentinel},
                                  {"type": "custom_tool_call_output", "call_id": "b", "output": "ok"}]},
                       {"output_items": [{"type": "function_call", "call_id": "fallback", "arguments": "read"}]})
        self.inference({"input": [{"type": "function_call_output", "call_id": "fallback"}]}, {"output_items": []})
        return sentinel

    def test_multi_call_failed_search_fallback_and_missing_payload(self):
        sentinel = self.build_fallback_trace()
        result = visible.measure(self.root, len)
        self.assertEqual(result["messages"][0]["part_tokens"], [len(sentinel)])
        self.assertEqual(result["model_tool_rounds"], 2)
        self.assertEqual(result["inference_requests"], 3)
        self.assertEqual([c["argument_tokens"] for c in result["calls"]], [4, 5, 4])
        self.assertEqual(result["calls"][0]["runtime_outcomes"], ["failed"])
        self.assertEqual(result["calls"][0]["deliveries"][0]["part_tokens"], [len(sentinel)])
        self.assertIsNone(result["calls"][2]["deliveries"][0]["part_tokens"])
        self.assertIsNone(result["complete_context_tokens"])
        self.assertEqual(result["schemas"][0]["tokens"], len('{"tools":[{"description":"PRIVATE sentinel"}],"type":"namespace"}'))
        self.assertNotIn(sentinel, json.dumps(result))

    def test_unsupported_tool_response_still_counts_one_round(self):
        self.inference({"input": []}, {"output_items": [{"type": "web_search_call"},
                                                       {"type": "web_search_call"}]})
        report = visible.measure(self.root, len)
        self.assertEqual(report["model_tool_rounds"], 1)
        self.assertIn("unsupported_call", report["omissions"])
        self.assertIsNone(report["observed_schema_tokens"])
        self.assertIn("tool_schema", report["omissions"])

    def test_explicit_empty_schemas_are_observed(self):
        self.inference({"input": [], "tools": []}, {"output_items": []})
        report = visible.measure(self.root, len)
        self.assertEqual(report["observed_schema_tokens"], 0)
        self.assertNotIn("tool_schema", report["omissions"])
        self.inference({"tools": [{"name": "a"}], "input": [
            {"type": "additional_tools", "tools": [{"name": "b"}]}]}, {"output_items": []})
        report = visible.measure(self.root, len)
        self.assertEqual(report["schemas"], [{"request": 2, "tokens": 12}, {"request": 2, "tokens": 12}])
        self.assertEqual(report["observed_schema_tokens"], 24)

    def test_invalid_reference_and_missing_file(self):
        self.inference({"input": []}, {"output_items": []})
        path = self.bundle / "payloads/1.json"
        path.unlink()
        with self.assertRaises((ValueError, OSError)):
            visible.measure(self.root, len)
        path.symlink_to(self.bundle / "manifest.json")
        with self.assertRaises(ValueError):
            visible.measure(self.root, len)
        self.events[0]["payload"]["request_payload"]["path"] = "../PRIVATE"
        self.event("rollout_ended", status="completed")
        with self.assertRaises(ValueError):
            visible.measure(self.root, len)

    def test_default_cleanup_preserves_failed_native_without_trace(self):
        paths = []

        def failed_trial(args, directory):
            paths.append(directory)
            self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
            (directory / "PRIVATE_SENTINEL").write_text("private contents")
            return {"verdict": "failed", "process_status": "timeout"}

        fake = SimpleNamespace(get_encoding=lambda _: SimpleNamespace(encode_ordinary=list))
        with patch.dict("sys.modules", tiktoken=fake), patch.object(visible, "version", return_value="0.14.0"), \
                patch.object(visible, "capture", side_effect=failed_trial), \
                patch("sys.argv", ["visible_tokens", "capture", "tiny-unit-price", "1"]), \
                patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(visible.main(), 1)
        self.assertFalse(paths[0].exists())
        self.assertNotIn("PRIVATE", out.getvalue())
        self.assertIsNone(json.loads(out.getvalue())["portable"])
        self.assertEqual(json.loads(out.getvalue())["native"]["process_status"], "timeout")

    def test_malformed_sequence_and_private_error(self):
        self.inference({"input": []}, {"output_items": []})
        self.events[0]["seq"] = 99
        self.event("rollout_ended", status="completed")
        fake = SimpleNamespace(get_encoding=lambda _: SimpleNamespace(encode_ordinary=list))
        with patch.dict("sys.modules", tiktoken=fake), patch.object(visible, "version", return_value="0.14.0"), \
                patch("sys.argv", ["visible_tokens", "replay", str(self.root)]), \
                patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual(visible.main(), 1)
        self.assertNotIn(str(self.root), err.getvalue())
