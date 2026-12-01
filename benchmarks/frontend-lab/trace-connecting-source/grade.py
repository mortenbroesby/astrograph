"""Prepare private blind packets; bind independent grades to retained final messages."""
import argparse
import json
from pathlib import Path
import secrets

import trial as t

collect = t.load('connecting_grade_collection', t.HERE / 'collect.py')


def parse_answer(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return dict(unparsed_final_message=raw.decode())


def packets(private):
    prep = t.read(private / 'preparation.json')
    t.roster(prep['plans'], 'frozen_arm')
    frozen = t.read(t.HERE / 'freeze.json')
    packets, key = [], []
    for plan in prep['plans']:
        slot = private / f"slot-{plan['slot']}"
        try:
            raw = collect.completed_answer(slot)
        except (OSError, ValueError, KeyError, TypeError):
            raw = None
        identifier = secrets.token_hex(16)
        task = frozen['interactions'][plan['interaction']]
        packet = dict(id=identifier, interaction=plan['interaction'], variant=plan['variant'],
            answer=parse_answer(raw) if raw is not None else None,
            answer_sha256=t.digest(raw) if raw is not None else None,
            source_manifest_sha256=task['source_pins'][plan['variant']]['manifest_sha256'],
            criteria_sha256=t.sha(t.HERE / 'freeze.json'))
        packets.append(packet)
        key.append(dict(id=identifier, slot=plan['slot'], interaction=plan['interaction'],
                        variant=plan['variant'], treatment=plan['frozen_arm']))
    secrets.SystemRandom().shuffle(packets)
    # These are private because answers may quote contributor-owned source.
    blind = private / 'blind'
    blind.mkdir(mode=0o700)
    for path, value in ((blind / 'answers.json', packets), (private / 'blind-arm-key.json', key)):
        with path.open('x') as out:
            out.write(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    return dict(packets=8, scored=False,
                next='Independent semantic reviewer reads blind/answers.json and frozen criteria; writes blind/grades.json.')


def bound_grade(grade, packet, row, raw):
    t.require(grade['blind'] is True and grade['independent_review'] is True,
              'independent blind grade missing')
    for key in ('interaction', 'variant', 'answer_sha256', 'source_manifest_sha256', 'criteria_sha256'):
        t.require(grade[key] == packet[key] == row[key], 'grade binding differs: ' + key)
    if raw is not None:
        t.require(packet['answer'] == parse_answer(raw) and packet['answer_sha256'] == t.digest(raw),
                  'blind packet differs from final message')
    else:
        t.require(packet['answer'] is None and packet['answer_sha256'] is None,
                  'failed slot cannot have a completed blind answer')
    t.require(grade['id'] == packet['id'], 'blind grade ID differs')
    for key in ('complete', 'factual_correctness', 'active_source', 'citation_support'):
        t.require(type(grade[key]) is bool, 'missing boolean independent judgment: ' + key)


def finalize(private):
    observed = collect.collect(private)
    rows = observed['rows']
    t.roster(rows)
    keys = t.read(private / 'blind-arm-key.json')
    t.roster(keys)
    packets = t.read(private / 'blind/answers.json')
    grades = t.read(private / 'blind/grades.json')
    t.require(len(packets) == len(grades) == 8 and
              len({p['id'] for p in packets}) == len({g['id'] for g in grades}) == 8,
              'need eight unique blind packets and grades')
    t.require({p['id'] for p in packets} == {g['id'] for g in grades} == {k['id'] for k in keys},
              'blind packet, grade and arm key IDs differ')
    frozen = t.read(t.HERE / 'freeze.json')
    for row in rows:
        slot = private / f"slot-{row['slot']}"
        task = frozen['interactions'][row['interaction']]
        key = next(k for k in keys if k['slot'] == row['slot'])
        packet = next(p for p in packets if p['id'] == key['id'])
        grade = next(g for g in grades if g['id'] == key['id'])
        try:
            raw = collect.completed_answer(slot)
        except (OSError, ValueError, KeyError, TypeError):
            raw = None
        t.require(key['interaction'] == row['interaction'] and key['variant'] == row['variant'] and
                  key['treatment'] == row['treatment'], 'blind arm key differs')
        bound_grade(grade, packet, row, raw)
        row.update(launch_audit=all(row.get(k) is True for k in
            ('source_export_verified', 'launch_matches', 'shell_scope_verified', 'wrapper_scope_verified')),
            tool_offer_audit=row.get('tool_inventory_verified') is True)
        if raw is None:
            row.update(independent_review=True, complete=False, factual_correctness=False,
                active_source=False, citation_support=False, natural_connecting_evidence=False)
            continue
        answer = parse_answer(raw)
        if not isinstance(answer, dict) or not isinstance(answer.get('claims'), list) or not answer['claims']:
            row.update(independent_review=True, complete=False, factual_correctness=grade['factual_correctness'],
                active_source=grade['active_source'], citation_support=False,
                natural_connecting_evidence=False, format_failure=True)
            continue
        support = grade['supporting_claim_indices']
        try:
            citation = t.evidence(answer, row['variant'], slot / 'corpus', task, support)
        except (ValueError, KeyError, TypeError):
            row.update(independent_review=True, complete=False, factual_correctness=grade['factual_correctness'],
                active_source=grade['active_source'], citation_support=False,
                natural_connecting_evidence=False, citation_failure=True)
            continue
        natural = collect.natural(row, task, row['variant'], answer, support)
        row.update(independent_review=True,
            complete=grade['complete'], factual_correctness=grade['factual_correctness'],
            active_source=grade['active_source'], citation_support=grade['citation_support'] and citation['citation_coverage'],
            citation_audit=citation, natural_connecting_evidence=bool(natural),
            cited_connecting_evidence=natural, unique_contribution='unknown',
            source_delivery_audit=all(v is True for v in row.get('delivery_indicators', {}).values())
                and set(row.get('delivery_indicators', {})) == {f['id'] for f in task['tasks'][row['variant']]})
        # A reported semantic pass cannot overrule absent connecting citations.
        row['complete'] = row['complete'] and citation['citation_coverage']
    for row in rows:
        row.pop('shell_delivered_lines', None)
    return dict(base=t.BASE, freeze_sha256=t.sha(t.HERE / 'freeze.json'),
        blind_grades_sha256=t.sha(private / 'blind/grades.json'), slots=rows,
        outcome=t.outcome(rows),
        limits='Qualification only. No comparative quality/cost claim. Shell overlap confirms joint delivery; unique contribution unknown.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('packets', 'finalize'))
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    print(json.dumps((packets if args.action == 'packets' else finalize)(args.private.resolve()), indent=2))
