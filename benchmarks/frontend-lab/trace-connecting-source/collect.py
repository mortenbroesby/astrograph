"""Retain transport failures; expose evidence for independent semantic grading."""
import argparse
import json
from pathlib import Path

import trial as t
import guidance

audit = guidance.audit
delivery = t.load('connecting_delivery', t.HERE.parent / 'trace-qualification/collect.py')


def parts(output):
    if isinstance(output, str):
        return [output]
    return [p.get('text', '') for p in (output or []) if isinstance(p, dict)]


def source_rows(value):
    """Handle JSON and MCP text envelopes; do not infer source from prose."""
    if isinstance(value, str):
        try:
            yield from source_rows(json.loads(value))
        except (ValueError, TypeError):
            return
    elif isinstance(value, dict):
        if {'path', 'start_byte', 'end_byte', 'start_line', 'end_line', 'excerpt'} <= value.keys():
            yield value
        for item in value.values():
            yield from source_rows(item)
    elif isinstance(value, list):
        for item in value:
            yield from source_rows(item)


def completed_answer(slot):
    events = audit.rows(slot / 'events')
    t.require(events and events[-1]['type'] == 'turn.completed', 'final turn did not complete')
    message = next((e['item']['text'] for e in reversed(events)
        if e['type'] == 'item.completed' and e['item']['type'] == 'agent_message'), None)
    raw = (slot / 'answer').read_bytes()
    t.require(message is not None and message.encode() == raw, 'answer differs from final completed message')
    return raw


def transport(slot, plan, task):
    trace, requests, calls = guidance.requests(slot)
    first = guidance.first_request(requests[0], plan['frozen_arm'])
    # Require absence throughout shell sessions as well as their first request.
    if plan['frozen_arm'] == 'shell':
        for request in requests:
            guidance.first_request(request, 'shell')
    commands, namespaces, supplied, exact, seen = {}, {}, [], [], set()
    for row in audit.rows(trace):
        event = row['payload']
        if event['type'] == 'tool_call_started':
            call = audit.event_payload(trace, event, 'invocation_payload', 'tool_invocation')
            call_id = event['model_visible_call_id']
            args = call.get('payload', {}).get('arguments', {})
            if isinstance(args, str):
                args = json.loads(args)
            commands[call_id] = args.get('cmd', '') if call.get('tool_name') == 'exec_command' else ''
            namespaces[call_id] = call.get('tool_namespace')
        if event['type'] != 'inference_started':
            continue
        request = audit.event_payload(trace, event, 'request_payload', 'inference_request')
        for item in request['input']:
            if item.get('type') not in ('function_call_output', 'custom_tool_call_output'):
                continue
            call_id = item.get('call_id')
            for text in parts(item.get('output')):
                identity = (call_id, t.digest(text.encode()))
                if identity in seen:
                    continue
                seen.add(identity)
                namespace = namespaces.get(call_id)
                supplied.append((text, commands.get(call_id, ''), namespace))
                if namespace != 'mcp__astrograph':
                    continue
                for span in source_rows(text):
                    span_hash = t.authenticate(span, slot / 'corpus')
                    exact.append(dict(call_id=call_id, response_sha256=identity[1],
                        path=span['path'], start_byte=span['start_byte'], end_byte=span['end_byte'],
                        start_line=span['start_line'], end_line=span['end_line'], span_sha256=span_hash))
    root = slot / 'corpus'
    lines = set().union(*(delivery.delivered_lines(text, command, root)
                         for text, command, _ in supplied))
    shell_lines = set().union(*(delivery.delivered_lines(text, command, root)
                               for text, command, ns in supplied if ns != 'mcp__astrograph'))
    facts = task['tasks'][plan['variant']]
    delivered = {f['id']: any(all((f['path'], n) in lines for a, b in alt for n in range(a, b+1))
                            for alt in f['alternatives']) for f in facts}
    return dict(**first, exact_astrograph_spans=exact, delivery_indicators=delivered,
        # Full source delivery remains auditable; it is not answer correctness.
        supplied_outputs=len(supplied), shell_delivered_lines=sorted([list(x) for x in shell_lines]),
        trace_sha256=t.sha(trace), natural_connecting_evidence=None,
        limits='Exact delivery only. Join independently reviewed supporting claims with these call IDs.')


