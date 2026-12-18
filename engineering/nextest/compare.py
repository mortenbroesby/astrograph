#!/usr/bin/env python3
"""Compare Cargo and nextest inventories, then run paired warm measurements."""
import argparse
import json
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path


def output(*args):
    return subprocess.check_output(args, text=True)


def check_inventory(cargo, nextest):
    if not cargo or not nextest or cargo != nextest or not any(cargo.values()):
        raise ValueError('empty or mismatched test inventory')


def selected_cases(suite):
    cases = suite['testcases']
    for name, case in cases.items():
        expected = {'status': 'mismatch', 'reason': 'ignored'} if case['ignored'] else {'status': 'matches'}
        if case['filter-match'] != expected:
            raise ValueError(f'Unexpected nextest filter for {name}: {case["filter-match"]}')
    return {name: case['ignored'] for name, case in cases.items()}


def inventory():
    messages = output('cargo', 'test', '--locked', '--no-run', '--message-format=json')
    binaries = [m['executable'] for m in map(json.loads, messages.splitlines())
                if m.get('profile', {}).get('test') and m.get('executable')]
    cargo = {}
    for binary in binaries:
        def names(*args):
            lines = output(binary, '--list', *args).splitlines()
            return {line[:-6] for line in lines if line.endswith(': test')}
        all_names = names()
        ignored = names('--ignored')
        cargo[binary] = {name: name in ignored for name in all_names}
    suites = json.loads(output('cargo', 'nextest', 'list', '--locked', '--message-format=json'))['rust-suites']
    nextest = {suite['binary-path']: selected_cases(suite)
               for suite in suites.values()}
    check_inventory(cargo, nextest)
    print('Matched inventory:', [(Path(k).name, len(v), sum(v.values())) for k, v in sorted(cargo.items())], flush=True)
    return cargo


def controls(inventory_map):
    binary = next(key for key, cases in inventory_map.items() if cases)
    name = next(iter(inventory_map[binary]))
    flipped = dict(inventory_map[binary])
    flipped[name] = not flipped[name]
    for bad in ({}, {**inventory_map, binary: {}}, {**inventory_map, binary: flipped}):
        try:
            check_inventory(inventory_map, bad)
        except ValueError as exc:
            print('Negative inventory control rejected:', exc, flush=True)
        else:
            raise RuntimeError('negative inventory control unexpectedly passed')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'src').mkdir()
        (root / 'Cargo.toml').write_text('[package]\nname="nextest-failure-probe"\nversion="0.1.0"\nedition="2021"\n')
        (root / 'src/lib.rs').write_text('#[test] fn intentional_failure() { panic!("nextest diagnostic 945"); }\n')
        subprocess.run(['cargo', 'generate-lockfile', '--offline'], cwd=root, check=True)
        result = subprocess.run(['cargo', 'nextest', 'run', '--locked', '--no-tests=fail'], cwd=root,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(result.stdout, flush=True)
        print('Intentional failure exit status:', result.returncode, flush=True)
        if result.returncode != 100 or 'intentional_failure' not in result.stdout or 'nextest diagnostic 945' not in result.stdout:
            raise RuntimeError('failure diagnostic control failed')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--threads', type=int, nargs='+', default=[2, 4])
    parser.add_argument('--repetitions', type=int, default=2)
    args = parser.parse_args()
    if len(set(args.threads)) < 2 or min(args.threads) < 1 or args.repetitions < 2 or args.repetitions % 2:
        parser.error('use at least two positive concurrency levels and an even number of at least two repetitions')
    print('revision:', output('git', 'rev-parse', 'HEAD').strip(), flush=True)
    print('host:', platform.platform(), platform.machine(), 'cpus:', os.cpu_count(), flush=True)
    print(output('rustc', '--version'), output('cargo', '--version'), sep='', flush=True)
    version = output('cargo', 'nextest', '--version')
    print(version.strip(), flush=True)
    if not version.startswith('cargo-nextest 0.9.154 '):
        raise SystemExit('Install cargo-nextest 0.9.154 as described in docs/nextest.md')
    found = inventory()
    controls(found)
    for threads in args.threads:
        # ABBA limits order bias; each command includes Cargo's warm startup.
        for route in ['cargo', 'nextest', 'nextest', 'cargo'] * (args.repetitions // 2):
            cmd = (['cargo', 'test', '--locked', '--no-fail-fast', '--', f'--test-threads={threads}'] if route == 'cargo'
                   else ['cargo', 'nextest', 'run', '--locked', '--no-fail-fast', '--no-tests=fail', '-j', str(threads)])
            start = time.monotonic()
            result = subprocess.run(cmd)
            print(f'timing route={route} threads={threads} seconds={time.monotonic()-start:.3f} exit={result.returncode}', flush=True)
            if result.returncode:
                raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
