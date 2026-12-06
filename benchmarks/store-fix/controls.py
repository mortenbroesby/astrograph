#!/usr/bin/env python3
"""Run independent SameValue controls in disposable workspaces."""
import hashlib
import os
import pathlib
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SOURCE_SHA256 = '396aea7a580862e283f533afc74b26e0f2a9899a1e666c8b1d494aeebe20e7bc'
# Original independent grader: d3ae6c6079906c154150362f0a39896692fd83f2966a5f5423bbdd588679e21c
GRADER_SHA256 = 'f326299f9d6b7333179c813513486961de8a891b8f033cb045d666d3499a644e'
GUARD = 'if (!Object.is(nextState, state))'
SEED = 'if (nextState !== state)'
PARTIAL = 'if (nextState !== state && !(Number.isNaN(nextState) && Number.isNaN(state)))'
ALTERNATE = 'if (!(nextState === state ? (nextState !== 0 || 1 / nextState === 1 / state) : (Number.isNaN(nextState) && Number.isNaN(state))))'
CHECKS = (
    'repeated NaN is a no-op',
    '+0 to -0',
    '-0 to +0',
    'ordinary values and unsubscribe',
    'object merge and explicit replace',
)


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected bytes: {path}')
    return data


def grade_checks(result):
    if result.returncode == 2 and result.stderr.startswith('REFUSED unrecognized store source'):
        raise ValueError(result.stderr.strip())
    passed = [line.removeprefix('PASS ') for line in result.stdout.splitlines()
              if line.startswith('PASS ')]
    failed = [line.removeprefix('FAIL ') for line in result.stderr.splitlines()
              if line.startswith('FAIL ')]
    if sorted(passed + failed) != sorted(CHECKS) or result.returncode != int(bool(failed)):
        raise ValueError(f'Grader did not execute all five checks (exit {result.returncode}):\n'
                         f'{result.stdout}{result.stderr}')
    return {name: name in passed for name in CHECKS}


def grade_source(root):
    env = {key: value for key, value in os.environ.items() if not key.startswith('NODE_')}
    result = subprocess.run(
        ['node', str(HERE / 'grade-store.mjs'), str(root)],
        cwd=root, env=env, text=True, capture_output=True, timeout=30, check=False)
    return result, grade_checks(result)


def run_controls():
    source = checked(HERE / 'vanilla.ts', SOURCE_SHA256).decode('utf-8')
    checked(HERE / 'grade-store.mjs', GRADER_SHA256)
    if source.count(GUARD) != 1:
        raise ValueError('Expected exactly one upstream guard')
    results = {}
    with tempfile.TemporaryDirectory(prefix='store-fix-controls-') as tmp:
        for name, guard in [('upstream', GUARD), ('seed', SEED),
                            ('partial', PARTIAL), ('alternate', ALTERNATE)]:
            root = pathlib.Path(tmp) / name
            (root / 'src').mkdir(parents=True)
            (root / 'src/vanilla.ts').write_text(source.replace(GUARD, guard), encoding='utf-8')
            results[name], _ = grade_source(root)
    return results


if __name__ == '__main__':
    results = run_controls()
    for name, result in results.items():
        print(f'{name}: exit {result.returncode}')
        print(result.stdout, end='')
        print(result.stderr, end='')
    expected = {'upstream': 0, 'seed': 1, 'partial': 1, 'alternate': 0}
    raise SystemExit(0 if all(results[k].returncode == v for k, v in expected.items()) else 1)
