import unittest

from benchmarks.comparators.budget import curve


class BudgetTest(unittest.TestCase):
    def test_complete_response_boundary_and_duplicates(self):
        events = [
            {"cost": 3, "facts": ["a"]},
            {"cost": 2, "facts": ["a", "b"]},
        ]
        self.assertEqual(curve.cutoff(events, {"a", "b"}, 4)["recovered"], ["a"])
        self.assertEqual(curve.cutoff(events, {"a", "b"}, 5)["recovered"], ["a", "b"])
        self.assertEqual(curve.cutoff(events, {"a", "b"}, 6)["recovered"], ["a", "b"])
        self.assertEqual(curve.cutoff(events, {"a", "b"}, 5)["duplicate_evidence"], ["a"])

    def test_frozen_roster_and_source_reject_mutations(self):
        import copy
        import json
        from benchmarks.comparators.capture import HERE
        from benchmarks.comparators.workflow import artifact
        record = json.loads((HERE / "attempts.json").read_bytes())
        objects = json.loads((HERE / "source-objects.json").read_bytes())
        class Encoder:
            def encode_ordinary(self, text):
                return list(text)
        protocol = json.loads(curve.PROTOCOL_PATH.read_bytes())
        baseline = curve.measure(record, objects, Encoder(), protocol)
        self.assertEqual(len(baseline), 4)
        for mutation in ("omitted", "reordered", "source"):
            changed = copy.deepcopy(record)
            if mutation == "omitted":
                changed["attempts"].pop()
            elif mutation == "reordered":
                changed["attempts"][0]["events"].reverse()
            else:
                changed["attempts"][0]["events"][1]["source"] = artifact(b"rehashed wrong source")
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                curve.measure(changed, objects, Encoder(), protocol)

    def test_retained_first_delivery_boundary(self):
        import json
        report = json.loads((curve.PROTOCOL_PATH.parent / "results.json").read_bytes())
        row = report["captures"]["attempts.json"][3]
        events = row["events"]
        facts = {"cache", "different", "equal", "invoke"}
        boundary = row["first_delivery"]["cache"]["cumulative_tokens"]
        self.assertEqual(boundary, 2644)
        self.assertEqual(curve.cutoff(events, facts, boundary - 1)["recovered"], [])
        self.assertEqual(set(curve.cutoff(events, facts, boundary)["recovered"]), facts)
        self.assertEqual(set(curve.cutoff(events, facts, boundary + 1)["recovered"]), facts)
