#!/usr/bin/env python3
"""Discover and dispatch the existing benchmark workflows without changing their records."""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent

# (runner, fixed prefix, inputs, output, environment, may launch a client)
SUITES = {
    'historical': {
        'replay': ('measurement_replay.py', (), 'none', 'historical measurement v1', 'Python', False),
        'compare': ('compare_journeys.py', (), 'baseline/candidate native-pilot bundles or controls', 'journey comparison v1', 'Python', False),
    },
    'native': {
        'run': ('native_trial.py', (), 'client question trial (tiny-unit-price or original-integrity-digest)', 'sanitized native session', 'Python and Codex or Copilot CLI', True),
        'replay': ('fresh_native_replay.py', (), 'one or more sanitized native sessions', 'fresh native summary v1', 'Python', False),
    },
    'resources': {
        'run': ('local-index/paired_resources.py', (), 'baseline candidate repository mode and provenance options', 'paired resource report v1', 'Python, binaries and pinned corpus', True),
        'replay': ('local-index/paired_resources.py', ('--replay',), 'paired resource report', 'paired replay summary', 'Python', False),
    },
}


def usage():
    print('Usage: harness.py list | SUITE OPERATION [runner arguments...]')
    print('Use SUITE OPERATION --help for the underlying runner options.')


def main():
    args = sys.argv[1:]
    if args in ([], ['-h'], ['--help']):
        usage()
        return 0
    if args == ['list']:
        usage()
        for suite, operations in SUITES.items():
            for operation, (_, _, inputs, output, environment, live) in operations.items():
                print(f'{suite} {operation}: inputs={inputs}; output={output}; '
                      f'environment={environment}; live-client/process={"yes" if live else "no"}')
        return 0
    if len(args) < 2 or args[0] not in SUITES or args[1] not in SUITES[args[0]]:
        print('Unsupported suite or operation; use list to inspect the catalogue.', file=sys.stderr)
        return 2
    suite, operation, *forward = args
    if (suite, operation) == ('historical', 'replay') and forward in (['-h'], ['--help']):
        print('historical replay: no arguments; regrade pinned historical measurements offline.')
        return 0
    if (suite, operation) == ('historical', 'replay') and forward:
        print('historical replay takes no arguments.', file=sys.stderr)
        return 2
    if (suite, operation) == ('resources', 'replay') and forward in (['-h'], ['--help']):
        print('resources replay: supply one paired resource report path for offline validation.')
        return 0
    runner, prefix, *_ = SUITES[suite][operation]
    os.execv(sys.executable, [sys.executable, '-B', str(HERE / runner), *prefix, *forward])


if __name__ == '__main__':
    sys.exit(main())
