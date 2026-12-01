"""Post-collection audit only. Never dispatches a client or changes frozen study files."""
import argparse
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import trial as t

collection = t.load('ordinary_post_collection', t.HERE / 'collect.py')
launcher = t.load('ordinary_post_launcher', t.HERE / 'launch.py')
replay = t.load('ordinary_post_replay', t.HERE / 'replay.py')
from mcp_client import batch_replies, batch_requests

FREEZE_REVISION = 'fc1229658cd62bc5498a258b84bcee48bd833b84'
FREEZE_SHA256 = '1dbdee81977c749bed67ea1bd364b7e1b2103c6d159f044bb3bfecbd193190ee'


def published_freeze(result, frozen):
    t.require((result['base'], result['freeze_revision'], result['freeze_sha256']) ==
              (frozen['base'], FREEZE_REVISION, FREEZE_SHA256),
              'published freeze provenance differs')


def first_guidance(request, treatment, guidance):
    received = any(obj.get('type') == 'tool_search' and guidance in obj.get('description', '')
                   for item in request['input'] if item.get('role') == 'developer'
                   for obj in collection.walk(item))
    t.require(received is (treatment == 'candidate'), 'first-request guidance differs')


def session_trace(slot, treatment, guidance):
    traces = list((slot / 'traces').rglob('trace.jsonl'))
    t.require(len(traces) == 1, 'missing or ambiguous trace')
    trace = traces[0]
    rows = list(collection.audit.rows(trace))
    threads = {row['thread_id'] for row in rows if row.get('thread_id')}
    t.require(len(threads) == 1, 'expected exactly one thread in the retained trace')
    first = next((row['payload'] for row in rows
                  if row['payload']['type'] == 'inference_started'), None)
    t.require(first is not None, 'missing first inference request')
    request = collection.audit.event_payload(trace, first, 'request_payload', 'inference_request')
    first_guidance(request, treatment, guidance)


def roster(rows, arm_key):
    expected = {(p['slot'], p['variant'], p['arm']) for p in t.ROSTER}
    t.require(all(type(row['slot']) is int for row in rows), 'slot must be a JSON integer')
    actual = [(r['slot'], r['variant'], r[arm_key]) for r in rows]
    t.require(len(actual) == 4 and set(actual) == expected, 'frozen roster identity differs')


def outcome(rows):
    roster(rows, 'treatment')
    return t.outcome(rows)


def preservation(frozen):
    t.require(t.sha(t.HERE / 'freeze.json') == FREEZE_SHA256, 'freeze bytes changed')
    for name, digest in frozen['artifact_sha256'].items():
        t.require(t.sha(t.ROOT / name) == digest, 'pinned artifact changed: ' + name)


def freeze_material(facts, material):
    frozen = {fact['id']: fact for fact in facts}
    for key, fact_id in (('binding', 'active-binding'), ('count', 'count-range')):
        fact = frozen[fact_id]
        spans = material[key]
        t.require(all(span['path'] == fact['path'] and span['blob'] == fact['blob']
                      for span in spans), 'material pin identity differs from freeze')
        byte_ranges = [[span['start_byte'], span['end_byte']] for span in spans]
        line_ranges = [[span['start_line'], span['end_line']] for span in spans]
        t.require((byte_ranges, line_ranges) in zip(fact['byte_alternatives'], fact['alternatives']),
                  'material pin ranges differ from freeze')


def plan_command(plan, stage, binary, client):
    arm = plan['frozen_arm']
    runtime_arm = 'shell' if arm == 'shell' else 'mcp'
    expected = t.command(arm, stage, binary, client)
    stages = [stage.parent / f"slot-{row['slot']}" for row in t.ROSTER]
    launcher.native.scope(expected, stage / 'corpus', [*stages, Path('/private/var/tmp')],
                          stage, runtime_arm)
    t.require(plan['arm'] == runtime_arm and plan['argv'] == expected,
              'retained launch differs from frozen command or treatment')


