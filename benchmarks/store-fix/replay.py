#!/usr/bin/env python3
"""Replay each frozen cohort without launching providers."""
import argparse
import hashlib
import importlib.util
import json
import math
import pathlib
import re
import subprocess
import tempfile

spec = importlib.util.spec_from_file_location("store_controls", pathlib.Path(__file__).with_name("controls.py"))
controls = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controls)

HERE = pathlib.Path(__file__).resolve().parent
REVISION = '0ea8be27db13019819fc1c0492e5b672dd7b6f4b'
FREEZE = 'e3903a1f494148902b8a0b3007d50fdc68d17792'
SUPPLEMENTAL_FREEZE = '5d652fc07915d255cbcb1149a21d26fefbbc846d'
COHORTS = {
    'collection': (FREEZE, 'gpt-6.2-sol'),
    'supplemental': (SUPPLEMENTAL_FREEZE, 'gpt-6.1-sol'),
}
ARMS = ['native', 'astrograph', 'jcodemunch', 'jcodemunch', 'astrograph', 'native']
SOURCE = 'src/vanilla.ts'
TEST_PATH = re.compile(r'tests/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+[.]test[.][cm]?[jt]sx?')
UPSTREAM_TESTS = {
    'tests/vanilla/basic.test.ts': '9caa6cbf458461eccacf79ecbd51daeddfc61ffd5a4323a06d6c51d5760590d1',
}
USAGE_FIELDS = {'input_tokens', 'cached_input_tokens', 'cache_write_input_tokens',
                'output_tokens', 'reasoning_output_tokens'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_usage(row):
    usage = [e['usage'] for e in row['events'] if e.get('type') == 'turn.completed' and 'usage' in e]
    require(usage == row['usage_observations'] and row['usage'] == (usage[-1] if usage else None),
            'usage differs from observed events')
    all_records = usage + row['usage_observations'] + ([row['usage']] if usage else [])
    for item in all_records:
        require(isinstance(item, dict) and item.keys() <= USAGE_FIELDS
                and {'input_tokens', 'output_tokens'} <= item.keys()
                and all(type(value) is int and value >= 0 for value in item.values()),
                'unsupported or invalid usage counters')
        require(item.get('cached_input_tokens', 0) <= item['input_tokens'], 'cached usage exceeds input usage')
        require(item.get('reasoning_output_tokens', 0) <= item['output_tokens'],
                'reasoning usage exceeds output usage')


def apply_patch(root, patch, changed, allow_tests):
    require(isinstance(patch, str), 'invalid patch text')
    require(isinstance(changed, list) and all(isinstance(path, str) for path in changed), 'invalid changed paths')
    require(len(changed) == len(set(changed)), 'duplicate changed paths')
    require(all(path == SOURCE or (allow_tests and TEST_PATH.fullmatch(path)) for path in changed),
            'patch outside allowed surface')
    if not patch:
        require(not changed, 'changed paths differ from empty patch')
        return
    result = subprocess.run(['git', 'apply', '--numstat', '-z', '-'], cwd=root,
                            input=patch.encode(), capture_output=True, timeout=30)
    require(result.returncode == 0, f'invalid patch: {result.stderr.decode(errors="replace")}')
    paths = []
    for line in result.stdout.split(b'\0')[:-1]:
        fields = line.split(b'\t', 2)
        require(len(fields) == 3 and fields[0].isdigit() and fields[1].isdigit(), 'unsupported patch entry')
        paths.append(fields[2].decode())
    require(paths and sorted(paths) == sorted(changed), 'patch paths differ from declared changed paths')
    applied = subprocess.run(['git', 'apply', '--whitespace=nowarn', '-'], cwd=root,
                             input=patch.encode(), capture_output=True, timeout=30)
    require(applied.returncode == 0, f'patch does not apply: {applied.stderr.decode(errors="replace")}')


def inspect_patch(root, baseline, changed):
    files = {}
    for path in root.rglob('*'):
        require(not path.is_symlink(), 'patch created a symlink')
        if not path.is_dir():
            require(path.is_file() and (path.stat().st_mode & 0o111) == 0, 'patch created an unsafe file')
            files[path.relative_to(root).as_posix()] = path.read_bytes()
    require(SOURCE in files, 'patch removed the store source')
    require(baseline.keys() <= files.keys(), 'patch removed an upstream file')
    actual = {name for name, data in files.items() if baseline.get(name) != data}
    require(actual == set(changed), 'changed paths differ from patched workspace')
    candidate = files.pop(SOURCE)
    return candidate, {path: hashlib.sha256(files[path]).hexdigest() for path in sorted(files)}


def replay_row(row, seed, allow_tests):
    require(row['launch_attempted'] is True, 'missing launch')
    require(type(row['process_status']) is int and type(row['timeout']) is bool, 'invalid process outcome')
    for key in ('wall_seconds', 'setup_seconds'):
        require(type(row[key]) in (float, int) and math.isfinite(row[key]) and row[key] >= 0, f'invalid {key}')
    validate_usage(row)
    with tempfile.TemporaryDirectory(prefix='store-fix-replay-') as tmp:
        root = pathlib.Path(tmp) / 'checkout'
        baseline = {SOURCE: seed}
        if allow_tests:
            baseline.update({path: controls.checked(HERE / 'upstream' / path, digest)
                             for path, digest in UPSTREAM_TESTS.items() if path in row['changed']})
        for path, data in baseline.items():
            fixture = root / path
            fixture.parent.mkdir(parents=True, exist_ok=True)
            fixture.write_bytes(data)
        apply_patch(root, row['patch'], row['changed'], allow_tests)
        candidate, tests = inspect_patch(root, baseline, row['changed'])
        paths = {path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in row['changed']}
        if allow_tests:
            require(row.get('path_proofs') == paths, 'patched bytes differ from original corpus path proofs')

        # The independent grader has only the production file in its workspace.
        grade_root = pathlib.Path(tmp) / 'grade'
        (grade_root / 'src').mkdir(parents=True)
        (grade_root / SOURCE).write_bytes(candidate)
        grade, checks = controls.grade_source(grade_root)
    patch_correct = grade.returncode == 0
    success = patch_correct and row['process_status'] == 0 and not row['timeout']
    require(row['success'] is success, 'claimed success differs from executable grade')
    return dict(slot=row['slot'], arm=row['arm'], grade_exit=grade.returncode, checks=checks,
                grade_stdout=grade.stdout, grade_stderr=grade.stderr, patch_correct=patch_correct,
                success=success, process_status=row['process_status'], timeout=row['timeout'],
                wall_seconds=row['wall_seconds'], setup_seconds=row['setup_seconds'],
                usage=row['usage'], usage_observations=row['usage_observations'], events=row['events'],
                changed=row['changed'], path_proofs=paths, test_sha256=tests)


def validate(data, cohort='collection'):
    freeze, model = COHORTS[cohort]
    require(data['revision'] == REVISION and data['freeze'] == freeze and data['model'] == model,
            'incorrect frozen identity')
    slots = data['slots']
    require(len(slots) == 6 and [r['slot'] for r in slots] == list(range(1, 7))
            and [r['arm'] for r in slots] == ARMS, 'incorrect roster')
    source = controls.checked(HERE / 'vanilla.ts', controls.SOURCE_SHA256)
    controls.checked(HERE / 'grade-store.mjs', controls.GRADER_SHA256)
    guard, replacement = controls.GUARD.encode(), controls.SEED.encode()
    require(source.count(guard) == 1, 'source mutation is ambiguous')
    seed = source.replace(guard, replacement)
    return [replay_row(row, seed, cohort == 'supplemental') for row in slots]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cohort', choices=COHORTS, default='collection')
    cohort = parser.parse_args().cohort
    print(json.dumps(validate(json.loads((HERE / f'{cohort}.json').read_text()), cohort), indent=2))
