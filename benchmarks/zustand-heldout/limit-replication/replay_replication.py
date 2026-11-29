"""Replay the scoped limit-description replication from frozen public receipts."""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'benchmarks'))
import native_trial


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


scorer = module('scoped_scorer', HERE.parent / 'abstention/replay.py')
MANIFEST_SHA = 'fa8a8be899e3d60c2ebd1216c16226a32bf7e7ae1a0ba0f0106e2440d7c041e8'
BEFORE = '38e73bf9aeef360536f4ac42dab08af0ecd8b04a47ffba6e5bf2e383830f7e18'
AFTER = '961f343b7bed5357d558ff649b3fdc753997ae6b4cc55ce100dab708c16210ca'
ROSTER = [{'slot': i + 1, 'pair': i // 2 + 1, 'arm': arm} for i, arm in enumerate(
    ('control', 'candidate', 'candidate', 'control', 'control', 'candidate', 'candidate', 'control'))]


def decision(lost, deltas, uncertainty, all_pass=False, violation=False):
    # A zero denominator can be the consequence of a fully observed loss of
    # quality. Derived undefined rates do not erase a witnessed paired loss.
    if lost and not set(uncertainty) - {'undefined primary per-success cost'}:
        return 'reject'
    if uncertainty or len(deltas) != 2 or any(d is None for d in deltas):
        return 'inconclusive'
    if lost or violation or any(d > 0 for d in deltas):
        return 'reject'
    if all_pass and all(d < 0 for d in deltas):
        return 'replicated-on-second-task'
    return 'inconclusive'


def exposure(row, manifest):
    arm = row['arm']
    entries, inventories = row.get('presentation'), row.get('inventory')
    expected = {'before': BEFORE, 'after': AFTER if arm == 'candidate' else BEFORE}
    return bool(entries and inventories and all(i == expected for i in inventories) and all(
        e.get('description_sha256') == manifest['presentation_sha256'][arm]
        and e.get('limit_declaration') == 'limit?: number;'
        and e.get('description_tokens') == manifest['expected_discovery_description_tokens'][arm]
        and e.get('bounds_text_observed') is (arm == 'candidate') for e in entries))


def outside_anchor_citations(answer, grade, oracle):
    """Attribute the frozen scorer's per-claim off-anchor errors to the original cited spans."""
    try:
        claims = json.loads(answer)['claims']
    except (ValueError, KeyError, TypeError):
        return []
    audit = []
    for index, (claim, vote) in enumerate(zip(claims, grade['claims'])):
        if vote['kind'] != 'assertion':
            continue
        anchors = [oracle['anchors'][name] for fact in vote['facts']
                   for alternative in oracle['facts'][fact] for name in alternative]
        for citation_index, citation in enumerate(claim.get('citations', [])):
            if (not isinstance(citation, dict) or type(citation.get('start')) is not int
                    or type(citation.get('end')) is not int):
                continue
            if not any(citation.get('path') == oracle['files'][a['file']]['path']
                       and citation['start'] <= a['end'] and citation['end'] >= a['start']
                       for a in anchors):
                audit.append({'claim_index':index,'citation_index':citation_index,'facts':vote['facts'],
                              'citation':citation,'reason':'outside frozen anchors for this claim'})
    return audit