def launch_pins(private, binary, frozen, preparation):
    t.require(preparation['revision'] == FREEZE_REVISION and
              preparation['freeze_sha256'] == FREEZE_SHA256, 'prepared freeze differs')
    client = preparation['client']
    t.require(t.sha(client) == preparation['client_sha256'] == frozen['client_executable_sha256'],
              'prepared client executable differs')
    t.require(str(binary) == preparation['binary'] and
              t.sha(binary) == preparation['binary_sha256'] == frozen['binary_sha256'],
              'prepared release executable differs')
    t.require(preparation['catalog_sha256'] == frozen['model_catalog_sha256'],
              'prepared catalogue differs')
    for plan in preparation['plans']:
        stage = private / f"slot-{plan['slot']}"
        t.require(plan['stage'] == str(stage) and plan == t.read(stage / 'plan.json') and
                  plan['binary'] == preparation['binary'] and
                  plan['binary_sha256'] == preparation['binary_sha256'] and
                  plan['freeze_sha256'] == FREEZE_SHA256 and
                  plan['source_pin'] == frozen['source_pins'][plan['variant']],
                  'prepared slot differs from freeze')
        plan_command(plan, stage, binary, client)
        t.require(t.sha(stage / 'client-config/models.json') == frozen['model_catalog_sha256'],
                  'launched catalogue differs')
        tools = stage / 'tools'
        if plan['arm'] == 'shell':
            t.require(not plan['tool_pins'] and not any(tools.iterdir()), 'shell tools differ')
            continue
        expected_tools = {'astrograph-codex': (t.ROOT / 'bin/astrograph-codex').read_bytes(),
                          'proxy.py': (t.HERE / 'proxy.py').read_bytes(),
                          'astrograph-local': launcher.shim_bytes(plan['frozen_arm'], tools, binary)}
        t.require(plan['tool_pins'].keys() == expected_tools.keys() and
                  (tools / 'codex').is_symlink() and (tools / 'codex').resolve() == Path(client),
                  'prepared prototype tools differ')
        for name, contents in expected_tools.items():
            target = tools / name
            t.require(not target.is_symlink() and target.read_bytes() == contents and
                      t.sha(target) == plan['tool_pins'][name], 'prepared prototype tool bytes differ')


def session_audits(row, observed, facts):
    t.require(row['state'] == observed['state'] == 'completed' and
              type(observed['returncode']) is int and observed['returncode'] == 0 and
              observed['completed_turn'] is True, 'retained terminal receipt incomplete')
    for key in ('first_tool', 'mcp_calls_by_tool', 'shell_commands', 'guidance_visible',
                'active_binding_delivered_by_astrograph', 'active_binding_shell_overlap'):
        t.require(row[key] == observed[key], 'reported trace field differs: ' + key)
    launch_ok = (observed.get('trace') == 'verified payload hashes' and
                 all(observed.get(key) is True for key in ('source_export_verified',
                     'launch_matches', 'shell_scope_verified', 'wrapper_scope_verified')))
    candidate = row['treatment'] == 'candidate'
    offers = observed['offered_mcp_tools']
    tool_offer_ok = (observed.get('tool_inventory_verified') is True and
                     observed.get('guidance_visible') is candidate and
                     ('follow_import' in offers if candidate else not offers))
    delivery = observed['delivery_indicators']
    delivery_ok = (delivery.keys() == {fact['id'] for fact in facts} and
                   all(found is True for found in delivery.values()))
    for key, verified in (('launch_audit', launch_ok), ('tool_offer_audit', tool_offer_ok),
                          ('source_delivery_audit', delivery_ok)):
        t.require(row[key] is verified and verified, 'retained session ' + key + ' failed')
    return delivery


