"""Read-only receipt replay and frozen qualification STOP check; no dispatch."""
import argparse
import copy
import json
from pathlib import Path

from audit import digest, event_payload, inspect, load, rows, scope_ok
from preflight import coverage, require

HERE = Path(__file__).resolve().parent


def check(private):
    freeze_path = HERE / 'freeze.json'
    freeze = load(freeze_path)
    results = load(HERE / 'results.json')
    plans = load(private / 'preparation.json')['plans']
    require(results['freeze_sha256'] == digest(freeze_path.read_bytes()), 'freeze differs')
    require([dict(task=p['task'], arm=p['arm']) for p in plans] == freeze['preflight_roster'],
            'scheduled roster differs')
    require(len(plans) == len(results['slots']) ==
            results['qualification']['scheduled'] == 6, 'not all six receipts retained')
    require({p.name for p in private.glob('slot-*')} ==
            {f"slot-{p['slot']}" for p in plans}, 'unexpected receipt slots')
    strict = []
    for plan, published in zip(plans, results['slots'], strict=True):
        require(plan['freeze_sha256'] == results['freeze_sha256'], 'plan freeze differs')
        actual = inspect(private, plan, freeze)
        require(actual == {key: published[key] for key in actual}, 'published record differs')
        require(actual['state'] == 'completed' and actual['returncode'] == 0
                and actual['completed_turn'] and actual['trace'] == 'verified payload hashes'
                and all(actual[key] for key in ('launch_matches', 'source_export_verified',
                    'wrapper_scope_verified', 'tool_inventory_verified', 'shell_scope_verified')),
                'receipt qualification audit failed')
        slot = private / f"slot-{plan['slot']}"
        trace, = (slot / 'traces').rglob('trace.jsonl')
        config, = [event_payload(trace, row['payload'], 'event_payload', 'protocol_event')
                   for row in rows(trace)
                   if row['payload'].get('event_type') == 'session_configured']
        unrestricted = copy.deepcopy(config)
        unrestricted['permission_profile']['file_system']['type'] = 'unrestricted'
        extra = copy.deepcopy(config)
        extra['permission_profile']['file_system']['entries'].append(dict(
            path=dict(type='path', path='/unrelated/zsh/bin/zsh'), access='read'))
        require(all(not scope_ok(wrong, Path(plan['stage']) / 'corpus', plan, slot)
                    for wrong in (unrestricted, extra)), 'scope negative control accepted')
        passed = coverage((private / f"slot-{plan['slot']}" / 'answer').read_text(),
                          freeze['tasks'][plan['task']]['facts'])
        require(passed == published['strict_grounded'], 'strict grade differs')
        strict.append(passed)
    qualification = results['qualification']
    require(sum(strict) == qualification['strict_grounded'] == 0, 'STOP condition differs')
    require(qualification['completed'] == 6 and
            qualification['cost_comparison_dispatched'] is False, 'stop record differs')
    return dict(decision='STOP', criterion=2, receipts_replayed=len(plans),
                matching_verified_records=len(results['slots']), strict_grounded=sum(strict),
                in_memory_negative_controls_rejected=2 * len(plans),
                semantic_grounded_reported=qualification['semantic_grounded'],
                freeze_sha256=results['freeze_sha256'],
                results_sha256=digest((HERE / 'results.json').read_bytes()),
                reason=qualification['stop_reason'],
                activated_followup_stages=[],
                not_measured=qualification['not_measured'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.private.resolve()), indent=2, sort_keys=True))