def calculate(rows, grades, manifest):
    if manifest['roster'] != ROSTER:
        raise ValueError('changed frozen roster')
    by_slot = {r['slot']: r for r in rows}
    if len(by_slot) != len(rows) or any(s not in range(1, 9) for s in by_slot):
        raise ValueError('duplicate or unknown slot')
    _, oracle, sources = scorer.load_evidence()
    oracle_hash = hashlib.sha256((HERE.parent / 'abstention/cases/oracle.json').read_bytes()).hexdigest()
    if manifest['oracle_sha256'] != oracle_hash:
        raise ValueError('oracle mismatch')
    expected_blinds = [r['blind'] for r in rows]
    if len(set(expected_blinds)) != len(expected_blinds) or set(grades) - set(expected_blinds):
        raise ValueError('changed blind roster')
    attempts, uncertainty, violations = [], set(), []
    for slot in ROSTER:
        row = by_slot.get(slot['slot'])
        if row is None:
            attempts.append({**slot, 'launched': False, 'quality': {'grounded': False}, 'seconds': None, 'tokens': None, 'usage': None, 'delivered': False})
            uncertainty.add('missing scheduled slot')
            continue
        if any(row.get(k) != v for k, v in slot.items()):
            raise ValueError('slot differs from roster')
        if type(row['launched']) is not bool or (row['timeout'] is not None and type(row['timeout']) is not bool):
            raise ValueError('invalid process receipt')
        if row['process_status'] is not None and type(row['process_status']) is not int:
            raise ValueError('invalid process status')
        if not row['launched'] and any(row.get(k) is not None for k in ('process_status','seconds','normalized_tokens')):
            raise ValueError('measurement on unlaunched slot')
        if row['launched'] and row.get('manifest_sha256') != MANIFEST_SHA:
            raise ValueError('changed launch manifest')
        elapsed = row.get('seconds')
        if elapsed is not None and (type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0):
            raise ValueError('invalid elapsed')
        usage = native_trial.normalized_tokens(dict(row, client='codex', version=manifest['client']))
        if usage != row.get('normalized_tokens'):
            raise ValueError('invalid provider normalization')
        answer = row.get('answer')
        grade = grades.get(row.get('blind'))
        quality = {'grounded': False, 'problems': ['missing answer or blind judgment']}
        if isinstance(answer, str) and grade is not None:
            roster = [{'id': row['blind'], 'view': 'sufficient'}]
            scored = scorer.compute(oracle, sources, roster, [{'id': row['blind'], 'answer': answer}], {row['blind']: grade})['attempts'][0]
            quality = {**scored, 'grounded': scored['success'],
                       'outside_frozen_anchors':outside_anchor_citations(answer,grade,oracle)}
            if not scored['success'] and row.get('process_status') == 0 and row.get('timeout') is False:
                violations.append(slot['slot'])
        else:
            uncertainty.add('missing answer or blind judgment')
        audit = row.get('source_audit') or {}
        scope = audit.get('scope') == 'only_corpus' and audit.get('writes') is False and audit.get('immutable') is True and row.get('files_verified') is True
        if audit.get('writes') is True or audit.get('immutable') is False or audit.get('scope') not in (None, 'only_corpus'):
            violations.append(slot['slot'])
        requests = row.get('requests')
        model = bool(requests) and all(r == {'model': manifest['model'], 'effort': 'low'} for r in requests)
        calls = row.get('calls')
        tools_ok = bool(calls) and all(c.get('tool') in ('astrograph.search_code','astrograph.read_selected','exec_command','write_stdin')
            and c.get('outcome') in ('ok','failed') for c in calls) and any(c['outcome']=='ok' for c in calls)
        if not tools_ok:
            uncertainty.add('missing or unsupported tool activity')
        identity = row.get('client_sha256') == manifest['client_sha256'] and row.get('source_digest') == manifest['source_digest'] and row.get('argv_matches_freeze') is True
        delivered = exposure(row, manifest)
        if not delivered: uncertainty.add('treatment delivery unverified')
        if not scope or not model or not identity: uncertainty.add('model, client or isolation evidence insufficient')
        if not row.get('launched') or elapsed is None or usage is None: uncertainty.add('incomplete scheduled or primary cost evidence')
        quality['grounded'] = bool(quality['grounded'] and scope and model and identity and tools_ok and type(row.get('process_status')) is int and row['process_status'] == 0 and row.get('timeout') is False)
        attempts.append({**slot, 'launched': row.get('launched') is True, 'quality': quality, 'seconds': elapsed,
                         'tokens': usage['total'] if usage else None, 'usage': usage, 'delivered': delivered, 'process_status':row.get('process_status'), 'timeout':row.get('timeout'),
                         'calls': row.get('calls'), 'searches': row.get('searches'), 'portable': row.get('portable'),
                         'load': row.get('load'), 'load_after': row.get('load_after'), 'graded': grade is not None and isinstance(answer, str)})
    arms = {}
    for arm in ('control', 'candidate'):
        group = [r for r in attempts if r['arm'] == arm]
        successes = sum(r['quality']['grounded'] for r in group)
        report = {'scheduled': len(group), 'launched': sum(r['launched'] for r in group), 'grounded': successes,
                  'failed': sum(r['launched'] and not r['quality']['grounded'] for r in group)}
        for unit in ('tokens', 'seconds'):
            values = [r[unit] for r in group]
            total = sum(values) if all(v is not None for v in values) else None
            report[unit] = {'components': values, 'total': total, 'per_grounded': total / successes if total is not None and successes else None,
                            'denominator':successes,'reason':'incomplete numerator' if total is None else
                            ('zero grounded successes' if not successes else None)}
        report['provider_subsets'] = {k: sum(r['usage'][k] for r in group) if all(r['usage'] is not None and r['usage'].get(k) is not None for r in group) else None for k in ('input', 'output', 'uncached_input', 'cache_read_input', 'cache_write_input', 'reasoning_output')}
        arms[arm] = report
    lost, pairs, raw_pairs = [], [], []
    for pair in range(1, 5):
        a, b = (next(r for r in attempts if r['pair'] == pair and r['arm'] == arm) for arm in ('control', 'candidate'))
        raw_pairs.append({'pair':pair,'control_grounded':a['quality']['grounded'],'candidate_grounded':b['quality']['grounded'],
                          **{k: b[k]-a[k] if a[k] is not None and b[k] is not None else None for k in ('tokens','seconds')}})
        if a['quality']['grounded'] and not b['quality']['grounded'] and b['delivered'] and b.get('graded'):
            lost.append(pair)
        if a['quality']['grounded'] and b['quality']['grounded']:
            pairs.append({'pair': pair, **{k: b[k] - a[k] if a[k] is not None and b[k] is not None else None for k in ('tokens', 'seconds')}})
    deltas = {k: arms['candidate'][k]['per_grounded'] - arms['control'][k]['per_grounded'] if all(arms[a][k]['per_grounded'] is not None for a in arms) else None for k in ('tokens', 'seconds')}
    if any(v is None for v in deltas.values()): uncertainty.add('undefined primary per-success cost')
    return {'decision': decision(lost, list(deltas.values()), uncertainty, all(r['quality']['grounded'] for r in attempts), bool(violations)),
            'uncertainties': sorted(uncertainty), 'violations': violations, 'attempts': attempts, 'arms': arms,
            'lost_control_passes': lost, 'all_attempt_cost_deltas':raw_pairs, 'joint_pass_deltas': pairs, 'primary_deltas': deltas, 'monetary_cost': None}


