import json
import hashlib
from pathlib import Path
import unittest

from benchmarks import visible_tokens as visible, runtime_delivery_attribution as attribution


class RuntimeAttribution(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1] / 'benchmarks/runs/runtime-delivery-attribution/fixtures' / self._testMethodName
        self.bundle = self.root / 'trace-test'
        self.files = {}
        self.events = []
        self.write('manifest.json', dict(schema_version=1, rollout_id='r', root_thread_id='t'))

    def write(self, path, value):
        self.files[path] = json.dumps(value).encode()

    def event(self, kind, **fields):
        seq = len(self.events) + 1
        self.events.append(dict(schema_version=1, seq=seq, thread_id='t', rollout_id='r',
                                payload=dict(type=kind, **fields)))
        self.files['trace.jsonl'] = ''.join(json.dumps(e) + '\n' for e in self.events).encode()

    def inference(self, request, response):
        n = len(self.events) + 1
        for offset, (body, kind, phase) in enumerate(((request, 'request', 'started'),
                                                       (response, 'response', 'completed'))):
            path = f'payloads/{n+offset}.json'
            self.write(path, body)
            ref = dict(path=path, kind=dict(type='inference_' + kind), raw_payload_id=f'raw_payload:{n+offset}')
            self.event('inference_' + phase, inference_call_id=str(n), **{kind + '_payload': ref})

    def measure(self, module):
        # Compare the on-disk bytes to the trace constructed by this test before
        # letting the real replay open and decode those same fixture files.
        paths = {str(p.relative_to(self.bundle)) for p in self.bundle.rglob('*') if p.is_file()}
        self.assertEqual(paths, set(self.files))
        for path, expected in self.files.items():
            self.assertEqual(hashlib.sha256((self.bundle / path).read_bytes()).digest(),
                             hashlib.sha256(expected).digest(), path)
        return module.measure(self.root, len)

    def test_late_cell_shared_delivery_and_repetition(self):
        self.inference({'input': []}, {'output_items': [{'type': 'function_call', 'call_id': 'a', 'arguments': '{}'}]})
        for n, namespace, name in [(1, 'mcp__astrograph', 'search_code'), (2, None, 'exec_command')]:
            path = f'payloads/{100+n}.json'
            self.write(path, {'tool_namespace': namespace, 'tool_name': name})
            ref = {'path': path, 'raw_payload_id': f'raw_payload:{100+n}', 'kind': {'type': 'tool_invocation'}}
            self.event('tool_call_started', tool_call_id=str(n), requester={'runtime_cell_id': 'late'}, invocation_payload=ref)
            self.event('tool_call_runtime_ended', tool_call_id=str(n), status='completed')
        self.event('code_cell_started', runtime_cell_id='late', model_visible_call_id='a')
        for _ in range(2):
            self.inference({'input': [{'type': 'function_call_output', 'call_id': 'a', 'output': 'abc'}]}, {'output_items': []})
        self.event('rollout_ended', status='completed')
        baseline = self.measure(visible)
        report = self.measure(attribution)
        result = report.pop('runtime_attribution')
        self.assertEqual(report, baseline)
        self.assertEqual(result['groups']['mixed']['delivered_tokens'], 6)
        self.assertEqual(result['groups']['mixed']['deliveries'], 2)
        self.assertEqual(result['operations']['search'], 1)
        self.assertEqual(result['operations']['shell'], 1)
        self.assertNotIn('late', json.dumps(result))

    def test_unsafe_unknown_and_missing_delivery(self):
        self.inference({'input': []}, {'output_items': [
            {'type': 'function_call', 'call_id': 'a', 'arguments': '{}'},
            {'type': 'function_call', 'call_id': 'b', 'arguments': '{}'}]})
        self.event('tool_call_started', tool_call_id='x', model_visible_call_id='a', requester={},
                   invocation_payload={'path': '../PRIVATE', 'raw_payload_id': 'raw_payload:1',
                                       'kind': {'type': 'tool_invocation'}})
        self.inference({'input': [{'type': 'function_call_output', 'call_id': 'a', 'output': None}]}, {'output_items': []})
        self.event('rollout_ended', status='completed')
        result = self.measure(attribution)['runtime_attribution']
        self.assertEqual([p['group'] for p in result['parents']], ['unknown', 'unmatched'])
        self.assertEqual(result['groups']['unknown']['unknown_deliveries'], 1)
        self.assertTrue(result['groups']['unknown']['partial'])
        self.assertIsNone(result['groups']['unknown']['delivered_tokens'])
        self.assertIsNone(result['groups']['unmatched']['delivered_tokens'])
        self.assertEqual(result['groups']['unmatched']['known_delivered_tokens'],0)
        self.assertTrue(result['parents'][1]['missing_delivery'])
        self.assertEqual(result['outcomes']['unknown'], 1)
        self.assertNotIn('PRIVATE', json.dumps(result))

    def test_conflicting_links_do_not_claim_a_parent(self):
        self.inference({'input': []}, {'output_items': [
            {'type': 'function_call', 'call_id': 'a', 'arguments': '{}'},
            {'type': 'function_call', 'call_id': 'b', 'arguments': '{}'}]})
        self.write('payloads/90.json', {'tool_namespace': 'mcp__astrograph', 'tool_name': 'read_selected'})
        self.event('tool_call_started', tool_call_id='x', model_visible_call_id='a', requester={'runtime_cell_id': 'c'},
                   invocation_payload={'path': 'payloads/90.json', 'raw_payload_id': 'raw_payload:90',
                                       'kind': {'type': 'tool_invocation'}})
        self.event('code_cell_started', runtime_cell_id='c', model_visible_call_id='b')
        self.event('rollout_ended', status='completed')
        result = self.measure(attribution)['runtime_attribution']
        self.assertEqual(result['unresolved_operations'], 1)
        self.assertEqual([p['group'] for p in result['parents']], ['unknown', 'unknown'])
        self.assertEqual(result['operations']['read'], 1)

    def test_direct_operation_before_visible_parent_and_empty_delivery(self):
        self.write('payloads/90.json', {'tool_namespace':'mcp__astrograph','tool_name':'read_selected'})
        ref = {'path':'payloads/90.json','raw_payload_id':'raw_payload:90','kind':{'type':'tool_invocation'}}
        self.event('tool_call_started',tool_call_id='private-op',model_visible_call_id='private-parent',
                   requester={},invocation_payload=ref)
        self.event('tool_call_runtime_ended',tool_call_id='private-op',status='failed')
        self.inference({'input':[]},{'output_items':[{'type':'function_call','arguments':'{}','call_id':'private-parent'}]})
        self.inference({'input':[{'type':'function_call_output','output':'','call_id':'private-parent'}]},{'output_items':[]})
        self.event('rollout_ended',status='completed')
        result=self.measure(attribution)['runtime_attribution']
        parent,=result['parents']
        self.assertEqual((result['starts_before_parent'],parent['event'],parent['deliveries'][0]['event']),(1,4,5))
        self.assertEqual((parent['group'], parent['operations'][0]['status']),('astrograph_only','failed'))
        self.assertEqual(result['groups']['astrograph_only']['delivered_tokens'],0)
        self.assertNotIn('private-',json.dumps(result))

    def test_duplicate_runtime_id_does_not_silently_authorize_astrograph_only(self):
        self.write('payloads/90.json',{'tool_namespace':'mcp__astrograph','tool_name':'search_code'})
        ref={'path':'payloads/90.json','raw_payload_id':'raw_payload:90','kind':{'type':'tool_invocation'}}
        self.inference({'input':[]},{'output_items':[{'type':'function_call','arguments':'{}','call_id':'a'}]})
        for _ in range(2):
            self.event('tool_call_started',tool_call_id='dup',model_visible_call_id='a',requester={},invocation_payload=ref)
        self.inference({'input':[{'type':'function_call_output','output':'content','call_id':'a'}]},{'output_items':[]})
        self.event('rollout_ended',status='completed')
        result=self.measure(attribution)['runtime_attribution']
        self.assertEqual(result['groups']['unknown']['delivered_tokens'],7)
        self.assertEqual(result['unresolved_operations'],1)
        self.assertEqual(result['outcomes']['unknown'],1)

    def test_unlinked_observed_delivery_counted_once_in_unknown_group(self):
        self.inference({'input':[{'type':'function_call_output','call_id':'unobserved','output':'1234567'}]},
                       {'output_items':[]})
        self.event('rollout_ended',status='completed')
        attr=self.measure(attribution)['runtime_attribution']
        bucket=attr['groups']['unknown']
        self.assertEqual((bucket['parents'],bucket['deliveries'],bucket['delivered_tokens']),(0,1,7))
        self.assertEqual(sum(g['deliveries'] for g in attr['groups'].values()),1)
        self.assertEqual(attr['unlinked_deliveries'],[{'request':1,'event':1,'part_tokens':[7]}])

    def test_missing_request_input_withholds_complete_cohort_cost(self):
        self.inference({'input':[]},{'output_items':[{'type':'function_call','call_id':'a','arguments':'{}'}]})
        self.inference({'input':[{'type':'function_call_output','call_id':'a','output':'1234567'}]},
                       {'output_items':[]})
        self.inference({}, {'output_items':[]})
        self.event('rollout_ended',status='completed')
        attr=self.measure(attribution)['runtime_attribution']
        self.assertEqual(attr['delivery_coverage_omissions'],['request_input'])
        self.assertEqual(attr['groups']['unmatched']['known_delivered_tokens'],7)
        self.assertTrue(all(g['delivered_tokens'] is None and g['partial'] for g in attr['groups'].values()))
