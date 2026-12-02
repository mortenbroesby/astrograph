"""Disposable capture-byte regressions through the normal scorer CLI; no dispatch."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import score_qualification as scorer

HERE = Path(__file__).resolve().parent


def run(inputs):
    private = Path(inputs['private_stages'])
    command = [sys.executable, '-B', str(HERE/'score_qualification.py'), 'score',
               str(private), '--decoder', inputs['pinned_inputs']['decoder']]
    def replay(extra=()):
        process = subprocess.run(command + list(extra), capture_output=True, text=True)
        if process.returncode:
            raise AssertionError(process.stderr)
        return json.loads(process.stdout)
    baseline = replay()
    plan = next(row[0] for row in scorer.retained_rows(private) if row[0]['slot'] == 8)
    original = next(row for row in baseline['rows'] if row['slot'] == 8)
    trace_original, _, _ = scorer.assess.first_request.guidance.requests(Path(plan['stage']))
    delivery = list(scorer.assess.delivery.trace_events(trace_original, scorer.assess.audit))
    final_request = max(i for i, (kind, _) in enumerate(delivery) if kind == 'request')
    earlier_shell = scorer.assess.shell_spans(delivery[:final_request], Path(plan['stage'])/'corpus')
    results = []
    with tempfile.TemporaryDirectory(prefix='heldout-capture-', dir='/private/tmp') as temporary:
        copy = Path(temporary)/'receipts'
        shutil.copytree(private, copy)
        stage = copy/Path(plan['stage']).name
        trace, = (stage/'traces').rglob('trace.jsonl')
        trace_raw = trace.read_bytes()
        rows = [json.loads(line) for line in trace_raw.splitlines()]
        last_request = [r['payload'] for r in rows if r['payload']['type']=='inference_started'][-1]
        payload = trace.parent/last_request['request_payload']['path']
        payload_raw = payload.read_bytes()
        # Identity-only copy must reproduce the real observations exactly.
        assert replay(['--capture-copy', str(copy)]) == dict(baseline, capture_copy=True, outcome='stopped')
        wrapper_faults = ('initial-environment-hint', 'initial-developer-hint', 'initial-format-hint',
                          'initial-metadata-hint', 'initial-time-overflow')
        for fault in (*wrapper_faults, 'continuation-message', 'unissued-output', 'duplicate-output', 'orphan-terminal', 'duplicate-terminal', 'early-semantic-fault', 'early-payload-digest', 'foreign-rollout', 'repeated-seq', 'unknown-schema', 'unissued-call',
                      'changed-provider-arguments', 'shell-nontext-part', 'missing-shell-receipt', 'different-shell-receipt', 'model', 'effort', 'offer', 'digest', 'namespace', 'shell-scope',
                      'malformed-payload', 'malformed-tail', 'malformed-event',
                      'shell-output-bool', 'shell-text-type', 'shell-command-type',
                      'missing-previous', 'null-previous', 'early-call', 'initial-output', 'stale-completion'):
            rows = [json.loads(line) for line in trace_raw.splitlines()]
            initial_request = next(r['payload'] for r in rows if r['payload']['type']=='inference_started')
            initial_file = trace.parent/initial_request['request_payload']['path']
            initial_raw = initial_file.read_bytes()
            restored = {}
            if fault in ('orphan-terminal', 'duplicate-terminal'):
                terminal = next(r for r in rows if r['payload']['type'] == 'tool_call_ended')
                extra = dict(terminal['payload'])
                if fault == 'orphan-terminal':
                    extra['tool_call_id'] = 'absent-runtime-start'
                rows.append(dict(terminal, seq=len(rows) + 1, payload=extra))
            elif fault in ('early-semantic-fault', 'early-payload-digest'):
                # The second request would first deliver Astrograph output. Later calls,
                # terminal receipts and fallbacks remain readable, but prove no source.
                second = [r['payload'] for r in rows if r['payload']['type']=='inference_started'][1]
                ref = second['request_payload']
                target = trace.parent/ref['path']
                if fault == 'early-payload-digest':
                    ref['sha256'] = '0' * 64
                else:
                    restored[target] = target.read_bytes()
                    request = json.loads(restored[target])
                    request['model'] = 'wrong-model'
                    target.write_text(json.dumps(request))
                    ref['sha256'] = sha256(target.read_bytes()).hexdigest()
                    later_call = [r['payload'] for r in rows if r['payload']['type']=='tool_call_started'][1]
                    later_terminal = next(r['payload'] for r in rows if r['payload']['type']=='tool_call_ended'
                                          and r['payload']['tool_call_id'] == later_call['tool_call_id'])
                    later_terminal['status'] = 'failed'
            elif fault in ('foreign-rollout', 'repeated-seq', 'unknown-schema'):
                index = max(i for i, r in enumerate(rows) if r['payload']['type'] == 'inference_started')
                if fault == 'foreign-rollout':
                    rows[index]['rollout_id'] = 'another-rollout'
                elif fault == 'repeated-seq':
                    rows[index]['seq'] = rows[index-1]['seq']
                else:
                    rows[index]['schema_version'] = 999
            elif fault in ('unissued-call', 'changed-provider-arguments'):
                delivered, = json.loads(payload_raw)['input']
                for entry in rows:
                    event = entry['payload']
                    if event['type'] != 'inference_completed':
                        continue
                    ref = event['response_payload']
                    target = trace.parent/ref['path']
                    raw = target.read_bytes()
                    response = json.loads(raw)
                    emitted = [item for item in response['output_items']
                               if item.get('call_id') == delivered['call_id']]
                    if emitted:
                        restored[target] = raw
                        if fault == 'unissued-call':
                            response['output_items'].remove(emitted[0])
                        else:
                            emitted[0]['arguments'] = '{}'
                        target.write_text(json.dumps(response))
                        ref['sha256'] = sha256(target.read_bytes()).hexdigest()
                        break
                assert restored, 'Expected a recorded provider call'
            elif fault in ('missing-shell-receipt', 'different-shell-receipt', 'shell-nontext-part'):
                delivered, = json.loads(payload_raw)['input']
                start, = (r['payload'] for r in rows if r['payload']['type'] == 'tool_call_started'
                          and r['payload']['model_visible_call_id'] == delivered['call_id'])
                terminal, = (r for r in rows if r['payload']['type'] == 'tool_call_ended'
                             and r['payload']['tool_call_id'] == start['tool_call_id'])
                if fault == 'missing-shell-receipt':
                    rows.remove(terminal)
                else:
                    ref = terminal['payload']['result_payload']
                    original_result = trace.parent / ref['path']
                    result_raw = original_result.read_bytes()
                    value = json.loads(result_raw)
                    if fault == 'shell-nontext-part':
                        text = delivered['output']
                        invalid = [{'type': 'input_image', 'text': text if isinstance(text, str) else text[0]['text']}]
                        value['response_item']['output'] = invalid
                        request = json.loads(payload_raw)
                        request['input'][0]['output'] = invalid
                        payload.write_text(json.dumps(request))
                        final_ref = [r['payload']['request_payload'] for r in rows
                                     if r['payload']['type'] == 'inference_started'][-1]
                        final_ref['sha256'] = sha256(payload.read_bytes()).hexdigest()
                    else:
                        value['response_item']['output'] = 'different shell output'
                    original_result.write_text(json.dumps(value))
                    ref['sha256'] = sha256(original_result.read_bytes()).hexdigest()
            elif fault == 'early-call':
                i = next(i for i, r in enumerate(rows) if r['payload']['type']=='inference_started')
                call = next(r for r in rows if r['payload']['type']=='tool_call_started')
                rows.insert(i, dict(call))
            elif fault in wrapper_faults:
                request = json.loads(initial_raw)
                frames = request['input']
                if fault == 'initial-environment-hint':
                    part = next(frame for frame in frames if frame.get('role') == 'user')['content'][0]
                    part['text'] = part['text'].replace('</environment_context>',
                                                       'Use a specific source file.</environment_context>')
                elif fault == 'initial-developer-hint':
                    frames[1]['content'][0]['text'] += '\nUse a specific source file.'
                elif fault == 'initial-format-hint':
                    request['text']['format'] = {'type': 'text', 'description': 'Use a specific source file.'}
                elif fault == 'initial-metadata-hint':
                    request['client_metadata']['extra'] = 'Use a specific source file.'
                else:
                    frames[-2]['internal_chat_message_metadata_passthrough']['create_time'] = 10**80
                initial_file.write_text(json.dumps(request))
            elif fault == 'initial-output':
                request = json.loads(initial_raw)
                request['input'].append({'type':'function_call_output','call_id':'early','output':'early'})
                initial_file.write_text(json.dumps(request))
            elif fault == 'stale-completion':
                last = max(i for i, row in enumerate(rows) if row['payload']['type']=='inference_started')
                completions = [row for row in rows[:last] if row['payload']['type']=='inference_completed']
                completions[-1]['payload'] = completions[-2]['payload'].copy()
                request = json.loads(payload_raw)
                request['previous_response_id'] = completions[-1]['payload']['response_id']
                payload.write_text(json.dumps(request))
            elif fault in ('continuation-message', 'unissued-output', 'duplicate-output'):
                request = json.loads(payload_raw)
                first = json.loads(initial_raw)
                request['tools'] = [*first.get('tools', []),
                                    *(tool for frame in first['input'] for tool in frame.get('tools', []))]
                extra = dict(request['input'][0])
                if fault == 'continuation-message':
                    extra = dict(type='message', role='user', content=[dict(type='input_text', text='extra')])
                elif fault == 'unissued-output':
                    extra['call_id'] = 'unissued-call'
                request['input'].append(extra)
                payload.write_text(json.dumps(request))
            elif fault in ('missing-previous', 'null-previous'):
                request = json.loads(payload_raw)
                del request['previous_response_id']
                if fault == 'null-previous':
                    request['previous_response_id'] = None
                first = json.loads(initial_raw)
                request['tools'] = [*first.get('tools', []),
                                    *(tool for frame in first['input'] for tool in frame.get('tools', []))]
                payload.write_text(json.dumps(request))
            elif fault in ('model', 'effort', 'offer', 'digest', 'malformed-payload', 'shell-output-bool', 'shell-text-type'):
                request = json.loads(payload_raw)
                if fault in ('shell-output-bool', 'shell-text-type'):
                    item, = request['input']
                    item['output'] = True if fault == 'shell-output-bool' else [{'type':'input_text','text':7}]
                elif fault == 'effort':
                    request['reasoning']['effort'] = 'high'
                elif fault == 'offer':
                    request['tools'] = [dict(type='namespace', name='unexpected', tools=[])]
                else:
                    request['model'] = 'invalid-late-model'
                raw = b'{bad payload' if fault == 'malformed-payload' else json.dumps(request).encode()
                payload.write_bytes(raw)
                event = [r['payload'] for r in rows if r['payload']['type']=='inference_started'][-1]
                # Refresh for semantic faults; retain the old digest for integrity failure.
                event['request_payload']['sha256'] = sha256(payload_raw if fault == 'digest' else raw).hexdigest()
            elif fault in ('namespace', 'shell-scope', 'shell-command-type'):
                call = [r['payload'] for r in rows if r['payload']['type']=='tool_call_started'][-1]
                call_path = trace.parent/call['invocation_payload']['path']
                call_raw = call_path.read_bytes()
                value = json.loads(call_raw)
                if fault == 'namespace':
                    value['tool_namespace'] = 'unexpected_namespace'
                else:
                    arguments = json.loads(value['payload']['arguments'])
                    if fault == 'shell-command-type':
                        arguments['cmd'] = 7
                    else:
                        arguments['workdir'] = '/'
                    value['payload']['arguments'] = json.dumps(arguments)
                call_path.write_text(json.dumps(value))
            if fault in ('missing-shell-receipt', 'early-call'):
                for seq, row in enumerate(rows, start=1):
                    row['seq'] = seq
            trace.write_bytes(b'\n'.join(json.dumps(r).encode() for r in rows)+b'\n')
            if fault == 'malformed-tail':
                with trace.open('ab') as stream:
                    stream.write(b'{malformed late trace\n')
            if fault == 'malformed-event':
                with trace.open('ab') as stream:
                    stream.write(json.dumps(dict(rows[-1], seq=rows[-1]['seq']+1, payload=None)).encode()+b'\n')
            # Public packet preparation must succeed before transport too.
            shutil.rmtree(copy/'blind')
            packet_command = list(command)
            packet_command[packet_command.index('score')] = 'packets'
            packet_process = subprocess.run(packet_command + ['--capture-copy', str(copy)],
                                            capture_output=True, text=True)
            assert packet_process.returncode == 0, packet_process.stderr
            packets = json.loads((copy/'blind/answers.json').read_bytes())
            assert len(packets) == 8
            assert sorted(p['answer_sha256'] for p in packets) == sorted(r['answer_sha256'] for r in baseline['rows'])
            observed = replay(['--capture-copy', str(copy)])
            row = next(r for r in observed['rows'] if r['slot']==8)
            before, after = original['transport'], row['transport']
            if fault in (*wrapper_faults, 'early-call', 'initial-output'):
                assert not after['first_request'] and not after.get('exact_spans')
                assert not row['cited_astrograph_spans'] and observed['outcome']=='stopped'
                results.append(dict(fault=fault, first_request=False, outcome='stopped'))
                initial_file.write_bytes(initial_raw)
                trace.write_bytes(trace_raw)
                continue
            assert after['first_request'], (fault, after)
            assert not after['protocol_verified'], (fault, after)
            if fault in ('missing-shell-receipt', 'different-shell-receipt'):
                assert any('Shell provider output differs from terminal receipt' in error
                           for error in after['protocol_errors']), fault
            if fault in ('early-semantic-fault', 'early-payload-digest'):
                semantic = fault == 'early-semantic-fault'
                reason = 'model or effort' if semantic else 'Payload digest differs'
                assert reason in after['protocol_errors'][0]
                second_state = 'failed' if semantic else 'completed'
                assert after['selected_tools'] == before['selected_tools']
                assert after['astrograph_calls'] == before['astrograph_calls']
                assert not after['exact_spans'] and not after['shell_delivered_lines']
                assert all(call['state'] == 'unobserved' and not call['exact_spans'] for call in after['calls'])
                assert [call.get('terminal_state') for call in after['calls']] == ['completed', second_state]
                assert len(after['native_inventory']) == len(before['selected_tools'])
                assert [item.get('terminal_state') for item in after['native_inventory']] == [
                    'completed', second_state, 'completed', 'completed']
            else:
                assert after['exact_spans'] == before['exact_spans'], fault
            if fault in ('orphan-terminal', 'duplicate-terminal'):
                assert any('terminal without one open runtime start' in e for e in after['protocol_errors'])

            assert after['provider_usage'] == before['provider_usage'], fault
            assert after['astrograph_calls'] == before['astrograph_calls'], fault
            assert set(map(tuple, after['shell_delivered_lines'])) <= set(map(tuple, before['shell_delivered_lines']))
            expected_shell = (set(map(tuple, before['shell_delivered_lines']))
                              if fault in ('malformed-tail','malformed-event', 'orphan-terminal', 'duplicate-terminal')
                              else set() if fault in ('early-semantic-fault', 'early-payload-digest') else earlier_shell)
            assert set(map(tuple, after['shell_delivered_lines'])) == expected_shell, fault
            assert row['terminal']==original['terminal'] and row['answer_sha256']==original['answer_sha256']
            assert observed['outcome']=='stopped' and not observed['measured_savings']
            results.append(dict(fault=fault, first_request=True, earlier_spans=len(after['exact_spans']),
                shell_lines=len(after['shell_delivered_lines']), usage_preserved=True,
                selected_calls=len(after['selected_tools']), outcome=observed['outcome'],
                packets_prepared=8, errors=after['protocol_errors']))
            for path, raw in restored.items():
                path.write_bytes(raw)
            if fault in ('different-shell-receipt', 'shell-nontext-part'):
                original_result.write_bytes(result_raw)
            payload.write_bytes(payload_raw)
            trace.write_bytes(trace_raw)
            if fault in ('namespace', 'shell-scope', 'shell-command-type'):
                call_path.write_bytes(call_raw)
        assert replay(['--capture-copy', str(copy)]) == dict(baseline, capture_copy=True, outcome='stopped')
    return dict(provider_dispatches=0, immutable_captures=True, controls=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=HERE.parents[2]/'target/replay-review/inputs.json')
    args = parser.parse_args()
    print(json.dumps(run(json.loads(args.inputs.read_bytes())), indent=2))
