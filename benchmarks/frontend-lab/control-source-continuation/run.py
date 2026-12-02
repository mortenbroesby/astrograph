"""Verify the frozen ordinary-Codex plan and dispatch at most one reserved slot."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
CASES = [(control, version) for control in ('browser-instrument', 'lunar-lander')
         for version in ('original', 'edited')]


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(args):
    frozen = read(args.freeze)
    private = args.private.resolve(strict=True)
    require(private.parent == Path('/private/tmp') and not private.stat().st_mode & 0o077,
            'Expected the private trial directory')
    require(sha(args.freeze) == args.freeze_sha256, 'Independent freeze differs')
    for name in ('run.py', 'score.py', 'test_score.py'):
        require(sha(HERE / name) == frozen['files'][name], 'Trial code differs from freeze')
    manifest = private / 'preparation.json'
    require(sha(manifest) == frozen['preparation_sha256'], 'Preparation differs from freeze')
    record = read(manifest)
    baseline = args.baseline.resolve(strict=True)
    helpers = baseline / 'benchmarks/frontend-lab/trace-held-out-controls'
    require(subprocess.check_output(['git', '-C', baseline, 'rev-parse', 'HEAD'],
                                    text=True).strip() == record['scorer'], 'Scorer revision differs')
    require(not subprocess.check_output(['git', '-C', baseline, 'status', '--porcelain',
                                         '--untracked-files=all', '--', 'benchmarks', 'bin']),
            'Baseline helpers are modified')
    sys.path.insert(0, str(helpers))
    import prepare_roster
    from slots import run_slot
    binary = Path(record['adapter']).resolve(strict=True)
    client = Path(shutil.which('codex')).resolve(strict=True)
    require(sha(binary) == record['adapter_sha256'] and os.access(binary, os.X_OK)
            and sha(client) == record['client_sha256'] and os.access(client, os.X_OK)
            and sha(args.catalog) == record['catalog_sha256'], 'Runtime inputs differ')
    require((record['full_tool_offer_sha256'], record['available_schema_sha256']) ==
            (frozen['full_tool_offer_sha256'], frozen['available_schema_sha256']), 'Tool offer differs')
    labels = read(helpers / 'source-labels.json')['interactions']
    rows = record['rows']
    require([(r['control'], r['variant']) for r in rows] == CASES, 'Incomplete trial')
    names = [r['stage'] for r in rows]
    require(len(set(names)) == 4 and all(re.fullmatch(r'[0-9a-f]{32}', n) for n in names),
            'Expected four distinct opaque stages')
    stages = [private / name for name in names]
    plans = []
    for index, (row, stage) in enumerate(zip(rows, stages, strict=True), 1):
        case, version = labels[row['control']], row['variant']
        require(stage.resolve(strict=True) == stage and not (stage/'corpus').is_symlink()
                and sha(stage/'plan.json') == row['plan_sha256'], 'Stage or plan differs')
        plan = read(stage/'plan.json')
        require(plan['slot'] == row['slot'] == index and plan['stage'] == str(stage)
                and plan['arm'] == 'mcp' and plan['frozen_arm'] == 'candidate'
                and plan['interaction'] == row['control'] and plan['variant'] == version
                and plan['source_pin'] == case['source_pins'][version]
                and plan['argv'] == prepare_roster.prepare.command(
                    'candidate', stage, stages, binary, client, case['question']),
                'Question, source or stock command differs')
        prepare_roster.trial.verify_source(stage/'corpus', version, case)
        tools = stage/'tools'
        wrapper = tools/'astrograph-codex'
        require(not tools.is_symlink() and not wrapper.is_symlink() and os.access(wrapper, os.X_OK)
                and {p.name for p in tools.iterdir()} == {'astrograph-codex', 'astrograph-local', 'codex'}
                and sha(wrapper) == record['wrapper_sha256']
                and (tools/'astrograph-local').resolve(strict=True) == binary
                and (tools/'codex').resolve(strict=True) == client, 'Staged tool inventory differs')
        plans.append(plan)
    return stages, plans, record, run_slot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('verify', 'run'))
    parser.add_argument('private', type=Path)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--catalog', required=True, type=Path)
    parser.add_argument('--freeze', required=True, type=Path)
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--slot', type=int, choices=range(1, 5))
    parser.add_argument('--auth-file', type=Path)
    args = parser.parse_args()
    stages, plans, record, run_slot = verify(args)
    if args.action == 'verify':
        print(json.dumps({'verified_plans': len(plans), 'dispatches': 0}))
        return
    require(args.slot and args.auth_file, 'Specify one slot and the configured client credential file')
    index = args.slot - 1
    stage = stages[index]
    for name in ('launch.json', 'terminal.json', 'process.json', 'client-config', 'traces', 'events', 'stderr'):
        require(not os.path.lexists(stage/name), 'Reservation already used or contains prior evidence')
    print(run_slot(stage, plans[index], args.catalog, record['deadline_seconds'], args.auth_file))


if __name__ == '__main__':
    main()
