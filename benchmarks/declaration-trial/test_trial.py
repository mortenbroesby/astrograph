import json
import unittest

from run import HERE, measure


class TrialScoring(unittest.TestCase):
    def test_alias_reference_is_not_a_definition(self):
        source = (HERE / "fixture/card.tsx").read_bytes().splitlines(keepends=True)[0]
        hit = dict(path="card.tsx", start_byte=0, end_byte=len(source), start_line=1,
                   end_line=1, excerpt=source.decode())
        reply = {"result": {"content": [{"text": json.dumps([hit])}],
                            "structuredContent": {"source_coverage": "partial"}}}
        case = {"id": "alias", "definitions": []}
        with self.assertRaisesRegex(ValueError, "extra 1"):
            measure(reply, case, HERE / "fixture", 2048, "declarations")
        hit["start_byte"] = 1
        reply["result"]["content"][0]["text"] = json.dumps([hit])
        with self.assertRaisesRegex(ValueError, "wrong citation bytes"):
            measure(reply, case, HERE / "fixture", 2048, "lexical")
