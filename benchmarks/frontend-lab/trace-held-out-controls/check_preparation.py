"""Challenge a retained preparation without launching clients; restore every mutation."""
import argparse
import json
import shutil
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
    for name in ('launch.json', 'events', 'stderr'):
        artifact = stages[0] / name
        with artifact.open('x') as output:
            output.write('{}')
        try:
            verify('Reservation already used')
            checks.append('Rejected stale stage artifact: '+name)
        finally:
            artifact.unlink()
    tool = stages[0] / 'tools/unexpected'
    with tool.open('x') as output:
        output.write('')
    try:
        verify('Staged tool inventory differs')
        checks.append('Staged tool inventory differs')
    finally:
        tool.unlink()
    candidate = next(stage for stage in stages if roster.trial.read(stage/'plan.json')['frozen_arm']=='candidate')
    wrapper = candidate/'tools/astrograph-codex'
    mode = wrapper.stat().st_mode
    try:
        wrapper.chmod(mode & ~0o111)
        verify('not executable')
        checks.append('Nonexecutable copied wrapper rejected')
    finally:
        wrapper.chmod(mode)
    # Never chmod the measured executable or installed client: challenge private copies.
    for name in ('astrograph-local', 'codex'):
        link = candidate/'tools'/name
        original = link.readlink()
        copied = candidate/('nonexecutable-'+name)
        shutil.copyfile(link.resolve(strict=True), copied)
        copied.chmod(0o600)
        try:
            link.unlink()
            link.symlink_to(copied)
            verify('not executable')
            checks.append('Nonexecutable target rejected: '+name)
        finally:
            link.unlink()
            link.symlink_to(original)
            copied.unlink()
    verify(None)
    # Every drift check, including the temporary reservation control, is restored.
    assert not any((stage/name).exists() for stage in stages for name in
                   ('launch.json','terminal.json','process.json'))
    return dict(preparation_only=True, provider_dispatches=0, baseline_and_restoration_pass=True,
                rejected_mutations=checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('private', 'source', 'binary', 'catalog'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(*(getattr(args, name).resolve(strict=True) for name in
                           ('private', 'source', 'binary', 'catalog'))), indent=2))
