import copy
import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.aider.capture import HERE, P, identity, sections
from benchmarks.aider.replay import replay, verify_raw


class AiderReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((HERE / "record.json").read_bytes())
        cls.objects = json.loads((HERE.parent / "comparators/source-objects.json").read_bytes())
        cls.objects.update(json.loads((HERE / "extra-source-objects.json").read_bytes()))

    def test_repeat_replay(self):
        first = replay(self.record, self.objects)
        self.assertEqual(first, replay(self.record, self.objects))
        self.assertEqual([r["task"] for r in first["attempts"]], P["order"])
        self.assertEqual(first["shared_setup_attempts"], len(self.record["setup"]))
        self.assertTrue(any(r["recovered_facts"] for r in first["attempts"]))
        self.assertTrue(all(r["provider_tokens"] is None for r in first["attempts"]))

    def test_explicit_checkpoint_after_lookup_and_completed_removal(self):
        record = copy.deepcopy(self.record)
        record["attempts"] = record["attempts"][:1]
        record["attempts"][0]["events"].pop()
        record["checkpoint"] = "development-context-pending"
        report = replay(record, self.objects)
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["attempts"][0]["outcome"], "context-pending")
        del record["attempts"][0]["events"][0]["matches"]
        self.assertEqual(replay(record, self.objects)["status"], "incomplete")
        del record["checkpoint"]
        with self.assertRaises(ValueError):
            replay(record, self.objects)
        record = copy.deepcopy(self.record)
        record["attempts"][0]["events"].pop()
        with self.assertRaisesRegex(ValueError, "missing selected-source"):
            replay(record, self.objects)

    def test_map_retry_and_pending_lookup_preserve_the_observed_prefix(self):
        for count, state in enumerate(P["map"]["schedule"]):
            record = copy.deepcopy(self.record)
            record.update(setup=record["setup"][:count], attempts=[], checkpoint="map-" + state + "-pending")
            report = replay(record, self.objects)
            self.assertEqual((report["status"], report["shared_setup_attempts"]), ("incomplete", count))
        for i, task in enumerate(P["order"]):
            record = copy.deepcopy(self.record)
            record["attempts"] = record["attempts"][:i + 1]
            record["attempts"][-1]["events"] = []
            record["checkpoint"] = task + "-lookup-pending"
            result = replay(record, self.objects)
            self.assertEqual(result["attempts"][-1]["outcome"], "lookup-pending")
            self.assertEqual(len(result["attempts"]), i + 1)
            record["checkpoint"] = task + "-context-pending"
            with self.assertRaisesRegex(ValueError, "missing lookup"):
                replay(record, self.objects)

    def test_wrong_file_as_selected(self):
        record = copy.deepcopy(self.record)
        event = next(e for row in record["attempts"] for e in row["events"] if e.get("sections"))
        path, block = next(iter(event["sections"].items()))
        event["sections"][path] = block.replace("USER " + path + "\n", "USER src/not-selected.ts\n",1)
        with self.assertRaisesRegex(ValueError,"source artifact"):
            replay(record, self.objects)

    def test_rehashed_wrong_source(self):
        record = copy.deepcopy(self.record)
        event = next(e for row in record["attempts"] for e in row["events"] if e.get("sections"))
        path, block = next(iter(event["sections"].items()))
        lines = block.splitlines(keepends=True)
        lines[2] = "USER alternate file content\n"
        event["sections"][path] = "".join(lines)
        event["stdout"] = identity(event["sections"][path].encode())
        with self.assertRaisesRegex(ValueError,"wrong source bytes"):
            replay(record, self.objects)

    def test_missing_rows_and_modified_map(self):
        record = copy.deepcopy(self.record)
        record["attempts"].pop()
        with self.assertRaisesRegex(ValueError,"roster"):
            replay(record, self.objects)
        record = copy.deepcopy(self.record)
        event = next(e for e in record["setup"] if "display" in e)
        event["display"] += "src/synthetic.ts:\n"
        with self.assertRaisesRegex(ValueError,"map artifact"):
            replay(record, self.objects)

    def test_raw_map_cannot_be_hidden_by_dropping_its_projection_and_rows(self):
        record = copy.deepcopy(self.record)
        for row in record["attempts"]:
            row["events"].clear()
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for event in record["setup"]:
                stdout = event.pop("display", "").encode()
                event.pop("display_identity", None)
                for stream, data in (("stdout", stdout), ("stderr", b"")):
                    event[stream] = identity(data)
                    (directory / (event["name"] + "." + stream)).write_bytes(data)
            with self.assertRaisesRegex(ValueError, "map differs from native output"):
                verify_raw(record, directory)

    def test_partial_render_cannot_create_complete_section(self):
        self.assertEqual(sections(b"USER a.ts\nUSER ```\nUSER partial\n", ["a.ts"]), {})
