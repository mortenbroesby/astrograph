"""Verify exact guidance in authenticated FIRST provider requests, in both arms."""
import argparse
import json
from pathlib import Path

import trial as t
from proxy import GUIDANCE

audit = t.load('connecting_provider_audit', t.ROOT / 'benchmarks/native-cli-trial/audit.py')
PROBE_QUESTION = 'Reply OK without calling any tools.'


def walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def first_request(request, arm):
    t.require(arm in ('shell', 'candidate'), 'unknown arm')
    exact = any(obj.get('type') == 'tool_search' and GUIDANCE in obj.get('description', '')
        for item in request['input'] if item.get('role') == 'developer' for obj in walk(item))
    if arm == 'candidate':
        t.require(exact, 'exact connecting-source guidance absent from first developer discovery request')
    else:
        t.require(GUIDANCE not in json.dumps(request, ensure_ascii=False),
                  'connecting-source guidance present in shell first request')
    return dict(first_request_guidance_audit=True, exact_guidance_visible=exact,
                guidance_sha256=t.digest(GUIDANCE.encode()))


def requests(slot):
    traces = list((slot / 'traces').rglob('trace.jsonl'))
    t.require(len(traces) == 1, 'missing or ambiguous trace')
    trace = traces[0]
    events = audit.rows(trace)
    threads = {r['thread_id'] for r in events if r.get('thread_id')}
    t.require(len(threads) == 1, 'expected exactly one fresh thread')
    result = []
    calls = []
    for row in events:
        event = row['payload']
        if event['type'] == 'inference_started':
            result.append(audit.event_payload(trace, event, 'request_payload', 'inference_request'))
        if event['type'] == 'tool_call_started':
            calls.append(audit.event_payload(trace, event, 'invocation_payload', 'tool_invocation'))
    t.require(result, 'no provider request')
    return trace, result, calls


def inspect_pair(private):
    launcher = t.load('connecting_preflight_launcher', t.HERE / 'launch.py')
    preparation = launcher.verify(private)
    t.require(preparation['scored'] is False, 'preflight must be unscored')
    plans = preparation['plans']
    t.require(len(plans) == 2 and [(p['slot'], p['frozen_arm']) for p in plans] ==
              [(1, 'shell'), (2, 'candidate')], 'need two unscored preflight arms')
    settings = preparation['settings']
    receipts = []
    for plan in plans:
        slot = private / f"slot-{plan['slot']}"
        # Also authenticate source, launch, prompt, isolation and final client events.
        observed = audit.inspect(private, plan, dict(model=settings['model'], reasoning=settings['effort']))
        for key in ('completed_turn', 'source_export_verified', 'launch_matches',
                    'shell_scope_verified', 'wrapper_scope_verified', 'tool_inventory_verified'):
            t.require(observed.get(key) is True, 'invalid preflight: ' + key)
        t.require(observed.get('trace') == 'verified payload hashes', 'unauthenticated preflight payload')
        trace, seen, calls = requests(slot)
        t.require(len(seen) == 1 and not calls and plan['argv'][-1] == PROBE_QUESTION,
                  'preflight needs one request without tool calls, study question or supplied source')
        receipt = first_request(seen[0], plan['frozen_arm'])
        t.require(seen[0]['model'] == settings['model'] and
                  seen[0].get('reasoning', {}).get('effort') == settings['effort'], 'preflight settings differ')
        receipts.append(dict(arm=plan['frozen_arm'], trace_sha256=t.sha(trace), **receipt))
    return dict(scored=False, pins=preparation['pins'], rows=receipts,
                preparation_sha256=t.sha(private / 'preparation.json'),
                limits='First-request delivery only; no source, natural adoption or answer success measured.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    print(json.dumps(inspect_pair(parser.parse_args().private.resolve()), indent=2))
