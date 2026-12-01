"""Collect authenticated transport and source delivery; leave semantic review independent."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import trial as t
from proxy import GUIDANCE
def walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


sys.path.insert(0, str(t.HERE.parent / 'trace-qualification'))
delivery = t.load('handoff_delivery', t.HERE.parent / 'trace-qualification/collect.py')
audit = t.load('handoff_receipt_audit', t.ROOT / 'benchmarks/native-cli-trial/audit.py')


def transport(slot, plan, frozen):
    traces = list((slot / 'traces').rglob('trace.jsonl'))
    t.require(len(traces) == 1, 'missing or ambiguous trace')
    trace = traces[0]
    commands, received, calls, offers, guidance, namespaces = {}, [], Counter(), set(), [], {}
    for row in audit.rows(trace):
        event = row['payload']
        if event['type'] == 'tool_call_started':
            call = audit.event_payload(trace, event, 'invocation_payload', 'tool_invocation')
            args = call.get('payload', {}).get('arguments', {})
            if isinstance(args, str):
                args = json.loads(args)
            if call.get('tool_name') == 'exec_command':
                commands[event['model_visible_call_id']] = args.get('cmd', '')
            if call.get('tool_namespace') == 'mcp__astrograph':
                calls[call['tool_name']] += 1
            namespaces[event['model_visible_call_id']] = call.get('tool_namespace')
        if event['type'] != 'inference_started':
            continue
        request = audit.event_payload(trace, event, 'request_payload', 'inference_request')
        for obj in walk([request.get('input', []), request.get('tools', [])]):
            if obj.get('name') == 'mcp__astrograph' and obj.get('type') == 'namespace':
                offers.update(tool['name'] for tool in obj['tools'])
        guidance.append(any(item.get('role') == 'developer' and any(
            GUIDANCE in o.get('description', '') for o in walk(item)) for item in request['input']))
        for item in request['input']:
            if item.get('type') not in ('function_call_output', 'custom_tool_call_output'):
                continue
            output = item.get('output')
            parts = [output] if isinstance(output, str) else [
                p.get('text', '') for p in (output or []) if isinstance(p, dict)]
            received.extend((part, commands.get(item.get('call_id'), ''),
                             namespaces.get(item.get('call_id'))) for part in parts)
    root = slot / 'corpus'
    lines = set().union(*(delivery.delivered_lines(output, command, root) for output, command, _ in received))
    astrograph_lines = set().union(*(delivery.delivered_lines(output, '', root)
        for output, _, namespace in received if namespace == 'mcp__astrograph'))
    delivered = {fact['id']: any(all((fact['path'], n) in lines
        for a, b in alternative for n in range(a, b + 1)) for alternative in fact['alternatives'])
        for fact in frozen['tasks'][plan['variant']]}
    shell_lines = set().union(*(delivery.delivered_lines(output, command, root)
        for output, command, namespace in received if namespace != 'mcp__astrograph'))
    binding = next(f for f in frozen['tasks'][plan['variant']] if f['id'] == 'active-binding')
    binding_from_astrograph = any(all((binding['path'], n) in astrograph_lines
        for a, b in alternative for n in range(a, b + 1)) for alternative in binding['alternatives'])
    return dict(offered_mcp_tools=sorted(offers), mcp_calls_by_tool=dict(calls),
        guidance_visible=any(guidance), expected_guidance=(plan['frozen_arm'] == 'candidate'),
        delivery_indicators=delivered, active_binding_delivered_by_astrograph=binding_from_astrograph,
        active_binding_shell_overlap=any((binding['path'], n) in shell_lines
            for alt in binding['alternatives'] for a, b in alt for n in range(a, b + 1)),
        attribution='unknown; independent cited-span and response audit required',
        limits='Delivery supports availability only; independent reviewer must bind calls, evidence and final claims.')



def inspect_slot(private, slot, plan, frozen):
    row = dict(slot=plan['slot'], treatment=plan['frozen_arm'], variant=plan['variant'],
               independent_review=None, qualified=False)
    terminal = slot / 'terminal.json'
    if not terminal.exists():
        return row | dict(state='not-launched')
    receipt = t.read(terminal)
    answer = slot / 'answer'
    row.update(state=receipt['state'], returncode=receipt['exit_code'],
               seconds=receipt['seconds'], answer_sha256=t.sha(answer) if answer.is_file() else None)
    try:
        row.update(audit.inspect(private, plan, dict(model=frozen['settings']['model'],
                                                    reasoning=frozen['settings']['effort'])))
        if row.get('trace') == 'verified payload hashes':
            return row | transport(slot, plan, frozen)
    except (OSError, ValueError, KeyError, TypeError):
        return row | dict(transport_audit='invalid or incomplete')
    return row | dict(transport_audit='unavailable')


def collect(private):
    frozen = t.read(t.HERE / 'freeze.json')
    plans = t.read(private / 'preparation.json')['plans']
    t.require([(p['slot'], p['variant'], p['frozen_arm']) for p in plans] ==
        [(p['slot'], p['variant'], p['arm']) for p in frozen['roster']], 'roster differs')
    results = []
    for plan in plans:
        slot = private / f"slot-{plan['slot']}"
        t.require(plan['freeze_sha256'] == t.sha(t.HERE / 'freeze.json'), 'freeze changed')
        t.verify_source(slot / 'corpus', plan['variant'], frozen)
        results.append(inspect_slot(private, slot, plan, frozen))
    return dict(rows=results, outcome=t.outcome([]),
        limits='Automated audit never emits qualification; independent digest-bound factual/source/citation review required.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    print(json.dumps(collect(args.private.resolve()), indent=2))
