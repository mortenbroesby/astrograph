"""Append synthetic later events to disposable capture copies, never the originals."""
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile

import qualification_transport as transport
import score_qualification as scorer

HERE = Path(__file__).resolve().parent


def run(inputs):
    from replay_review import load_decoder
    decode = load_decoder(inputs['pinned_inputs']['decoder'])
    private = Path(inputs['private_stages'])
    rows = scorer.retained_rows(private)
    plan = next(row[0] for row in rows if row[0]['slot']==8)
    settings = scorer.trial.read(scorer.FREEZE)['runtime'] | {
        'full_offer_sha256':scorer.trial.read(HERE/'tool-offers.json')['full_offer_sha256']}
    baseline, shell = transport.verify(plan,settings,decode)
    assert baseline['protocol_verified'] and baseline['exact_spans'] and shell
    original_trace, requests, _ = transport.assess.first_request.guidance.requests(Path(plan['stage']))
    events = transport.assess.audit.rows(original_trace)
    payload = transport.assess.audit.event_payload
    last_completion = max(i for i, row in enumerate(events) if row['payload']['type']=='inference_completed')
    completed = events[last_completion]['payload']
    last_response = payload(original_trace, completed, 'response_payload', 'inference_response')
    preceding = last_response['response_id']
    results = []
    with tempfile.TemporaryDirectory(prefix='heldout-mixed-', dir='/private/tmp') as temporary:
        root = Path(temporary)
        stage = root/Path(plan['stage']).name
        shutil.copytree(Path(plan['stage']), stage)
        trace = stage/original_trace.relative_to(Path(plan['stage']))
        for state in ('failed','unobserved','invalid','undecodable','invalid-protocol','wrong-source'):
            cid = 'controlled-later-'+state
            arguments = json.dumps({'query': 'controlled-later-search'})
            invocation = dict(tool_namespace='mcp__astrograph', tool_name='search_code',
                              payload=dict(type='function', arguments=arguments))
            item = dict(type='function_call_output',call_id=cid,output='{invalid JSON')
            if state in ('invalid-protocol','wrong-source'):
                prior_cid = baseline['exact_spans'][0]['call_id']
                item['output'] = next(frame['output'] for req in requests for frame in req['input']
                                      if frame.get('type')=='function_call_output' and frame.get('call_id')==prior_cid)
                if state=='wrong-source':
                    item['output'] = json.dumps({'hits':[dict(path='absent.ts',start_byte=0,end_byte=1,
                        start_line=1,end_line=1,excerpt='x')]})
            terminal = copy.deepcopy(item)
            if state=='invalid':
                terminal['call_id']='wrong-identity'
            request = copy.deepcopy(requests[-1])
            request.update(previous_response_id='wrong-response' if state=='invalid-protocol' else preceding,
                           input=[item])
            serial = 1000
            def ref(value, kind):
                nonlocal serial
                serial += 1
                raw = json.dumps(value).encode()
                path = f'payloads/{serial}.json'
                (trace.parent/path).write_bytes(raw)
                return dict(path=path, raw_payload_id=f'raw_payload:{serial}', kind=dict(type=kind),
                            sha256=sha256(raw).hexdigest())
            extra = [dict(type='tool_call_started',tool_call_id=cid,model_visible_call_id=cid,
                          invocation_payload=ref(invocation,'tool_invocation'))]
            if state!='unobserved':
                extra.extend([
                    dict(type='tool_call_ended',tool_call_id=cid,
                         status='failed' if state=='failed' else 'completed',
                         result_payload=ref(dict(type='direct_response',response_item=terminal),'tool_result')),
                    dict(type='inference_started', inference_call_id=cid, request_payload=ref(request,'inference_request')),
                    dict(type='inference_completed', inference_call_id=cid, response_id=cid,
                         response_payload=ref(dict(response_id=cid, output_items=[]),'inference_response'))])
            # Add the synthetic call to its issuing response in the copied trace.
            # Keep turn/rollout termination after all synthetic activity.
            response = copy.deepcopy(last_response)
            response['output_items'].append(dict(type='function_call', call_id=cid, arguments=arguments,
                                                 name='search_code', namespace='mcp__astrograph'))
            copied = copy.deepcopy(events)
            copied[last_completion]['payload']['response_payload'] = ref(response, 'inference_response')
            extra_rows = [dict(copied[last_completion], payload=event) for event in extra]
            copied[last_completion+1:last_completion+1] = extra_rows
            for seq, row in enumerate(copied, 1):
                row['seq'] = seq
            trace.write_bytes(b'\n'.join(json.dumps(row).encode() for row in copied)+b'\n')
            observed, observed_shell = transport.verify(plan,settings,decode,capture_copy=root)
            assert observed['first_request'] and observed['provider_usage']==baseline['provider_usage']
            assert observed['exact_spans']==baseline['exact_spans'] and observed_shell==shell
            assert observed['calls'][-1]['state']==({'invalid-protocol':'unobserved','wrong-source':'undecodable'}.get(state,state))
            assert not observed['calls'][-1]['exact_spans']
            assert observed['selected_tools']==baseline['selected_tools']+[dict(namespace='mcp__astrograph',name='search_code')]
            assert observed['protocol_verified']==(state=='failed')
            results.append(dict(later_state=state,first_request=True,
                earlier_verified_spans=len(observed['exact_spans']),shell_lines=len(observed_shell),
                usage_preserved=True,selected_calls=len(observed['calls']),
                protocol_verified=observed['protocol_verified'],later_error=observed['calls'][-1]['error']))
    return dict(provider_dispatches=0,synthetic_later_events=True,recorded_slot=8,controls=results)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs',type=Path,default=HERE.parents[2]/'target/replay-review/inputs.json')
    args=parser.parse_args()
    print(json.dumps(run(json.loads(args.inputs.read_bytes())),indent=2))
