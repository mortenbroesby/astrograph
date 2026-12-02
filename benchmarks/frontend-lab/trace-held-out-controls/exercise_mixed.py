"""Append controlled later failures in memory to authenticated recorded delivery.

Historical captures are read only. The appended events are synthetic negative
controls, never represented as observations from the provider sessions.
"""
import argparse
import copy
import json
from pathlib import Path
from unittest.mock import patch

import qualification_transport as transport
import score_qualification as scorer

HERE = Path(__file__).resolve().parent


def run(inputs):
    pins = inputs['pinned_inputs']
    from replay_review import load_decoder
    decode = load_decoder(pins['decoder'])
    private = Path(inputs['private_stages'])
    # Validates original freeze, all dependency bytes, roster, answers and sources.
    rows = scorer.retained_rows(private)
    plan = next(row[0] for row in rows if row[0]['slot']==8)
    settings = scorer.trial.read(scorer.FREEZE)['runtime'] | {
        'full_offer_sha256':scorer.trial.read(HERE/'tool-offers.json')['full_offer_sha256']}
    baseline, shell = transport.verify(plan,settings,decode)
    assert baseline['protocol_verified'] and baseline['exact_spans'] and shell
    stage = Path(plan['stage'])
    trace, requests, calls = transport.assess.first_request.guidance.requests(stage)
    events = list(transport.assess.audit.rows(trace))
    payload = transport.assess.audit.event_payload
    preceding = [payload(trace,row['payload'],'response_payload','inference_response')['response_id']
                 for row in events if row['payload']['type']=='inference_completed'][-1]
    results = []
    for state in ('failed','unobserved','invalid','undecodable','invalid-protocol','wrong-source'):
        invocation = dict(tool_namespace='mcp__astrograph',tool_name='search_code')
        cid = 'controlled-later-'+state
        item = dict(type='function_call_output',call_id=cid,output='{invalid JSON')
        if state in ('invalid-protocol','wrong-source'):
            # Reuse actual delivered source, then challenge chain or source identity.
            prior_cid = baseline['exact_spans'][0]['call_id']
            item['output'] = next(frame['output'] for req in requests for frame in req['input']
                                  if frame.get('type')=='function_call_output' and frame.get('call_id')==prior_cid)
            if state=='wrong-source':
                item['output'] = json.dumps({'hits':[dict(path='absent.ts',start_byte=0,end_byte=1,
                    start_line=1,end_line=1,excerpt='x')]})
        terminal = copy.deepcopy(item)
        if state=='invalid':
            terminal['call_id']='wrong-identity'
        request = dict(previous_response_id='wrong-response' if state=='invalid-protocol' else preceding,input=[item])
        extra = [dict(payload=dict(type='tool_call_started',tool_call_id=cid,
                    model_visible_call_id=cid,invocation_payload=invocation))]
        if state!='unobserved':
            extra.extend([
                dict(payload=dict(type='tool_call_ended',tool_call_id=cid,
                    status='failed' if state=='failed' else 'completed',
                    result_payload=dict(type='direct_response',response_item=terminal))),
                dict(payload=dict(type='inference_started',request_payload=request))])
        def read_payload(t,e,k,n):
            if any(e is row['payload'] for row in extra):
                return e[k]
            return payload(t,e,k,n)
        with patch.object(transport.assess.audit,'inspect',return_value=transport.assess.audit.inspect(
                transport.ReceiptDirectory(stage,plan['slot']),plan,
                {'model':settings['model'],'reasoning':settings['effort']})), \
             patch.object(transport.assess.audit,'rows',return_value=events+extra), \
             patch.object(transport.assess.audit,'event_payload',side_effect=read_payload), \
             patch.object(transport.assess.first_request.guidance,'requests',return_value=(
                trace,requests+([request] if state!='unobserved' else []),calls+[invocation])):
            observed, observed_shell = transport.verify(plan,settings,decode)
        assert observed['first_request'] and observed['provider_usage']==baseline['provider_usage']
        assert observed['exact_spans']==baseline['exact_spans'] and observed_shell==shell
        assert observed['calls'][-1]['state']==({'invalid-protocol':'unobserved','wrong-source':'undecodable'}.get(state,state)) and not observed['calls'][-1]['exact_spans']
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
