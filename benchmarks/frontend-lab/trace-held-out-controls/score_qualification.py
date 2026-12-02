"""Bind all eight final answers to independent grades and authenticated source delivery."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import qualification_transport as transport
from qualification_transport import assess
import supported_replay
from score_wording import plans_from_roster

HERE = Path(__file__).resolve().parent
trial = assess.trial
FREEZE = HERE / 'prospective-freeze.json'


def retained_rows(private, capture_copy=None):
    trial.require(trial.sha(FREEZE) == '0c378dd518dc3bdbf6a9ce82d31c1f322bc50f07eee23f3b7ffd3c3fe3f1a89a',
                  'Historical freeze identity differs')
    freeze = trial.read(FREEZE)
    for name, digest in freeze['dependency_sha256'].items():
        path = trial.ROOT / name
        historical = HERE / 'historical' / path.name
        if path.parent == HERE and historical.is_file():
            path = historical
        trial.require(not path.is_symlink() and trial.sha(path) == digest, f'Frozen input differs: {name}')
    roster = private / 'roster.json'
    trial.require(trial.sha(roster) == freeze['private_roster_sha256'], 'Private roster differs')
    plans = plans_from_roster(private, trial.read(roster)['rows'])
    rows = []
    for plan in plans:
        stage = transport.capture_stage(plan, capture_copy)
        state = assess.attempt_status(stage, plan, retain_unresolved=True)
        try:
            raw, answer_sha = assess.terminal_answer(stage)
        except (OSError, ValueError, KeyError, TypeError):
            raw, answer_sha = None, None
        binding = dict(interaction=plan['interaction'], variant=plan['variant'],
                       answer_sha256=answer_sha,
                       source_manifest_sha256=plan['source_pin']['manifest_sha256'])
        rows.append((plan, state, raw, binding))
    for plan, _, _, binding in rows:
        binding['criteria_sha256'] = trial.sha(FREEZE)
        trial.require(Path(plan['stage']).resolve().parent == private, 'Plan names a different receipt directory')
    return rows


def score(private, rows, unpack, capture_copy=None):
    labels = trial.read(HERE / 'source-labels.json')['interactions']
    settings = trial.read(FREEZE)['runtime'] | {'full_offer_sha256': trial.read(HERE / 'tool-offers.json')['full_offer_sha256']}
    keys = {r['slot']: r['id'] for r in trial.read(private / 'blind-key.json')}
    packets = trial.read(private / 'blind/answers.json')
    votes = trial.read(private / 'blind/grades.json')
    ids = set(keys.values())
    trial.require(set(keys) == set(range(1, 9)) and len(ids) == len(packets) == len(votes) == 8
                  and ids == {p['id'] for p in packets} == {v['id'] for v in votes}, 'Missing bound grade')
    reports = []
    for plan, terminal, raw, binding in rows:
        key = keys[plan['slot']]
        packet = next(p for p in packets if p['id'] == key)
        vote = next(v for v in votes if v['id'] == key)
        assess.historical.bound_grade(vote, packet, binding, raw)
        trial.require(packet['final_text'] == (raw.decode() if raw is not None else None), 'Final prose differs')
        semantic = {field: vote[field] for field in ('factual_correctness', 'active_source', 'complete', 'citation_support')}
        case = labels[plan['interaction']]
        variant = plan['variant']
        facts = case['tasks'][variant]
        corpus = transport.capture_stage(plan, capture_copy) / 'corpus'
        trial.verify_source(corpus, variant, case)
        try:
            supplied, shell = transport.verify(plan, settings, unpack, capture_copy=capture_copy)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError) as error:
            supplied, shell = dict(first_request=False, error=type(error).__name__, detail=str(error)), set()
        audit = dict(citation_coverage=False, missing=[f['id'] for f in facts])
        credited = []
        if raw and vote['claim_byte_ranges']:
            try:
                answer = assess.citations.project(raw, vote['claim_byte_ranges'], corpus)
                audit = trial.evidence(answer, variant, corpus, case, vote['supporting_claim_indices'])
                credited = supported_replay.cited_tool_evidence(answer, audit, facts, supplied.get('exact_spans', []), shell)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                audit['citation_coverage'] = False
                audit['error'] = str(error)
        grounded = terminal['state'] == 'completed' and raw is not None and all(semantic.values()) and audit['citation_coverage']
        reports.append(dict(slot=plan['slot'], arm=plan['frozen_arm'], terminal=terminal, **binding,
            blind_grade=semantic, grader_reason=vote.get('reason'), disclosure=vote.get('disclosure'),
            grounded=grounded, transport=supplied, citation_audit=audit, cited_astrograph_spans=credited))
    eligible = all(r['transport']['first_request'] and r['transport'].get('protocol_verified', False) and r['terminal']['state'] not in ('reserved-without-terminal','not-launched')
                   for r in reports)
    candidates = [r for r in reports if r['arm'] == 'candidate']
    qualified = eligible and len(candidates) == 4 and all(r['grounded'] and r['cited_astrograph_spans'] for r in candidates)
    return dict(rows=reports, blind_grades_sha256=trial.sha(private/'blind/grades.json'),
                outcome='qualified' if qualified else 'stopped', measured_savings=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('packets','score'))
    parser.add_argument('private', type=Path)
    parser.add_argument('--decoder', type=Path)
    parser.add_argument('--capture-copy', type=Path, help='Offline disposable receipt copy; frozen plans stay unchanged')
    args = parser.parse_args()
    private = args.private.resolve(strict=True)
    rows = retained_rows(private, args.capture_copy)
    if args.action == 'packets':
        assess.packets(args.capture_copy.resolve(strict=True) if args.capture_copy else private, rows)
    else:
        decoder = args.decoder.resolve(strict=True)
        revision = subprocess.check_output(['git','-C',decoder,'rev-parse','HEAD'],text=True).strip()
        trial.require(revision == '42935709115e8b74b0b5f33164360785912c79e4' and
                      not subprocess.check_output(['git','-C',decoder,'status','--porcelain']), 'Decoder differs')
        sys.path.insert(0,str(decoder/'src'))
        from jcodemunch_mcp.encoding.decoder import decode
        print(json.dumps(score(private, rows, decode, args.capture_copy), indent=2, ensure_ascii=False))