def pin_source(pin, root):
    path = root / pin['path']
    t.require(path.resolve().is_relative_to(root.resolve()), 'pin escapes checkout')
    raw = path.read_bytes()
    t.require(t.blob(raw) == pin['blob'], 'pinned blob differs')
    start, end = pin['start_byte'], pin['end_byte']
    t.require(0 <= start < end <= len(raw), 'invalid pinned interval')
    t.require(hashlib.sha256(raw[start:end]).hexdigest() == pin['sha256'], 'pinned span differs')
    t.require(raw[:start].count(b'\n') + 1 == pin['start_line'] and
              raw[:end-1].count(b'\n') + 1 == pin['end_line'], 'pinned display lines differ')


def binding(result, root, pins):
    t.require(result.get('status') == 'resolved' and result.get('kind') == 'import',
              'not a resolved import')
    for key in ('import', 'destination'):
        row, expected = result[key], pins[key + '_endpoint']
        coordinates = ('start_byte', 'end_byte', 'start_line', 'end_line')
        t.require(all(type(row[field]) is int for field in coordinates),
                  'endpoint coordinates must be JSON integers')
        pin_source(expected, root)
        replay.authenticate(row, root)
        t.require(all(row[field] == expected[field] for field in ('path', *coordinates)),
                  'binding endpoint differs from independent pin')
    for spans in pins['material'].values():
        for span in spans:
            pin_source(span, root)
            row = result['import' if span['path'] == result['import']['path'] else 'destination']
            t.require(row['path'] == span['path'] and row['start_byte'] <= span['start_byte'] and
                      row['end_byte'] >= span['end_byte'], 'material binding/count span omitted')


def cites(answer, spans, reviewed_indices):
    citations = [citation for index in reviewed_indices
                 for citation in answer['claims'][index]['citations']]
    return all(all(any(c['path'] == p['path'] and c['start'] <= n <= c['end']
        for c in citations) for n in range(p['start_line'], p['end_line'] + 1)) for p in spans)


def public_replay(binary, fixture, frozen, pins):
    t.require(t.sha(binary) == frozen['binary_sha256'], 'release binary differs')
    request = batch_requests([dict(jsonrpc='2.0', id=2, method='tools/call', params=dict(
        name='follow_import', arguments=dict(path=t.PREFIX + 'index.tsx', name='countPrimes',
                                           max_result_bytes=8192)))])
    rows = []
    for variant in ('original', 'edited'):
        root = (fixture / variant).resolve()
        t.verify_source(root, variant, frozen)
        pair = []
        for arm in ('released', 'candidate'):
            with tempfile.TemporaryDirectory() as cache:
                process = subprocess.run([sys.executable, '-B', str(t.HERE / 'proxy.py'), arm,
                    str(binary), 'serve', '--root', str(root)], input=request, text=True,
                    capture_output=True, timeout=30, env=dict(os.environ, ASTROGRAPH_CACHE_DIR=cache))
            t.require(process.returncode == 0, 'stdio failed: ' + process.stderr[-1000:])
            response, = batch_replies(process.stdout)
            result = json.loads(response['result']['content'][0]['text'])
            binding(result, root, pins[variant])
            pair.append(result)
            rows.append(dict(variant=variant, arm=arm, independent_endpoints=True,
                             material_binding_and_count_spans=True))
        t.require(pair[0] == pair[1], 'prototype changed binding response')
    return rows


def completed_answer(events, answer_bytes):
    t.require(events and events[-1]['type'] == 'turn.completed',
              'answer has no completed final turn')
    last_message = next((e['item']['text'] for e in reversed(events)
                         if e['type'] == 'item.completed' and e['item']['type'] == 'agent_message'), None)
    t.require(last_message is not None and last_message.encode() == answer_bytes,
              'answer bytes differ from final agent message')


