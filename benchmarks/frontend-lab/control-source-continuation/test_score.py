"""Offline use-line evidence controls. Run with --baseline CHECKOUT."""
import argparse
import json
from pathlib import Path
import tempfile
import unittest

import score


class SourceCredit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.stage = Path(self.temp.name)
        self.corpus = self.stage / 'corpus'
        self.corpus.mkdir()
        self.path = 'control.tsx'
        self.source = "import { flip } from './state';\nflip();\n"
        (self.corpus / self.path).write_text(self.source)
        declaration = 'export function flip() { return true; }'
        (self.corpus / 'state.ts').write_text(declaration)
        self.binding = dict(path=self.path, start_byte=0, end_byte=31, start_line=1, end_line=1,
                            excerpt=self.source.splitlines()[0])
        self.use = dict(path=self.path, start_byte=32, end_byte=36, start_line=2, end_line=2, excerpt='flip')
        self.destination = dict(path='state.ts', start_byte=0, end_byte=len(declaration),
                                start_line=1, end_line=1, excerpt=declaration)
        self.arguments = dict(path=self.path, name='flip', use_line=2)

    def evaluate(self, *, delivered=True, required='active-grid-rule', cited=True):
        ns = baseline.transport.assess.delivery.ASTROGRAPH_NAMESPACE
        invocation = dict(tool_name='follow_import', tool_namespace=ns,
                          payload=dict(type='function', arguments=json.dumps(self.arguments)))
        output = json.dumps(dict(status='resolved', kind='import', use_site=self.use,
                                 **{'import': self.binding}, destination=self.destination))
        item = dict(type='function_call_output', call_id='call-1', output=output)
        events = [dict(type='tool_call_started', model_visible_call_id='call-1',
                       tool_call_id='runtime-1', invocation_payload=invocation),
                  dict(type='tool_call_ended', tool_call_id='runtime-1', status='completed',
                       result_payload=dict(type='direct_response', response_item=item))]
        if delivered:
            events.append(dict(type='inference_started', request_payload=dict(input=[item])))
        rows = [dict(payload=e) for e in events]
        outcomes = baseline.transport.calls_for_attempt(self.stage, None, baseline.assess, events=rows)
        exact = score.symbol_spans(baseline, rows, outcomes, self.corpus)
        fact = dict(id='active-grid-rule', path=self.path, alternatives=[[[1, 1]]],
                    byte_alternatives=[[[0,31]]])
        answer = dict(claims=[dict(citations=[dict(path=self.path, start=1, end=1)])])
        audit = dict(supporting_claim_indices={fact['id']: [0] if cited else []})
        return score.missed_evidence(answer, audit, [fact], exact, set(), [required])

    def test_positive(self):
        self.assertEqual(self.evaluate()[0]['spans'][0]['call_id'], 'call-1')

    def test_no_use_line(self):
        del self.arguments['use_line']
        self.assertEqual(self.evaluate(), [])

    def test_bool_or_nonpositive_not_line(self):
        for invalid in [True, 0, '2']:
            self.arguments['use_line'] = invalid
            self.assertEqual(self.evaluate(), [])

    def test_wrong_fact(self):
        self.assertEqual(self.evaluate(required='other'), [])

    def test_undelivered(self):
        self.assertEqual(self.evaluate(delivered=False), [])

    def test_uncited(self):
        self.assertEqual(self.evaluate(cited=False), [])

    def test_split_fact_requires_both_anchors_from_one_call(self):
        fact = dict(id='active-flight-hook', path=self.path,
                    alternatives=[[[1, 1], [2, 2]]], byte_alternatives=[[[0,31], [32,39]]])
        answer = dict(claims=[dict(citations=[dict(path=self.path, start=1, end=2)])])
        audit = dict(supporting_claim_indices={fact['id']: [0]})
        use = dict(self.use, endpoint='use_site')
        for calls, expected in [({'a': [self.binding, use]}, True),
                                ({'a': [self.binding], 'b': [use]}, False),
                                ({'a': [self.binding]}, False)]:
            found = score.missed_evidence(answer, audit, [fact], calls, {(self.path, 1)}, [fact['id']])
            self.assertEqual(bool(found), expected)
            if expected:
                self.assertEqual(found[0]['shell_overlap_lines'], [1])
                self.assertTrue(found[0]['shell_overlap'])

    def test_mismatched_returned_use_is_rejected(self):
        self.use['start_line'] = 7
        with self.assertRaisesRegex(ValueError, 'Returned use site'):
            self.evaluate()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, type=Path)
    args = parser.parse_args()
    baseline = score.load_baseline(args.baseline)
    unittest.main(argv=[__file__])
