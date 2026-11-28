import json
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import native_trial, replay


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

    def test_missing_answer_produces_failure(self):
        self.assertEqual(self.summarize()['status'], 'failed')

    def test_oversized_and_nested_response_is_not_retained(self):
        (self.run / 'answer').write_text(json.dumps({'answer': 'x' * 100000, 'path': {'secret': 'x'}}))
        result = self.summarize()
        self.assertEqual(result['status'], 'failed')
        self.assertNotIn('secret', json.dumps(result))
        self.assertLess(len(json.dumps(result)), 10000)