def blind_answer(row, key, grade, packet, raw_packet, answer_bytes):
    t.require(row['independent_review'] is True and grade['blind'] is True and
              row['variant'] == key['variant'] == grade['variant'] == packet['variant'],
              'blind grade or source variant differs')
    t.require(set(packet) == {'id', 'variant', 'answer_sha256', 'answer'} and
              packet['id'] == key['id'] and
              packet['answer_sha256'] == hashlib.sha256(answer_bytes).hexdigest() and
              base64.b64decode(raw_packet, validate=True) == answer_bytes,
              'blinded packet differs from the retained answer')
    answer = json.loads(answer_bytes)
    t.require(packet['answer'] == answer, 'parsed blind answer differs from retained answer')
    return answer


def natural(slot, variant, pins, answer, reviewed_facts):
    """Use authenticated inference payloads, joined to the model's actual call ID."""
    traces = list((slot / 'traces').rglob('trace.jsonl'))
    t.require(len(traces) == 1, 'missing or ambiguous trace')
    trace = traces[0]
    calls, verified = {}, {}
    for row in collection.audit.rows(trace):
        event = row['payload']
        if event['type'] == 'tool_call_started':
            call = collection.audit.event_payload(trace, event, 'invocation_payload', 'tool_invocation')
            calls[event['model_visible_call_id']] = call
        if event['type'] != 'inference_started':
            continue
        request = collection.audit.event_payload(trace, event, 'request_payload', 'inference_request')
        for item in request['input']:
            call_id = item.get('call_id')
            call = calls.get(call_id, {})
            if call.get('tool_namespace') != 'mcp__astrograph' or call.get('tool_name') != 'follow_import':
                continue
            args = call.get('payload', {}).get('arguments', {})
            if isinstance(args, str):
                args = json.loads(args)
            if args.get('path') != t.PREFIX + 'index.tsx' or args.get('name') != 'countPrimes':
                continue
            if item.get('type') not in ('function_call_output', 'custom_tool_call_output'):
                continue
            output = item.get('output')
            parts = [output] if isinstance(output, str) else [p.get('text', '') for p in (output or [])]
            for part in parts:
                try:
                    result = json.loads(part)
                except (ValueError, TypeError):
                    continue
                if not isinstance(result, dict) or result.get('status') != 'resolved':
                    continue
                binding(result, slot / 'corpus', pins[variant])
                verified[call_id] = dict(call_id=call_id,
                    response_sha256=hashlib.sha256(part.encode()).hexdigest(),
                    cited_binding=cites(answer, pins[variant]['material']['binding'],
                                        reviewed_facts['active-binding']),
                    cited_count=cites(answer, pins[variant]['material']['count'],
                                      reviewed_facts['count-range']))
    return list(verified.values())


