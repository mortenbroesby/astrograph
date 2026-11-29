import unittest

from benchmarks.predecessor import replay


class PredecessorComparisonTest(unittest.TestCase):
    def test_partial_setup_and_malformed_outputs(self):
        import json
        from benchmarks.comparators.workflow import artifact
        record = json.loads((replay.HERE / 'attempts.json').read_bytes())
        row = record['attempts'][0]
        row['events'] = []
        row['error'] = 'FileNotFoundError'
        result = replay.replay(record, replay.read_objects())[0]
        self.assertIsNone(result['elapsed_ns'])
        self.assertIsNone(result['covered'])
        record = json.loads((replay.HERE / 'attempts.json').read_bytes())
        row = record['attempts'][0]
        row['events'] = row['events'][:2]
        row['events'][1]['stdout'] = artifact(b'{}')
        row['error'] = 'KeyError'
        result = replay.replay(record, replay.read_objects())[0]
        self.assertIsNone(result['covered'])
        self.assertEqual(result['index']['indexedFiles'], 61)
        row['error'] = None
        with self.assertRaisesRegex(ValueError, 'discovery'):
            replay.replay(record, replay.read_objects())
        row['error'] = 'KeyError'
        counters = json.loads(replay.decode(row['events'][0]['stdout']))
        counters['indexedFiles'] = -1
        row['events'][0]['stdout'] = artifact(json.dumps(counters).encode())
        with self.assertRaisesRegex(ValueError, 'index'):
            replay.replay(record, replay.read_objects())

    def test_export_inside_git_worktree_is_rejected(self):
        import subprocess
        import tempfile
        from pathlib import Path
        from benchmarks.predecessor.capture import ensure_isolated_export
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            export = root / 'export'
            export.mkdir()
            with self.assertRaisesRegex(ValueError, 'surrounding Git'):
                ensure_isolated_export(export)

    def test_incomplete_roster_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'roster'):
            replay.validate_roster({'attempts': [{'task': 'development'}]})

    def test_frozen_roster_is_accepted(self):
        replay.validate_roster({'attempts': [{'task': 'development'}, {'task': 'heldout'}]})

    def test_duplicate_and_reordered_rosters_are_rejected(self):
        for tasks in (['development', 'development'], ['heldout', 'development']):
            with self.subTest(tasks=tasks), self.assertRaisesRegex(ValueError, 'roster'):
                replay.validate_roster({'attempts': [{'task': task} for task in tasks]})

    def test_replay_retained_expansions_and_reject_shifted_bytes(self):
        import json
        from benchmarks.comparators.workflow import artifact
        record = json.loads((replay.HERE / "attempts.json").read_bytes())
        objects = replay.read_objects()
        positive = replay.replay(record, objects)
        self.assertEqual(replay.replay(record, objects), positive)
        self.assertIn("declaration", positive[0]["covered"])
        event = next(e for e in record["attempts"][0]["events"] if e["stage"] == "expansion")
        result = json.loads(replay.decode(event["stdout"]))
        changed = result["source"] = result["source"][1:] + " "
        result["items"][0]["source"] = changed
        result["items"][0]["provenance"]["sourceHash"] = "sha256:" + replay.sha(changed.encode())
        event["stdout"] = artifact(json.dumps(result).encode())
        with self.assertRaisesRegex(ValueError, "wrong source bytes"):
            replay.replay(record, objects)

    def test_failure_keeps_discovery_but_cannot_supply_source(self):
        import json
        record = json.loads((replay.HERE / "attempts.json").read_bytes())
        row = record["attempts"][0]
        row["events"] = row["events"][:2]
        with self.assertRaisesRegex(ValueError, "missing or wrong command"):
            replay.replay(record, replay.read_objects())
        row["error"] = "InterruptedError"
        result = replay.replay(record, replay.read_objects())[0]
        self.assertEqual(result["discovery_rank"], 1)
        self.assertEqual(result["covered"], [])
        self.assertEqual(result["workflow_error"], "InterruptedError")

    def test_missing_setup_retains_both_unknown_outcomes_and_cannot_overwrite(self):
        import json
        from pathlib import Path
        import tempfile
        from types import SimpleNamespace
        from benchmarks.predecessor.capture import capture
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            args = SimpleNamespace(node=root/"no-node", modules=root/"no-modules",
                                   tool_repo=root, corpus_repo=root, output=root/"record.json")
            self.assertEqual(capture(args), 1)
            captured = args.output.read_bytes()
            outcomes = replay.replay(json.loads(captured), replay.read_objects())
            self.assertEqual([r["setup_error"] for r in outcomes], ["FileNotFoundError"] * 2)
            self.assertTrue(all(r["elapsed_ns"] is None and r["covered"] is None for r in outcomes))
            with self.assertRaises(FileExistsError):
                capture(args)
            self.assertEqual(args.output.read_bytes(), captured)
