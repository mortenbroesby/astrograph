"""A failed downstream call must not obscure an earlier authenticated response."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from wording_replay import calls_for_attempt


class ToolOutcomeTest(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.assess = SimpleNamespace(
            audit=SimpleNamespace(rows=lambda trace: ({"payload": item} for item in self.events),
                                  event_payload=lambda trace, event, field, kind: event[field]),
            first_request=SimpleNamespace(guidance=SimpleNamespace(requests=lambda stage: (None, [], []))),
            trial=SimpleNamespace(authenticate=Mock()),
            delivery=SimpleNamespace(ASTROGRAPH_NAMESPACE="mcp__astrograph",
                                     attribute_events=Mock(return_value={"exact_spans": ["verified"]})))
        for runtime, cid, status in (("t1", "c1", "completed"), ("t2", "c2", "failed")):
            item = {"type": "function_call_output", "call_id": cid, "output": status}
            self.events.extend([
                dict(type="tool_call_started", tool_call_id=runtime, model_visible_call_id=cid,
                     invocation_payload=dict(tool_name="search_code", tool_namespace="mcp__astrograph")),
                dict(type="tool_call_ended", tool_call_id=runtime, status=status,
                     result_payload=dict(type="direct_response", response_item=item)),
                dict(type="inference_started", request_payload={"input": [dict(item)]})])

    def replay(self):
        return calls_for_attempt(Path("."), None, self.assess)

    def test_completed_and_failed_calls_remain_distinct(self):
        rows = self.replay()
        self.assertEqual([(r["state"], r["exact_spans"]) for r in rows],
                         [("completed", ["verified"]), ("failed", [])])
        self.assess.delivery.attribute_events.assert_called_once()

    def test_altered_provider_output_is_rejected(self):
        self.events[-1]["request_payload"]["input"][0]["output"] = "different"
        with self.assertRaisesRegex(ValueError, "differs from the terminal receipt"):
            self.replay()

    def test_missing_provider_output_is_unknown(self):
        self.events.pop()
        self.assertIsNone(self.replay()[1]["exact_spans"])