def run(private, binary, fixture):
    frozen = t.read(t.HERE / 'freeze.json')
    preservation(frozen)
    audit_pins = t.read(t.HERE / 'audit-pins.json')
    t.require(audit_pins['source_review_sha256'] == frozen['source_review']['sha256'] ==
              t.sha(t.ROOT / frozen['source_review']['path']), 'independent source review differs')
    pins = audit_pins['variants']
    for variant, facts in frozen['tasks'].items():
        freeze_material(facts, pins[variant]['material'])
    result = t.read(t.HERE / 'results.json')
    published_freeze(result, frozen)
    roster(result['slots'], 'treatment')
    preparation = t.read(private / 'preparation.json')
    roster(preparation['plans'], 'frozen_arm')
    launch_pins(private, binary, frozen, preparation)
    for plan in preparation['plans']:
        session_trace(private / f"slot-{plan['slot']}", plan['frozen_arm'], frozen['treatment']['text'])
    keys = t.read(private / 'blind-arm-key.json')
    roster(keys, 'arm')
    observed = collection.collect(private)['rows']
    roster(observed, 'treatment')
    grades = t.read(private / 'blind/grade.json')
    packets = t.read(private / 'blind/answers.json')
    raw_packets = t.read(private / 'blind/raw-answers.json')
    case_ids = {key['id'] for key in keys}
    t.require(len(case_ids) == len(keys) == len(packets) and
              case_ids == grades.keys() == raw_packets.keys() == {p['id'] for p in packets},
              'blinded case identities differ')
    t.require(t.sha(private / 'blind/grade.json') == result['blind_grades_sha256'], 'blind grades changed')
    rows = copy.deepcopy(result['slots'])
    for row in rows:
        slot = private / f"slot-{row['slot']}"
        obs = next(o for o in observed if o['slot'] == row['slot'])
        key = next(k for k in keys if k['slot'] == row['slot'])
        grade = grades[key['id']]
        t.require(t.sha(slot / 'answer') == row['answer_sha256'] == obs['answer_sha256'] ==
                  key['answer_sha256'] == grade['answer_sha256'], 'answer identity differs')
        t.require(row['event_sha256'] == obs['event_sha256'], 'scored events changed')
        row['delivery_indicators'] = session_audits(row, obs, frozen['tasks'][row['variant']])
        answer_bytes = (slot / 'answer').read_bytes()
        completed_answer(collection.audit.rows(slot / 'events'), answer_bytes)
        packet = next(p for p in packets if p['id'] == key['id'])
        answer = blind_answer(row, key, grade, packet, raw_packets[key['id']], answer_bytes)
        support = t.evidence(answer, row['variant'], slot / 'corpus', frozen, grade['facts'])
        t.require(support == row['audited_citation_coverage'] and grade == row['grade'], 'grade changed')
        t.require(row['complete'] == grade['complete'] and
                  row['citation_support'] == support['citation_coverage'] and
                  row['active_source'] == grade['active_source'] and
                  row['factual_correctness'] == grade['factual_correctness'], 'reported grade differs')
        verified = natural(slot, row['variant'], pins, answer, support['supporting_claim_indices'])
        natural_evidence = any(v['cited_binding'] for v in verified)
        t.require(row['natural_active_binding_evidence'] is natural_evidence,
                  'reported natural binding evidence differs')
        unique_attribution = None if row['treatment'] == 'candidate' else False
        t.require(row['unique_cited_binding_attribution'] is unique_attribution and
                  row['active_binding_shell_overlap'] == obs['active_binding_shell_overlap'] and
                  (unique_attribution is False or obs['active_binding_shell_overlap']),
                  'reported unique attribution differs from observed overlap')
        row['post_collection_binding_responses'] = verified
        row['post_collection_attribution'] = ('unknown; shell overlap retained; natural use and exact '
            'response delivery do not establish unique contribution' if row['treatment'] == 'candidate'
            else 'not applicable; shell arm')
    verdict = outcome(rows)
    t.require(verdict == result['outcome'], 'reported verdict differs')
    return dict(kind='post-collection audit; no scored redispatch', freeze_revision=FREEZE_REVISION,
        freeze_sha256=FREEZE_SHA256, frozen_artifacts_preserved=True,
        binary_sha256=t.sha(binary), results_sha256=t.sha(t.HERE / 'results.json'),
        audit_pins_sha256=t.sha(t.HERE / 'audit-pins.json'),
        roster_identities_verified=True, scored_answers_and_events_preserved=True,
        public_stdio=public_replay(binary, fixture, frozen, pins),
        slots=[{k: row[k] for k in ('slot','variant','treatment','answer_sha256','event_sha256',
            'natural_active_binding_evidence','unique_cited_binding_attribution',
            'active_binding_shell_overlap','delivery_indicators','post_collection_binding_responses',
            'post_collection_attribution')} for row in rows],
        outcome=verdict,
        limits=['Post-collection audit does not change frozen criteria or grades.',
                'Unique attribution unknown with overlapping shell evidence; no effectiveness/cost claim.',
                'Pure rules and source wiring only; no React/browser runtime verification.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument('fixture', type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.private.resolve(), args.binary.resolve(), args.fixture.resolve()), indent=2))
