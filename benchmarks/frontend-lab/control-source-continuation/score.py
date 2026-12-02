"""Bind four independent answer grades to source delivered by a symbol-navigation call."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import run


def load_baseline(checkout):
    """Import the same clean, previously verified capture reader used by the trial."""
    baseline = checkout.resolve(strict=True)
    revision = subprocess.check_output(['git', '-C', baseline, 'rev-parse', 'HEAD'], text=True).strip()
    run.require(revision == '65eee4de8b0373cf5b2b5d5c709177ba62bd4c0d', 'Wrong capture reader revision')
    changed = subprocess.check_output(['git', '-C', baseline, 'status', '--porcelain', '--untracked-files=all',
                                       '--', 'benchmarks', 'bin'])
    run.require(not changed, 'Capture reader or its dependencies changed')
    sys.path.insert(0, str(baseline / 'benchmarks/frontend-lab/trace-held-out-controls'))
    import score_qualification
    return score_qualification


def returned_use(output):
    parts = output if isinstance(output, list) else [{'type': 'input_text', 'text': output}]
    endpoints = []
    for part in parts:
        if part.get('type') != 'input_text':
            continue
        text = part['text']
        if text.startswith('Wall time: ') and text.endswith('\nOutput:'):
            continue
        result = json.loads(text.split('Output:\n', 1)[-1])
        endpoints.append(result['use_site'])
    run.require(len(endpoints) == 1, 'Expected one returned use site')
    return endpoints[0]


def symbol_spans(baseline, events, outcomes, corpus):
    """Only join model-issued arguments and confirmed delivered output by the same call ID."""
    delivered = {row['call_id']: row for row in outcomes
                 if row['state'] == 'completed' and row['tool'] == 'follow_import' and row['exact_spans']}
    selected = {}
    evidence = {}
    for row in events:
        event = row['payload']
        if event['type'] == 'tool_call_started':
            cid = event['model_visible_call_id']
            if cid in delivered:
                invocation = event['invocation_payload']
                args = json.loads(invocation['payload']['arguments'])
                if type(args.get('use_line')) is int and args['use_line'] > 0:
                    selected[cid] = args
        elif event['type'] == 'inference_started':
            for item in event['request_payload']['input']:
                cid = item.get('call_id')
                if item.get('type') != 'function_call_output' or cid not in selected or cid in evidence:
                    continue
                args = selected[cid]
                site = returned_use(item['output'])
                run.require(site['path'] == args['path'] and site['excerpt'] == args['name']
                            and site['start_line'] == site['end_line'] == args['use_line'],
                            'Returned use site differs from the issued call')
                digest = baseline.trial.authenticate(site, corpus)
                use = {k: site[k] for k in ('path', 'start_byte', 'end_byte', 'start_line', 'end_line')}
                use.update(call_id=cid, tool='follow_import', endpoint='use_site', span_sha256=digest,
                           response_sha256=delivered[cid]['output_sha256'])
                evidence[cid] = [*delivered[cid]['exact_spans'], use]
    return evidence


def missed_evidence(answer, audit, facts, calls, shell, required):
    """One call must support every anchor of one independently cited missed fact."""
    matched = []
    for fact in facts:
        if fact['id'] not in required:
            continue
        indices = audit['supporting_claim_indices'][fact['id']]
        links = [cite for i in indices for cite in answer['claims'][i]['citations']
                 if cite['path'] == fact['path']]
        cited = {n for link in links for n in range(link['start'], link['end'] + 1)}
        for lines, ranges in zip(fact['alternatives'], fact['byte_alternatives'], strict=True):
            needed = {n for first, last in lines for n in range(first, last + 1)}
            if not needed <= cited:
                continue
            for cid, spans in calls.items():
                witnesses = []
                for (first, last), (begin, end) in zip(lines, ranges, strict=True):
                    for span in spans:
                        if span['path'] != fact['path']:
                            continue
                        # The resolver returns the exact identifier bytes for a use. A
                        # cited line containing that identifier proves its use at that site.
                        contains_use = (fact['id'] == 'active-flight-hook' and span.get('endpoint') == 'use_site'
                                        and first == last == span['start_line']
                                        and begin <= span['start_byte'] < span['end_byte'] <= end)
                        if span['start_byte'] <= begin < end <= span['end_byte'] or contains_use:
                            witnesses.append(span)
                            break
                if len(witnesses) == len(lines):
                    overlap = sorted(n for n in needed if (fact['path'], n) in shell)
                    matched.append(dict(call_id=cid, fact=fact['id'], lines=lines, spans=witnesses,
                                        claims=indices, shell_overlap=bool(overlap), shell_overlap_lines=overlap,
                                        unique_contribution='unknown'))
    return matched


def retained_answers(baseline, plans, criteria):
    rows = []
    for plan in plans:
        stage = Path(plan['stage'])
        state = baseline.assess.attempt_status(stage, plan, retain_unresolved=True)
        try:
            raw, digest = baseline.assess.terminal_answer(stage)
        except baseline.transport.ERRORS:
            raw, digest = None, None
        binding = dict(interaction=plan['interaction'], variant=plan['variant'], answer_sha256=digest,
                       source_manifest_sha256=plan['source_pin']['manifest_sha256'], criteria_sha256=criteria)
        rows.append((plan, state, raw, binding))
    return rows


def score_slot(baseline, row, packet, vote, record, case, decode):
    plan, terminal, raw, binding = row
    stage = Path(plan['stage'])
    corpus = stage / 'corpus'
    assess = baseline.assess
    assess.historical.bound_grade(vote, packet, binding, raw)
    run.require(packet['final_text'] == (raw.decode() if raw is not None else None), 'Final prose differs')
    semantic = {field: vote[field] for field in ('factual_correctness', 'active_source', 'complete', 'citation_support')}
    report = dict(slot=plan['slot'], terminal=terminal, **binding, blind_grade=semantic, calls=[], selected_tools=[],
                  credited=[], grounded=False, protocol_verified=False, errors=[])
    try:
        transport = baseline.transport
        trace, events, selected, errors, shell = transport.authenticated_prefix(
            stage, plan, record, record['available_schema_sha256'], record['full_tool_offer_sha256'])
        outcomes = transport.calls_for_attempt(stage, decode, assess, events=events)
        if any(call['state'] in ('invalid','undecodable','unobserved') for call in outcomes):
            errors.append('Incomplete selected-tool evidence')
        report.update(calls=outcomes, trace_sha256=run.sha(trace), errors=errors,
                      selected_tools=[{'name': c['tool_name'], 'namespace': c.get('tool_namespace')} for c in selected])
        client_events = list(transport.bounded_rows(stage/'events', errors))
        report['provider_usage'] = next((e.get('usage') for e in client_events if e.get('type') == 'turn.completed'), None)
        report['protocol_verified'] = not errors
        calls = symbol_spans(baseline, events, outcomes, corpus) if not errors else {}
    except baseline.transport.ERRORS as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
        report['protocol_verified'] = False
        calls, shell = {}, set()
    if raw and vote['claim_byte_ranges']:
        try:
            facts = case['tasks'][plan['variant']]
            answer = assess.citations.project(raw, vote['claim_byte_ranges'], corpus)
            audit = baseline.trial.evidence(answer, plan['variant'], corpus, case, vote['supporting_claim_indices'])
            report['citation_audit'] = audit
            report['grounded'] = terminal['state'] == 'completed' and all(semantic.values()) and audit['citation_coverage']
            required = record['acceptance']['require_delivered_span_for_previously_missed_independently_cited_fact']
            report['credited'] = missed_evidence(answer, audit, facts, calls, shell,
                                                 required[plan['interaction'] + '/' + plan['variant']])
        except baseline.transport.ERRORS as exc:
            report['citation_audit'] = dict(citation_coverage=False, error=f'{type(exc).__name__}: {exc}')
            report['grounded'] = False
    return report


def score(private, baseline, rows, record, decode):
    keys = run.read(private / 'blind-key.json')
    packets = run.read(private / 'blind/answers.json')
    grades = run.read(private / 'blind/grades.json')
    key_by_slot = {k['slot']: k['id'] for k in keys}
    packet_by_id = {p['id']: p for p in packets}
    grade_by_id = {g['id']: g for g in grades}
    run.require(len(keys) == len(packets) == len(grades) == 4 and set(key_by_slot) == {1, 2, 3, 4}
                and len(set(key_by_slot.values())) == 4 and set(key_by_slot.values()) == packet_by_id.keys() == grade_by_id.keys(),
                'Expected one bound blind grade per slot')
    labels = run.read(baseline.HERE / 'source-labels.json')['interactions']
    reports = []
    for row in rows:
        plan = row[0]
        key = key_by_slot[plan['slot']]
        reports.append(score_slot(baseline, row, packet_by_id[key], grade_by_id[key], record,
                                  labels[plan['interaction']], decode))
    qualifies = all(r['protocol_verified'] and r['grounded'] and r['credited'] for r in reports)
    return dict(rows=reports, blind_grades_sha256=run.sha(private/'blind/grades.json'),
                outcome='qualified' if qualifies else 'stopped', measured_savings=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('packets', 'score'))
    parser.add_argument('private', type=Path)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--catalog', required=True, type=Path)
    parser.add_argument('--freeze', required=True, type=Path)
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--decoder', type=Path)
    args = parser.parse_args()
    _, plans, record, _ = run.verify(args)
    baseline = load_baseline(args.baseline)
    private = args.private.resolve(strict=True)
    rows = retained_answers(baseline, plans, args.freeze_sha256)
    if args.action == 'packets':
        baseline.assess.packets(private, rows)
    else:
        if args.decoder is None:
            parser.error('score requires --decoder')
        decoder = args.decoder.resolve(strict=True)
        run.require(subprocess.check_output(['git','-C',decoder,'rev-parse','HEAD'],text=True).strip()
                    == '42935709115e8b74b0b5f33164360785912c79e4'
                    and not subprocess.check_output(['git','-C',decoder,'status','--porcelain']),
                    'Compact decoder differs from the verified revision')
        sys.path.insert(0, str(decoder/'src'))
        from jcodemunch_mcp.encoding.decoder import decode
        print(json.dumps(score(private, baseline, rows, record, decode), indent=2, ensure_ascii=False))