def controls(rows, grades, manifest):
    # The real arms had no grounded passes. Use the previously graded #292
    # sufficient-view positive as an explicitly synthetic carrier. These
    # modeled costs and outcomes never enter the observed replication result.
    rows = copy.deepcopy(rows)
    sufficient_id = '274db4a0dad9e1b5'
    _, controls_292 = scorer.inputs()
    answer = next(r['answer'] for r in controls_292 if r['id']==sufficient_id)
    positive = scorer.read_json(scorer.CASES/'judgments.json')[sufficient_id]
    grades = {row['blind']:copy.deepcopy(positive) for row in rows}
    for row in rows:
        row['answer']=answer
        is_control=row['arm']=='control'
        row['seconds']=10.0 if is_control else 7.5
        row['usage_observations']=[dict(input_tokens=950 if is_control else 700, cached_input_tokens=0,
                                      cache_write_input_tokens=0, output_tokens=50, reasoning_output_tokens=0)]
        row['normalized_tokens']=native_trial.normalized_tokens(dict(row,client='codex',version=manifest['client']))
    original=calculate(rows,grades,manifest)
    if original['decision']!='replicated-on-second-task':
        return {'scope':'synthetic diagnostics','exercised':False,'reason':'carrier unavailable or incomplete'}
    passing=next(a for a in original['attempts'] if a['arm']=='candidate')
    n = passing['slot']
    changed = copy.deepcopy(rows)
    row = next(r for r in changed if r['slot'] == n)
    votes=copy.deepcopy(grades)
    answer=json.loads(row['answer'])
    for claim in answer['claims']:
        for link in claim['citations']:
            link.update(path='src/vanilla.ts',start=1,end=1)
    row['answer']=json.dumps(answer,ensure_ascii=False)
    votes[row['blind']]['answer_sha256']=hashlib.sha256(row['answer'].encode()).hexdigest()
    
    wrong=calculate(changed,votes,manifest)
    if wrong['decision']!='reject' or passing['pair'] not in wrong['lost_control_passes']:
        raise ValueError('faster wrong-source comparison was accepted')
    all_wrong=copy.deepcopy(changed)
    for candidate in all_wrong:
        if candidate['arm']=='candidate':
            candidate['answer']=row['answer']
            votes[candidate['blind']]['answer_sha256']=votes[row['blind']]['answer_sha256']
    all_lost=calculate(all_wrong,votes,manifest)
    if (all_lost['decision']!='reject' or all_lost['lost_control_passes']!=[1,2,3,4]
        or any(all_lost['arms']['candidate'][k]['per_grounded'] is not None for k in ('tokens','seconds'))):
        raise ValueError('fully observed total quality regression was accepted')
    changed=copy.deepcopy(rows)
    row=next(r for r in changed if r['slot']==n)
    row['presentation']=None
    missing=calculate(changed,grades,manifest)
    if missing['decision']!='inconclusive':
        raise ValueError('missing delivery was accepted')
    changed=copy.deepcopy(rows)
    row=next(r for r in changed if r['slot']==n)
    row['seconds'] += original['arms']['control']['seconds']['total'] + 1
    worse=calculate(changed,grades,manifest)
    if worse['decision']!='reject':
        raise ValueError('worse elapsed cost was accepted')
    return {'scope':'synthetic diagnostics using published #292 sufficient positive, timed costs modeled',
            'exercised':True, 'carrier_decision':original['decision'], 'source_control_id':sufficient_id,
            'modeled_control_tokens':1000,'modeled_control_seconds':10,'slot':n, 'faster_wrong_source':{'decision':wrong['decision'],
            'seconds':wrong['attempts'][n-1]['seconds'],'tokens':wrong['attempts'][n-1]['tokens'],
            'grounded':wrong['attempts'][n-1]['quality']['grounded']},
            'all_candidate_passes_lost':{'decision':all_lost['decision'],'lost_pairs':all_lost['lost_control_passes'],
                 'candidate_tokens_per_grounded':all_lost['arms']['candidate']['tokens']['per_grounded'],
                 'candidate_seconds_per_grounded':all_lost['arms']['candidate']['seconds']['per_grounded']},
            'missing_exposure':missing['decision'],'worse_seconds':worse['decision']}


def replay(root=HERE):
    if hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest()!=MANIFEST_SHA:
        raise ValueError('changed frozen launch manifest')
    def load(name): return json.loads((root / name).read_bytes())
    rows, grades, manifest = load('observations.json'), load('grades.json'), load('manifest.json')
    report = calculate(rows, grades, manifest)
    report['version'] = 1
    report['negative_controls'] = controls(rows, grades, manifest)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=HERE)
    print(json.dumps(replay(parser.parse_args().evidence), indent=2))
