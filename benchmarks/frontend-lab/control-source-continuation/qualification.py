"""Verify the frozen four-slot roster and run unused Ordinary Codex sessions."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'trace-direct-visibility'))
import prepare
from slots import run_slot

FREEZE = HERE / 'qualification-freeze.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root):
    frozen = json.loads(FREEZE.read_bytes())
    roster_path = root / 'roster.json'
    if sha(roster_path) != frozen['roster_sha256']:
        raise ValueError('Private roster differs from the committed freeze')
    roster = json.loads(roster_path.read_bytes())
    binary, catalog = root / 'prototype', Path(roster['catalog'])
    slots = [root / row['stage'] for row in roster['slots']]
    labels_path = HERE.parent / 'trace-held-out-controls/source-labels.json'
    grader = labels_path.with_name('grading.md')
    if (len(set(slots)) != 4 or sha(binary) != frozen['prototype_sha256']
            or sha(catalog) != roster['catalog_sha256'] or sha(labels_path) != roster['labels_sha256']
            or sha(grader) != roster['grading_sha256']):
        raise ValueError('Frozen runtime, source labels or grading inputs differ')
    labels = json.loads(labels_path.read_bytes())['interactions']
    plans = []
    for row, slot in zip(roster['slots'], slots, strict=True):
        plan_path = slot / 'plan.json'
        if sha(plan_path) != row['plan_sha256']:
            raise ValueError('Launch plan differs')
        plan = json.loads(plan_path.read_bytes())
        case = labels[row['interaction']]
        prepare.trial.verify_source(slot / 'corpus', row['variant'], case)
        client = (slot / 'tools/codex').resolve(strict=True)
        if (sha(client) != roster['client_sha256']
                or sha(slot / 'tools/astrograph-codex') != roster['launcher_sha256']
                or (slot / 'tools/astrograph-local').resolve(strict=True) != binary):
            raise ValueError('Staged client, launcher or prototype differs')
        expected = prepare.command('candidate', slot, slots, binary, client, case['question'])
        prefix = 'mcp_servers.astrograph.env={'
        index, = [i for i, arg in enumerate(expected) if arg.startswith(prefix)]
        expected[index] = expected[index].replace(prefix, prefix + 'ASTROGRAPH_CONTROL_SOURCE="1",', 1)
        if expected != plan['argv'] or Path(plan['stage']) != slot:
            raise ValueError('Prototype setting or ordinary launch arguments differ')
        plans.append(plan)
    return plans, catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['verify', 'dispatch'])
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    root = args.private.resolve(strict=True)
    plans, catalog = verify(root)
    if args.action == 'verify':
        print(f'Verified {len(plans)} frozen plans')
        return
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if subprocess.check_output(['git', 'status', '--porcelain']):
        raise ValueError('Dispatch requires the clean reviewed freeze')
    acceptance = json.loads((root / 'freeze-acceptance.json').read_bytes())
    if acceptance != dict(revision=revision, freeze_sha256=sha(FREEZE), independent_review=True, accepted=True):
        raise ValueError('Independent freeze acceptance is missing or stale')
    for plan in plans:
        slot = Path(plan['stage'])
        if (slot / 'terminal.json').exists():
            continue
        result = run_slot(slot, plan, catalog, 300, Path.home() / '.codex/auth.json')
        print(plan['slot'], result, flush=True)


if __name__ == '__main__':
    main()
