"""Prepare blinded answers or replay the four control-source verdicts."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import subprocess

HERE = Path(__file__).resolve().parent
# The predecessor assessor itself imports a module named qualification.
spec = importlib.util.spec_from_file_location('continuation_roster', HERE / 'qualification.py')
roster = importlib.util.module_from_spec(spec)
spec.loader.exec_module(roster)
sys.path.insert(0, str(HERE.parent / 'trace-held-out-controls'))
import qualification_transport as historical
import supported_replay

assess = historical.assess
trial = assess.trial


def capture_receipt(stage):
    """Cover the inputs read by the transport and authenticated-final readers."""
    files = [stage / name for name in ('plan.json', 'launch.json', 'terminal.json', 'process.json', 'events', 'answer')]
    files.extend(path for path in (stage / 'traces').rglob('*') if path.is_file() or path.is_symlink())
    inventory = {}
    for path in sorted(files):
        if not path.is_file() or path.is_symlink() or path.resolve() != path:
            raise ValueError(f'Unexpected capture member {path.relative_to(stage)}')
        inventory[path.relative_to(stage).as_posix()] = roster.sha(path)
    canonical = json.dumps(inventory, sort_keys=True, separators=(',', ':')).encode()
    return dict(files=len(inventory), sha256=hashlib.sha256(canonical).hexdigest())


def retained_rows(private):
    plans, _ = roster.verify(private)
    receipts = trial.read(HERE / 'capture-receipts.json')
    actual = [capture_receipt(Path(plan['stage'])) for plan in plans]
    if actual != receipts['captures'] or roster.sha(private / 'freeze-acceptance.json') != receipts['freeze_acceptance_sha256']:
        raise ValueError('Retained capture or independent freeze acceptance differs')
    rows = assess.packet_rows(plans, retain_unresolved=False)
    for _, _, _, binding in rows:
        binding['criteria_sha256'] = roster.sha(roster.FREEZE)
    return rows


def score(private, rows, decode):
    from transport import assess_plan
    freeze = trial.read(roster.FREEZE)
    labels = trial.read(HERE.parent / 'trace-held-out-controls/source-labels.json')['interactions']
    packets = trial.read(private / 'blind/answers.json')
    grades = trial.read(private / 'blind/grades.json')
    keys = trial.read(private / 'blind-key.json')
    by_slot = {row['slot']: row['id'] for row in keys}
    packet_by_id = {p['id']: p for p in packets}
    grade_by_id = {g['id']: g for g in grades}
    ids = set(by_slot.values())
    if (set(by_slot) != {1, 2, 3, 4} or len(ids) != 4
            or any(len(records) != 4 for records in (keys, packets, grades))
            or set(packet_by_id) != ids or set(grade_by_id) != ids):
        raise ValueError('Four unique bound packets and grades required')
    results = []
    for plan, terminal, raw, binding in rows:
        key = by_slot[plan['slot']]
        packet, grade = packet_by_id[key], grade_by_id[key]
        assess.historical.bound_grade(grade, packet, binding, raw)
        if packet['final_text'] != (raw.decode() if raw is not None else None):
            raise ValueError('Blind prose differs from the terminal answer')
        case, variant = labels[plan['interaction']], plan['variant']
        facts = case['tasks'][variant]
        semantic = {field: grade[field] for field in ('factual_correctness', 'active_source', 'complete', 'citation_support')}
        try:
            transport = assess_plan(plan, freeze, decode)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError) as error:
            transport = dict(protocol_verified=False, error=str(error), eligible_spans=[], shell_delivered_lines=[])
        audit = dict(citation_coverage=False, missing=[f['id'] for f in facts])
        credited = []
        if raw and grade['claim_byte_ranges']:
            corpus = Path(plan['stage']) / 'corpus'
            try:
                answer = assess.citations.project(raw, grade['claim_byte_ranges'], corpus)
                audit = trial.evidence(answer, variant, corpus, case, grade['supporting_claim_indices'])
                credited = supported_replay.cited_tool_evidence(answer, audit, facts, transport['eligible_spans'],
                                                               transport['shell_delivered_lines'])
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                audit.update(citation_coverage=False, error=str(error))
        targets = {'active-grid-rule'} if plan['interaction'] == 'browser-instrument' else {'hook-exposes-command'}
        if plan['interaction'] == 'lunar-lander' and variant == 'original':
            targets.add('active-flight-hook')
        grounded = terminal['state'] == 'completed' and all(semantic.values()) and audit['citation_coverage']
        connected = any(row['fact'] in targets for row in credited)
        shell_ranges = {}
        for path, number in sorted(transport.pop('shell_delivered_lines')):
            ranges = shell_ranges.setdefault(path, [])
            if ranges and ranges[-1][1] + 1 == number:
                ranges[-1][1] = number
            else:
                ranges.append([number, number])
        transport['shell_delivered_ranges'] = shell_ranges
        results.append(dict(slot=plan['slot'], **binding, terminal=terminal, grade=semantic,
                            grader_reason=grade.get('reason'), grounded=grounded, citation_audit=audit,
                            transport=transport, cited_continuation_evidence=credited,
                            qualifies=bool(grounded and connected and transport['protocol_verified'])))
    return dict(outcome='qualified' if all(r['qualifies'] for r in results) else 'stopped',
                rows=results, blind_grades_sha256=roster.sha(private / 'blind/grades.json'),
                freeze_sha256=roster.sha(roster.FREEZE), measured_savings=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['packets', 'score'])
    parser.add_argument('private', type=Path)
    parser.add_argument('--decoder', type=Path)
    args = parser.parse_args()
    root = args.private.resolve(strict=True)
    observed = retained_rows(root)
    if args.action == 'packets':
        assess.packets(root, observed)
    else:
        decoder = args.decoder.resolve(strict=True)
        revision = subprocess.check_output(['git', '-C', decoder, 'rev-parse', 'HEAD'], text=True).strip()
        if (revision != '42935709115e8b74b0b5f33164360785912c79e4'
                or subprocess.check_output(['git', '-C', decoder, 'status', '--porcelain'])):
            raise ValueError('Decoder differs from the held-out study')
        sys.path.insert(0, str(decoder / 'src'))
        from jcodemunch_mcp.encoding.decoder import decode
        print(json.dumps(score(root, observed, decode), indent=2))