def natural(row, task, variant, answer, supporting_claims):
    """Match delivered anchors only against citations in independently supporting claims."""
    found = []
    shell = {tuple(x) for x in row['shell_delivered_lines']}
    for anchor in task['connecting_spans'][variant]:
        fact_id, path = anchor['fact_id'], anchor['path']
        indices = supporting_claims.get(fact_id, [])
        t.require(all(type(i) is int and 0 <= i < len(answer['claims']) for i in indices), 'invalid claim map')
        supporting = [i for i in indices if any(c['path'] == path and
                      c['start'] <= anchor['start_line'] <= anchor['end_line'] <= c['end']
                      for c in answer['claims'][i]['citations'])]
        calls = [span for span in row['exact_astrograph_spans'] if span['path'] == path and
                 span['start_byte'] <= anchor['start_byte'] < anchor['end_byte'] <= span['end_byte']]
        if supporting and calls:
            lines = [anchor['start_line'], anchor['end_line']]
            overlap = all((path, n) in shell for n in range(lines[0], lines[1]+1))
            found.append(dict(fact=fact_id, supporting_claim_indices=supporting, calls=calls,
                matched_spans=[dict(lines=lines, bytes=[anchor['start_byte'], anchor['end_byte']])],
                shell_overlap=overlap, unique_contribution='unknown',
                attribution='joint delivery' if overlap else 'no complete recognized shell overlap'))
    return found


def inspect_slot(private, plan, frozen):
    slot = private / f"slot-{plan['slot']}"
    task = frozen['interactions'][plan['interaction']]
    row = dict(slot=plan['slot'], interaction=plan['interaction'], variant=plan['variant'],
        treatment=plan['frozen_arm'], independent_review=None, qualified=False,
        answer_sha256=None, final_message_audit=False,
        event_sha256=t.sha(slot / 'events') if (slot / 'events').is_file() else None,
        source_manifest_sha256=task['source_pins'][plan['variant']]['manifest_sha256'],
        criteria_sha256=t.sha(t.HERE / 'freeze.json'))
    if not (slot / 'terminal.json').exists():
        return row | dict(state='not-launched')
    terminal = t.read(slot / 'terminal.json')
    row.update(state=terminal['state'], returncode=terminal['exit_code'], seconds=terminal['seconds'])
    try:
        observed = audit.inspect(private, plan,
            dict(model=frozen['settings']['model'], reasoning=frozen['settings']['effort']))
        row.update(observed)
        t.require(observed.get('trace') == 'verified payload hashes', 'payload audit incomplete')
        row.update(transport(slot, plan, task))
        raw = completed_answer(slot)
        row.update(answer_sha256=t.digest(raw), final_message_audit=True,
            source_manifest_sha256=task['source_pins'][plan['variant']]['manifest_sha256'],
            criteria_sha256=t.sha(t.HERE / 'freeze.json'))
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
        # Retain this slot; never replace it with a new session or positive default.
        row.update(transport_audit='invalid or incomplete', audit_error=type(error).__name__)
        if row.get('final_message_audit') is not True:
            row['partial_answer_sha256'] = row.get('answer_sha256')
            row['answer_sha256'] = None
    return row


def collect(private):
    launcher = t.load('connecting_collection_launcher', t.HERE / 'launch.py')
    prep = launcher.verify(private)
    t.require(prep['scored'], 'not a scored roster')
    frozen = t.read(t.HERE / 'freeze.json')
    return dict(rows=[inspect_slot(private, p, frozen) for p in prep['plans']], outcome=t.outcome([]),
        limits='Collection cannot qualify. Independent blind digest-bound semantics and provenance review required.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    print(json.dumps(collect(parser.parse_args().private.resolve()), indent=2))
