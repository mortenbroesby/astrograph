#!/usr/bin/env python3
"""Prepare, dispatch one approved slot, or replay the ordinary repair pilot."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
sys.path[:0] = [str(BENCHMARKS / name) for name in (
    'workspace-repair/agent-offers', 'complete-request-preflight', 'workspace-repair',
    'frontend-lab/grounded-trace-pairs')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    capture = actions.add_parser('preflight', help='fresh credential-free loopback only')
    for flag in ('scratch', 'workspace-prefix', 'output', 'client', 'catalog', 'astrograph', 'node', 'rg', 'watchfiles'):
        capture.add_argument('--' + flag, type=Path, required=True)
    prepare = actions.add_parser('prepare', help='verify fresh captures and build the private plan')
    for flag in ('pilot', 'preflight', 'client', 'catalog', 'astrograph', 'node', 'rg', 'watchfiles', 'grading-pins'):
        prepare.add_argument('--' + flag, type=Path, required=True)
    freeze = actions.add_parser('freeze', help='make the public freeze from the reviewed private plan')
    for flag in ('pilot', 'approval', 'output'):
        freeze.add_argument('--' + flag, type=Path, required=True)
    for name in ('dispatch', 'replay', 'blind', 'observe-grades'):
        action = actions.add_parser(name)
        action.add_argument('--pilot', type=Path, required=True)
        if name in ('dispatch', 'replay'):
            for flag in ('freeze', 'publication'):
                action.add_argument('--' + flag, type=Path, required=True)
        if name == 'dispatch':
            action.add_argument('--arm', choices=('shell', 'mcp', 'cli', 'jcm'), required=True)
            action.add_argument('--owner-dispatch', type=Path, required=True)
        if name == 'replay':
            action.add_argument('--grades', type=Path)
            action.add_argument('--execution', type=Path)
        if name in ('blind', 'observe-grades'):
            action.add_argument('--output', type=Path, required=True)
        if name == 'observe-grades':
            action.add_argument('--denied-path', type=Path, required=True)
    challenge = actions.add_parser('challenge', help='replay the trusted signature-only negative')
    challenge.add_argument('--evidence', type=Path, required=True)
    challenge.add_argument('--prepare', action='store_true', help='write the fixed counterexample and exit')
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == 'preflight':
        from host_capture import capture_all
        capture_all(args)
        result = {'unscored': True, 'provider_requests': 0, 'reservations': 0}
    elif args.action in ('prepare', 'freeze'):
        from plan import prepare_pilot, freeze_pilot
        result = (prepare_pilot if args.action == 'prepare' else freeze_pilot)(args)
    elif args.action == 'dispatch':
        from collector import dispatch
        result = dispatch(args)
    else:
        from pilot_replay import report, blind, observe_grades, challenge
        result = {'replay': report, 'blind': blind, 'observe-grades': observe_grades,
                  'challenge': challenge}[args.action](args)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError, subprocess.SubprocessError) as error:
        issue = str(error) if type(error) is ValueError and str(error).replace('-', '').replace(' ', '').isalpha() else 'private pilot input'
        print(json.dumps({'passed': False, 'error': issue}), file=sys.stderr)
        sys.exit(1)
