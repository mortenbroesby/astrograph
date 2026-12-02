"""Challenge a retained preparation without launching clients; restore every mutation."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import prepare_roster as roster


def run(root, source, binary, catalog):
    command = [sys.executable, '-B', str(roster.HERE / 'prepare_roster.py'), 'verify',
               *map(str, (root, source, binary, catalog))]
    def verify(expected):
        result = subprocess.run(command, capture_output=True, text=True)
        if expected is None:
            if result.returncode:
                raise AssertionError(result.stderr)
        elif result.returncode == 0 or expected not in result.stderr:
            raise AssertionError(f'Expected rejection {expected!r}: {result.stderr}')

    verify(None)
    stages = roster.ordered_stages(root)
    checks = []
    def changed(path, replacement, expected):
        before = path.read_bytes()
        try:
            path.write_bytes(replacement)
            verify(expected)
            checks.append(expected)
        finally:
            path.write_bytes(before)

    plan_path = stages[0] / 'plan.json'
    plan = json.loads(plan_path.read_bytes())
    plan['argv'][-1] += ' extra hint'
    changed(plan_path, json.dumps(plan).encode(), 'Staged invocation differs')
    target = stages[0] / 'corpus/demos/browser-instrument/pattern.ts'
    changed(target, target.read_bytes().replace(b'!on', b' on'), 'stale or different full export')
    private = root / 'roster.json'
    record = json.loads(private.read_bytes())
    record['rows'][0]['question_sha256'] = '0' * 64
    changed(private, json.dumps(record).encode(), 'Private roster differs')
    frozen_path = root / 'prospective-freeze.json'
    frozen = json.loads(frozen_path.read_bytes())
    frozen['dependency_sha256']['benchmarks/frontend-lab/trace-evidence-handoff/trial.py'] = '0' * 64
    changed(frozen_path, json.dumps(frozen).encode(), 'Prospective freeze differs')
    reservation = stages[0] / 'launch.json'
    with reservation.open('x') as output:
        output.write('{}')
    try:
        verify('Reservation already used')
        checks.append('Reservation already used')
    finally:
        reservation.unlink()
    tool = stages[0] / 'tools/unexpected'
    with tool.open('x') as output:
        output.write('')
    try:
        verify('Staged tool inventory differs')
        checks.append('Staged tool inventory differs')
    finally:
        tool.unlink()
    verify(None)
    return dict(preparation_only=True, provider_dispatches=0, baseline_and_restoration_pass=True,
                rejected_mutations=checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('private', 'source', 'binary', 'catalog'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(*(getattr(args, name).resolve(strict=True) for name in
                           ('private', 'source', 'binary', 'catalog'))), indent=2))
