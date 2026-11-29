import unittest
import copy
import json
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

from benchmarks import measurement_replay as measurement
from benchmarks import replay


class MeasurementReplayTests(unittest.TestCase):
    def test_copied_root_also_checks_loaded_scorers(self):
        read_bytes = Path.read_bytes
        copied_root = measurement.ROOT / '..' / 'benchmarks'
        for scorer in ('replay.py', 'report.py'):
            with self.subTest(scorer=scorer):
                def altered(path):
                    if path == measurement.ROOT / scorer:
                        return b'altered loaded scorer'
                    return read_bytes(path)
                with patch.object(Path, 'read_bytes', altered):
                    with self.assertRaisesRegex(ValueError, scorer):
                        measurement.replay_all(copied_root)

    def test_read_only_negative_inputs(self):
        read_bytes = Path.read_bytes
        for relative, message in (('runs/native-pilot.json', 'native-pilot.json'),
                                  ('corpora/tiny/price.ts', 'fingerprint')):
            with self.subTest(relative=relative):
                def altered(path):
                    if path == measurement.ROOT / relative:
                        return b'{bad input'
                    return read_bytes(path)
                with patch.object(Path, 'read_bytes', altered):
                    with self.assertRaisesRegex(ValueError, message):
                        measurement.replay_all()

    def test_historical_cost_includes_failures(self):
        result = measurement.replay_all()
        group = next(g for g in result['groups'] if g['client'] == 'copilot'
                     and g['question'] == 'original-integrity-digest')
        self.assertEqual((group['attempts'], group['grounded_successes']), (3, 1))
        self.assertEqual(group['seconds_per_grounded_success'], 73.3)

    def test_pinned_codex_provider_usage_counts_subsets_once(self):
        result = measurement.replay_all()
        records = [r for r in result['attempts'] if r['client'] == 'codex'
                   and r['question'] == 'original-integrity-digest']
        usage = records[0]['normalized_tokens']
        self.assertEqual(usage['total'], 68488 + 137)
        self.assertEqual(usage['uncached_input'], 68488 - 57472)
        self.assertEqual(usage['cache_read_input'], 57472)
        group = next(g for g in result['groups'] if g['client'] == 'codex'
                     and g['question'] == 'original-integrity-digest')
        self.assertAlmostEqual(group['tokens_per_grounded_success'],
                               (68488 + 137 + 68494 + 137 + 68536 + 139) / 3)
        self.assertIsNone(records[0]['portable_transcript_tokens'])

    def test_incomplete_and_zero_numerators(self):
        self.assertIsNone(measurement.rate([1, None], 1))
        self.assertIsNone(measurement.rate([1, 2], 0))

    def test_original_scorer_runs_with_missing_timing(self):
        rows = json.loads((measurement.ROOT / 'runs/native-pilot.json').read_text())
        rows[0]['elapsed_seconds'] = None
        with patch.object(measurement.report, 'summarize', wraps=measurement.report.summarize) as scorer:
            result = measurement.build_report(measurement.ROOT, rows, measurement.PINS)
        scorer.assert_called_once()
        attempt = next(r for r in result['attempts'] if r['suite'] == 'native-pilot')
        self.assertIsNone(attempt['elapsed_seconds'])

    def test_reproducible_and_matches_recorded_verdicts(self):
        first = measurement.replay_all()
        self.assertEqual(first, measurement.replay_all())
        native = [r for r in first['attempts'] if r['suite'] == 'native-pilot']
        historical = json.loads((measurement.ROOT / 'runs/native-pilot.json').read_text())
        self.assertEqual([r['verdict'] for r in native], [r['status'] for r in historical])
        self.assertEqual(sum(r['verdict'] == 'passed' for r in native), 10)

    def test_invalid_artifact_and_source_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'benchmarks'
            shutil.copytree(measurement.ROOT, root)
            artifact = root / 'runs/native-pilot.json'
            original = artifact.read_bytes()
            artifact.write_text('{bad json')
            with self.assertRaisesRegex(ValueError, 'native-pilot.json'):
                measurement.replay_all(root)
            artifact.write_bytes(original)
            (root / 'corpora/tiny/price.ts').write_text('wrong source')
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                measurement.replay_all(root)

    def test_original_rubric_rejects_plausible_wrong_citation(self):
        rows = json.loads((measurement.ROOT / 'runs/targeted-read.json').read_text())
        rows = copy.deepcopy(rows)
        rows[1].update(start=29, end=30)
        with self.assertRaisesRegex(ValueError, 'citation misses required evidence'):
            replay.score(rows)
