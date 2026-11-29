import json
import unittest

from tests import test_visible_tokens as fixtures
from benchmarks import visible_tokens as visible


class RuntimeAttribution(unittest.TestCase):
    setUp = fixtures.VisibleTokens.setUp
    write = fixtures.VisibleTokens.write
    event = fixtures.VisibleTokens.event
    inference = fixtures.VisibleTokens.inference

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
        baseline = visible.measure(self.root, len)
        report = visible.measure(self.root, len, runtime_attribution=True)
        attribution = report.pop('runtime_attribution')
        self.assertEqual(report, baseline)
        self.assertEqual(attribution['groups']['mixed']['delivered_tokens'], 6)
        self.assertEqual(attribution['groups']['mixed']['deliveries'], 2)
        self.assertEqual(attribution['operations']['search'], 1)
        self.assertEqual(attribution['operations']['shell'], 1)
        self.assertNotIn('late', json.dumps(attribution))

    def test_unsafe_unknown_and_missing_delivery(self):
        self.inference({'input': []}, {'output_items': [
            {'type': 'function_call', 'call_id': 'a', 'arguments': '{}'},
            {'type': 'function_call', 'call_id': 'b', 'arguments': '{}'}]})
        self.event('tool_call_started', tool_call_id='x', model_visible_call_id='a', requester={},
                   invocation_payload={'path': '../PRIVATE', 'raw_payload_id': 'raw_payload:1',
                                       'kind': {'type': 'tool_invocation'}})
        self.inference({'input': [{'type': 'function_call_output', 'call_id': 'a', 'output': None}]}, {'output_items': []})
        self.event('rollout_ended', status='completed')
        result = visible.measure(self.root, len, runtime_attribution=True)['runtime_attribution']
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
        result = visible.measure(self.root, len, runtime_attribution=True)['runtime_attribution']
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
        result=visible.measure(self.root,len,runtime_attribution=True)['runtime_attribution']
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
        result=visible.measure(self.root,len,runtime_attribution=True)['runtime_attribution']
        self.assertEqual(result['groups']['unknown']['delivered_tokens'],7)
        self.assertEqual(result['unresolved_operations'],1)
        self.assertEqual(result['outcomes']['unknown'],1)

    def test_unlinked_observed_delivery_counted_once_in_unknown_group(self):
        self.inference({'input':[{'type':'function_call_output','call_id':'unobserved','output':'1234567'}]},
                       {'output_items':[]})
        self.event('rollout_ended',status='completed')
        attr=visible.measure(self.root,len,runtime_attribution=True)['runtime_attribution']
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
        attr=visible.measure(self.root,len,runtime_attribution=True)['runtime_attribution']
        self.assertEqual(attr['delivery_coverage_omissions'],['request_input'])
        self.assertEqual(attr['groups']['unmatched']['known_delivered_tokens'],7)
        self.assertTrue(all(g['delivered_tokens'] is None and g['partial'] for g in attr['groups'].values()))
