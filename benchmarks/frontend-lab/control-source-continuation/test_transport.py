"""Small regressions for joining an authenticated suggestion to its later call."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import transport


def completion(*calls):
    return {'payload': {'type': 'inference_completed', 'response_payload': {'output_items': list(calls)}}}


def call(cid, action):
    return dict(type='function_call', namespace=transport.NAMESPACE, call_id=cid,
                name=action['name'], arguments=json.dumps(action['arguments']))


def delivery(cid, result):
    frame = dict(type='function_call_output', call_id=cid, output=json.dumps(result))
    return {'payload': dict(type='inference_started', inference_call_id='after-' + cid,
                            request_payload={'input': [frame]})}


class ContinuationEvidenceTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / 'view.tsx').write_bytes(b'flip\n')
        self.endpoint = dict(path='view.tsx', start_line=1, end_line=1, start_byte=0,
                             end_byte=4, excerpt='flip')
        self.action = dict(name='follow_import', arguments=dict(path='view.tsx', name='flip', use_line=1))
        self.search = call('first', dict(name='search_code', arguments={'query': 'view'}))
        self.follow = call('second', self.action)
        self.suggestion = delivery('first', {'continuations': [{'call': self.action}]})
        self.source = delivery('second', dict(status='resolved', use_site=self.endpoint))
        # The joined events and reports are the outputs of the preceding receipt
        # validator. The scorer must still check chronology and the new endpoint.
        self.reports = [dict(call_id=cid, tool=tool, state='completed', output_sha256=cid, exact_spans=[])
                        for cid, tool in [('first', 'search_code'), ('second', 'follow_import')]]

    def assess(self, *events):
        return transport.continuation_evidence(events, self.reports, self.root)

    def test_later_call_credits_bytes_from_its_delivered_source(self):
        links, spans, delivered = self.assess(completion(self.search), self.suggestion,
                                              completion(self.follow), self.source)
        self.assertEqual(delivered, {'first', 'second'})
        self.assertEqual(links, [dict(suggesting_call_id='first', suggesting_output_sha256='first',
                                     suggestion_request='after-first', call_id='second',
                                     delivered_inference='after-second')])
        self.assertEqual(len(spans), 1)
        self.assertEqual(spans[0]['call_id'], 'second')
        self.assertEqual(spans[0]['span_sha256'], sha256(b'flip').hexdigest())

    def test_same_inference_call_cannot_use_its_siblings_suggestion(self):
        links, spans, _ = self.assess(completion(self.search, self.follow), self.suggestion, self.source)
        self.assertEqual((links, spans), ([], []))

    def test_changed_argument_cannot_select_the_suggestion(self):
        other = dict(self.action, arguments=dict(self.action['arguments'], use_line=2))
        links, spans, _ = self.assess(completion(self.search), self.suggestion,
                                      completion(call('second', other)), self.source)
        self.assertEqual((links, spans), ([], []))

    def test_missing_later_delivery_cannot_get_credit(self):
        links, spans, delivered = self.assess(completion(self.search), self.suggestion, completion(self.follow))
        self.assertEqual((links, spans, delivered), ([], [], {'first'}))

    def test_false_source_bytes_are_rejected(self):
        false_source = delivery('second', dict(status='resolved', use_site=dict(self.endpoint, excerpt='flop')))
        with self.assertRaisesRegex(ValueError, 'excerpt differs'):
            self.assess(completion(self.search), self.suggestion, completion(self.follow), false_source)


if __name__ == '__main__':
    unittest.main()
