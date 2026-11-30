"""Checker controls; the production replay is trial.py BINARY PREPARED."""

from pathlib import Path
import tempfile
import unittest

import trial


class Scripted:
    def __init__(self, results):
        self.results = iter(results)
        self.calls = 0

    def result(self, tool, args):
        self.calls += 1
        return next(self.results)


def result(payload, **metadata):
    value = {"content": [{"type": "text", "text": trial.encoded(payload).decode()}]}
    if metadata:
        value["structuredContent"] = metadata
    return value


class TrialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=trial.HERE, prefix="test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        data = "// λ\r\nimport { go } from './b';\r\nfunction go() {}".encode()
        (self.root / "a.ts").write_bytes(data)
        a = data.index(b"import")
        b = data.index(b"\r\n", a)
        self.row = dict(path="a.ts", start_byte=a, end_byte=b,
                        start_line=2, end_line=2, excerpt=data[a:b].decode())
        a = data.index(b"function")
        self.destination = dict(path="a.ts", start_byte=a, end_byte=len(data),
                                start_line=3, end_line=3, excerpt=data[a:].decode())
        self.payload = dict(status="resolved", kind="import", **{
            "import": self.row, "destination": self.destination})

    def test_exact_unicode_crlf_and_shift_rejection(self):
        self.assertEqual(trial.verify_row(self.root, self.row), trial.blob((self.root / "a.ts").read_bytes()))
        wrong = dict(self.row, start_byte=self.row["start_byte"]-1)
        with self.assertRaisesRegex(ValueError, "stale"):
            trial.verify_row(self.root, wrong)

    def test_same_length_stale_evidence_rejected_atomically(self):
        (self.root / "a.ts").write_bytes((self.root / "a.ts").read_bytes().replace(b"go", b"no"))
        response, _, _ = trial.collect(Scripted([result(self.payload)]), self.root, (("a.ts", "go"),))
        self.assertEqual(response["evidence"], [])
        self.assertEqual(response["bindings"], [])
        self.assertEqual(len(response["failures"]), 1)

    def test_dedup_source_identity_span_and_repeated_seed(self):
        server = Scripted([result(self.payload)])
        response, _, _ = trial.collect(server, self.root, (("a.ts", "go"), ("a.ts", "go")))
        self.assertEqual(server.calls, 1)
        trial.add_binding(response, self.root, ("a.ts", "another"), self.payload)
        self.assertEqual(len(response["sources"]), 1)
        self.assertEqual(len(response["evidence"]), 2)
        self.assertEqual(len(response["bindings"]), 2)
        # Identical bytes in a different checkout must not be interned together.
        other = self.root / "other"
        other.mkdir()
        (other / "a.ts").write_bytes((self.root / "a.ts").read_bytes())
        trial.add_binding(response, other, ("a.ts", "go"), self.payload)
        self.assertEqual(len(response["sources"]), 2)
        self.assertEqual(len(response["evidence"]), 4)

    def test_partial_unresolved_ambiguous_and_truncation_are_distinct(self):
        server = Scripted([result(dict(status="unresolved", reason="unsupported"), source_coverage="partial"),
                           result(dict(status="ambiguous", destinations=["x", "y"], budget_truncated=True))])
        response, _, work = trial.collect(server, self.root, (("a", "x"), ("b", "y")))
        self.assertTrue(response["partial_coverage"])
        self.assertEqual(len(response["unresolved"]), 1)
        self.assertEqual(len(response["ambiguous"]), 1)
        self.assertEqual(response["truncation"], ["tool_result"])
        self.assertEqual(response["failures"], [])
        self.assertEqual(work["underlying_operations"], 2)

    def test_depth_operations_and_inspection_stop_before_call(self):
        for change, reason in ((dict(depth=0), "depth"),
                               (dict(operations=0), "operations"),
                               (dict(inspected_bytes=8191), "inspected_bytes")):
            server = Scripted([])
            response, _, work = trial.collect(server, self.root, caps=dict(trial.CAPS, **change))
            self.assertEqual(server.calls, 0)
            self.assertEqual(work["inspected_bytes"], 0)
            self.assertEqual(response["truncation"], [reason])

    def test_exact_delivery_boundary_and_one_byte_less(self):
        response, _, work = trial.collect(Scripted([result(self.payload)]), self.root, (("a.ts", "go"),))
        size = work["delivered_bytes"]
        exact, _, exact_work = trial.collect(Scripted([result(self.payload)]), self.root, (("a.ts", "go"),),
                                            dict(trial.CAPS, delivered_bytes=size))
        self.assertEqual(exact, response)
        self.assertEqual(exact_work["delivered_bytes"], size)
        short, _, short_work = trial.collect(Scripted([result(self.payload)]), self.root, (("a.ts", "go"),),
                                            dict(trial.CAPS, delivered_bytes=size-1))
        self.assertEqual(short["bindings"], [])
        self.assertEqual(short["truncation"], ["delivered_bytes"])
        self.assertLessEqual(short_work["delivered_bytes"], size-1)

    def test_tool_budget_violation_is_not_silently_counted(self):
        with self.assertRaisesRegex(ValueError, "violated"):
            trial.collect(Scripted([result(self.payload)]), self.root, (("a.ts", "go"),),
                          dict(trial.CAPS, per_call_bytes=256))

    def test_status_metadata_overflow_is_explicitly_truncated(self):
        raw = result(dict(status="unresolved", reason="x" * 1000), source_coverage="partial")
        response, _, work = trial.collect(Scripted([raw]), self.root, (("a.ts", "go"),),
                                          dict(trial.CAPS, delivered_bytes=512))
        self.assertEqual(response["bindings"], [])
        self.assertEqual(response["truncation"], ["delivered_bytes"])
        self.assertTrue(response["partial_coverage"])
        self.assertLessEqual(work["delivered_bytes"], 512)

    def test_live_verifier_rejects_path_escape(self):
        with self.assertRaisesRegex(ValueError, "outside checkout"):
            trial.verify_row(self.root, dict(self.row, path="../outside.ts"))

    def test_individual_delivery_counts_actual_raw_results(self):
        raw = result(self.payload)
        _, results, work = trial.collect(Scripted([raw]), self.root, (("a.ts", "go"),), arm="individual")
        self.assertEqual(work["delivered_bytes"], len(trial.encoded(raw)))
        self.assertEqual(results, [raw])
        response, _, work = trial.collect(Scripted([raw]), self.root, (("a.ts", "go"),),
                                          dict(trial.CAPS, delivered_bytes=len(trial.encoded(raw))-1), arm="individual")
        self.assertEqual(work["inspected_bytes"], len(trial.encoded(raw)))
        self.assertEqual(work["delivered_bytes"], 0)
        self.assertEqual(response["truncation"], ["delivered_bytes"])


if __name__ == "__main__":
    unittest.main()
