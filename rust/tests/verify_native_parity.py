#!/usr/bin/env python3
"""Compare controller-authenticated native job logs offline.

Example: python3 -B rust/tests/verify_native_parity.py --revision SHA target/replay-review
The directory contains ci.json and job-ID.log files. Authentication is the
controller's responsibility; this command does not authenticate its inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

JOBS = ('rust', 'Native release stdio (aarch64-apple-darwin)',
        'Native release stdio (x86_64-apple-darwin)')
SOURCES = {'left': '// café\r\nneedle left\r\n'.encode(),
           'right': '// 梨\nneedle right\n'.encode()}
TESTS = ('budget_validation_and_bounded_discovery_error', 'byte_offsets_select_the_exact_excerpt',
         'checkout_isolation_and_tied_hit_limits', 'default_cache_and_scan_only',
         'discovery_is_independent_of_project_layout_and_language', 'excerpt_size_boundary_counts_utf8_bytes',
         'incremental_declarations_in_concurrent_worktrees', 'index_writer_interruption_and_disposable_rebuild',
         'killed_server_recovers_after_undelivered_cache_writes', 'long_native_paths_preserve_source_identity',
         'non_utf8_path_reports_partial', 'partial_coverage_preserves_hits_and_recovers',
         'scoped_occurrences_in_divergent_worktrees', 'serialized_result_budget')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare(metadata, logs, revision):
    require(re.fullmatch(r'[0-9a-f]{40}', revision) is not None, 'invalid revision')
    require(metadata.get('headSha') == revision and metadata.get('conclusion') == 'success', 'run revision or conclusion differs')
    hosts = {}
    seen_jobs = set()
    for name in JOBS:
        matches = [job for job in metadata['jobs'] if job['name'] == name]
        require(len(matches) == 1, f'{name}: missing or duplicate job')
        job = matches[0]
        require(job['status'] == 'completed' and job['conclusion'] == 'success', f'{name}: job failed')
        number = job['databaseId']
        require(number not in seen_jobs, f'{name}: duplicate job id')
        seen_jobs.add(number)
        require(number in logs, f'{name}: missing log')
        log = logs[number]
        revisions = re.findall(r'git log -1 --format=%H\r?\n\S+ ([a-f0-9]{40})\r?$', log, re.M)
        require(revisions == [revision], f'{name}: log checkout revision differs')
        images = re.findall(r'^\S+ Image: (\S+)\r?$', log, re.M)
        require(len(images) == 1, f'{name}: missing or duplicate runner image')
        profile = 'debug' if name == 'rust' else 'release'
        if name == 'rust':
            require(images[0].startswith('ubuntu-'), f'{name}: unexpected image')
        else:
            target = name.removeprefix('Native release stdio (').removesuffix(')')
            require(images[0].startswith('macos-') and
                    re.search(r'^\S+ host: ' + re.escape(target) + r'\r?$', log, re.M),
                    f'{name}: wrong native host')
        binary = f'target/{profile}/astrograph'
        build = 'cargo build --locked' + (' --release' if profile == 'release' else '')
        commands = ['cargo fmt --all -- --check', 'cargo clippy --locked --all-targets -- -D warnings',
                    'cargo test --locked', build, f'worktrees.py {binary} -v',
                    f'selected_stdio.py {binary}', f'declaration-trial/run.py {binary}',
                    f'frontend-lab/retrieve.py {binary}', 'Selected-source scenario passed in scan and persistent modes',
                    '"revision": "1f7ac856af8054cdc1fedd9a9d54637fb2415771"']
        if profile == 'release':
            commands.append(f'native_stdio.py {binary}')
        for command in commands:
            require(command in log, f'{name}: missing build or trial evidence {command}')
        skip = None
        for test in TESTS:
            pattern = rf'test_{test} \(__main__\.WorktreeSearchTests\.test_{test}\) \.\.\. ([^\r\n]+)'
            outcomes = re.findall(pattern, log)
            if (test == 'non_utf8_path_reports_partial' and name != 'rust' and
                    outcomes == ["skipped 'requires a filesystem with byte filenames'"]):
                skip = test
                continue
            require(outcomes == ['ok'], f'{name}: missing, duplicate or failed test {test}')
        cases = re.findall(r'case volume=(\w+) distinct=(\w+)', log)
        require(len(cases) == 2 and {root for root, _ in cases} == set(SOURCES) and all(value in ('true', 'false') for _, value in cases), f'{name}: invalid case observations')
        rows = re.findall(r'long-path root=(\w+) sha256=(\S+) offsets=(\d+):(\d+) coverage=(\S+) bytes=(\d+) budget=(\d+)', log)
        require(len(rows) == 2 and {row[0] for row in rows} == set(SOURCES), f'{name}: missing or duplicate checkout')
        sources = {}
        for root, digest, start, end, coverage, size, budget in rows:
            source = SOURCES[root]
            require(digest == hashlib.sha256(source).hexdigest() and (int(start), int(end)) == (0, len(source)), f'{name}: wrong source {root}')
            require(coverage == 'complete' and int(budget) == 1200 and 0 < int(size) <= 1200, f'{name}: invalid coverage or budget {root}')
            sources[root] = {'sha256': digest, 'offsets': [int(start), int(end)], 'coverage': coverage, 'bytes': int(size)}
        hosts[name] = {'job': number, 'case_distinct': dict(cases), 'sources': sources,
                       'skip': skip, 'build_profile': profile, 'image': images[0]}
    for root in SOURCES:
        sizes = [host['sources'][root]['bytes'] for host in hosts.values()]
        require(len(set(sizes)) == 1, f'{root}: serialized sizes differ across hosts: {sizes}')
    return {'revision': revision, 'run': metadata['databaseId'], 'hosts': hosts}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--revision', required=True, help='full exact candidate SHA')
    parser.add_argument('directory', type=Path, help='controller evidence directory')
    args = parser.parse_args()
    try:
        metadata = json.loads((args.directory / 'ci.json').read_text())
        logs = {job['databaseId']: (args.directory / f"job-{job['databaseId']}.log").read_text()
                for job in metadata['jobs'] if job['name'] in JOBS}
        print(json.dumps(compare(metadata, logs, args.revision), indent=2, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f'parity verification failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
