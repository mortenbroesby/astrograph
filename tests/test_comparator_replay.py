import copy
import json
import unittest

from benchmarks.comparators import replay
from benchmarks.comparators.source import source_bytes
from benchmarks.comparators.workflow import artifact


class ComparatorReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((replay.HERE / "attempts.json").read_bytes())
        cls.objects = json.loads((replay.HERE / "source-objects.json").read_bytes())

    def test_committed_roster_and_stage_grades(self):
        a, b, c, d = replay.replay(self.record, self.objects)
        self.assertTrue(all(not row["missing"] and row["discovered"] for row in (a, b, c, d)))
        self.assertEqual((a["relevance_rank"], b["relevance_rank"]), (None, None))
        self.assertEqual((c["relevance_rank"], c["native_expansion"]), (4, []))
        self.assertEqual((d["relevance_rank"], d["native_expansion"]), (1, ["cache", "different", "equal", "invoke"]))
        self.assertEqual(replay.replay(self.record, self.objects), [a, b, c, d])

    def test_rehashed_wrong_file_bytes_do_not_supply_hook_evidence(self):
        record = copy.deepcopy(self.record)
        event = record["attempts"][1]["events"][1]
        self.assertEqual(event["path"], "src/react/shallow.ts")
        other = source_bytes(self.objects, "src/vanilla/shallow.ts")
        event["source"] = artifact(b"".join(other.splitlines(keepends=True)[:event["last"]]))
        with self.assertRaisesRegex(ValueError, "wrong source"):
            replay.replay(record, self.objects)

    def test_modified_artifact_including_unsuccessful_command_is_rejected(self):
        record = copy.deepcopy(self.record)
        event = record["attempts"][0]["events"][0]
        event.update(returncode=2, error=None)
        event["stderr"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            replay.replay(record, self.objects)

    def test_missing_attempt_and_missing_followup_are_rejected(self):
        for delete in (lambda r: r["attempts"].pop(), lambda r: r["attempts"][1]["events"].pop()):
            record = copy.deepcopy(self.record)
            delete(record)
            with self.assertRaises(ValueError):
                replay.replay(record, self.objects)

    def test_failed_setup_is_retained(self):
        record = json.loads((replay.HERE / "first-capture.json").read_bytes())
        grades = replay.replay(record, self.objects)
        self.assertEqual(len(grades), 4)
        self.assertEqual(grades[-1]["errors"], [["input-setup", "CalledProcessError", None]])
        self.assertFalse(grades[-1]["discovered"])
        self.assertEqual(len(grades[-1]["missing"]), 4)

    def test_corrupt_git_objects_are_rejected(self):
        objects = {**self.objects, replay.PROTOCOL["tree"]: ""}
        with self.assertRaisesRegex(ValueError, "Git object digest"):
            replay.replay(self.record, objects)
