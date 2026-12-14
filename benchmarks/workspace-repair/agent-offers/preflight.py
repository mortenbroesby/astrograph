#!/usr/bin/env python3
"""Capture or replay the four unscored workspace repair offers."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
sys.path[:0] = [str(BENCHMARKS / name) for name in (
    'complete-request-preflight', 'workspace-repair', 'frontend-lab/grounded-trace-pairs')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    capture = actions.add_parser('capture')
    capture.add_argument('--native', action='store_true')
    for flag in ('scratch', 'workspace-prefix', 'output', 'client', 'catalog', 'astrograph', 'node', 'rg', 'watchfiles'):
        capture.add_argument('--' + flag, type=Path, required=True)
    for name in ('review', 'freeze', 'replay'):
        action = actions.add_parser(name)
        action.add_argument('--native', action='store_true')
        action.add_argument('--evidence-dir', type=Path, required=True)
        action.add_argument('--catalog', type=Path, required=True)
        if name == 'freeze':
            action.add_argument('--review-sha256', required=True)
            action.add_argument('--reviewer', required=True)
            action.add_argument('--review-receipt', required=True)
            action.add_argument('--output', type=Path, required=True)
        if name == 'replay':
            action.add_argument('--freeze', type=Path, required=True)
            action.add_argument('--freeze-sha256', required=True)
            action.add_argument('--evidence-sha256', required=True)
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == 'capture':
        from host_capture import capture_all
        capture_all(args)
        result = {'captured': True, 'provider_requests': 0, 'inference': 0, 'scored_reservations': 0}
    else:
        from offers_replay import run
        result = run(args)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError, subprocess.SubprocessError) as error:
        # Keep private inputs and command arguments out of diagnostics.
        issue = str(error) if type(error) is ValueError and str(error).replace('-', '').replace(' ', '').isalpha() else 'private preflight input'
        print(json.dumps({'passed': False, 'error': issue}), file=sys.stderr)
        sys.exit(1)
