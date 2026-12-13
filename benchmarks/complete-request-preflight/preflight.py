#!/usr/bin/env python3
"""Verify a first Codex request before exercising a disposable reservation gate."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from compare import digest, parse, require


VERSION = 1
SLOT = 'complete-request-preflight-1'
PROBES = {'assigned_read': True, 'sibling_denied': True, 'write_denied': True}
SECTIONS = ('input', 'tools', 'envelope')
MATCH_FIELDS = ('launch', 'request', 'permissions_sha256', 'effective_runtime', 'probes')
CAPTURE_FIELDS = {'request_sha256', 'trace_sha256', 'loopback_requests', 'provider_requests', 'inference'}
RUNTIME_FIELDS = {'client_sha256', 'version', 'platform', 'architecture', 'model',
                  'command_sha256', 'environment_sha256', 'transport_sha256'}


def is_digest(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pinned(path, pin):
    raw = path.read_bytes()
    require(is_digest(pin) and sha(raw) == pin, 'pinned evidence digest')
    return parse(raw)


def render(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def write(path, value):
    raw = render(value)
    with path.open('xb') as stream:
        stream.write(raw)
    return sha(raw)


def check_observation(record):
    require(isinstance(record, dict) and record.keys() == set(MATCH_FIELDS) | CAPTURE_FIELDS,
            'observation shape')
    request = record['request']
    require(isinstance(request, dict) and request.keys() == set(SECTIONS)
            and all(is_digest(value) for value in request.values()), 'complete request evidence')
    require(all(is_digest(record[field]) for field in ('permissions_sha256', 'request_sha256', 'trace_sha256')),
            'capture digest')
    require(all(type(record[key]) is int and record[key] == expected
                for key, expected in (('loopback_requests', 1), ('provider_requests', 0), ('inference', 0))),
            'no-inference evidence')
    launch = record['launch']
    require(isinstance(launch, dict) and launch.keys() == {'runtime', 'source', 'budgets', 'treatment'},
            'effective launch evidence')
    runtime, source, budgets = (launch[key] for key in ('runtime', 'source', 'budgets'))
    require(isinstance(runtime, dict) and runtime.keys() == RUNTIME_FIELDS
            and all(is_digest(runtime[k]) for k in RUNTIME_FIELDS if k.endswith('_sha256'))
            and all(isinstance(runtime[k], str) and runtime[k] for k in RUNTIME_FIELDS
                    if not k.endswith('_sha256')), 'effective runtime evidence')
    require(isinstance(source, dict) and source.keys() == {'checkout_revision', 'manifest_sha256', 'sibling_sha256'}
            and all(is_digest(source[k]) for k in ('manifest_sha256', 'sibling_sha256'))
            and isinstance(source['checkout_revision'], str)
            and re.fullmatch('[a-f0-9]{40}', source['checkout_revision']), 'effective source evidence')
    budgets_fields = {'deadline_seconds', 'context_window', 'token_limit', 'money_limit', 'max_loopback_requests'}
    require(isinstance(budgets, dict) and budgets.keys() == budgets_fields
            and all(type(budgets[k]) is int and budgets[k] > 0
                    for k in ('deadline_seconds', 'context_window', 'max_loopback_requests'))
            and all(budgets[k] is None for k in ('token_limit', 'money_limit'))
            and isinstance(launch['treatment'], str) and launch['treatment'], 'effective budget or treatment evidence')
    effective = record['effective_runtime']
    require(isinstance(effective, dict) and effective.keys() == {'context_window', 'fallback_model_metadata'}
            and type(effective['context_window']) is int and effective['context_window'] > 0
            and type(effective['fallback_model_metadata']) is bool, 'resolved context or model metadata evidence')
    require(digest(record['probes']) == digest(PROBES), 'effective sandbox probes')


def freeze(reference, reference_sha, reviewer, review_receipt):
    check_observation(reference)
    require(reference_sha == sha(render(reference)) and reviewer.strip() and review_receipt.strip(),
            'independent review provenance')
    return {'version': VERSION, 'slot': SLOT, 'reviewer': reviewer, 'review_receipt': review_receipt,
            'reference_sha256': reference_sha, 'reference': reference}


def check_freeze(expected):
    require(isinstance(expected, dict) and expected.keys() ==
            {'version', 'slot', 'reviewer', 'review_receipt', 'reference_sha256', 'reference'},
            'freeze shape')
    require(type(expected['version']) is int and expected['version'] == VERSION and expected['slot'] == SLOT
            and all(isinstance(expected[key], str) and expected[key].strip()
                    for key in ('reviewer', 'review_receipt')) and is_digest(expected['reference_sha256']),
            'frozen slot or review')
    check_observation(expected['reference'])
    require(expected['reference_sha256'] == sha(render(expected['reference'])), 'frozen reference digest')


def verdict(expected, evidence, freeze_sha):
    check_freeze(expected)
    require(freeze_sha == sha(render(expected)) and isinstance(evidence, dict) and set(evidence) ==
            {'version', 'slot', 'freeze_sha256', 'observation'}, 'validation evidence shape')
    require(type(evidence['version']) is int and evidence['version'] == VERSION
            and evidence['slot'] == expected['slot'] and evidence['freeze_sha256'] == freeze_sha,
            'validation evidence slot or freeze')
    record = evidence['observation']
    check_observation(record)
    reference = expected['reference']
    require(all(record[key] != reference[key] for key in ('request_sha256', 'trace_sha256')),
            'capture reuses reference')
    mismatches = [f'request.{key}' for key in SECTIONS if record['request'][key] != reference['request'][key]]
    mismatches.extend(f'launch.{key}' for key in ('runtime', 'source', 'budgets', 'treatment')
                      if digest(record['launch'][key]) != digest(reference['launch'][key]))
    if record['permissions_sha256'] != reference['permissions_sha256']:
        mismatches.append('permissions')
    if record['effective_runtime'] != reference['effective_runtime']:
        mismatches.append('effective_runtime')
    return {'version': VERSION, 'slot': expected['slot'], 'freeze_sha256': freeze_sha,
            'evidence_sha256': digest(evidence), 'passed': not mismatches, 'mismatches': mismatches}


def reserve_demo(expected, observation, freeze_sha, current_launch, run, *, ambient_control=False):
    """Recompute evidence at the gate using the observation from this process."""
    evidence = {'version': VERSION, 'slot': SLOT, 'freeze_sha256': freeze_sha, 'observation': observation}
    write(run / 'evidence.json', evidence)
    result = verdict(expected, evidence, freeze_sha)
    if result['passed']:
        require(not ambient_control, 'unexpected ambient control pass')
        require(digest(current_launch()) == digest(observation['launch']), 'launch drift at reservation')
        write(run / 'demo-reservation.json', {'slot': SLOT, 'freeze_sha256': freeze_sha,
                                            'evidence_sha256': result['evidence_sha256'], 'disposable': True})
    return result


def workspace_arg(value):
    workspace = Path(value)
    if workspace != workspace.resolve() or workspace.parent != Path('/private/tmp'):
        raise argparse.ArgumentTypeError('use a canonical, private fixture path directly under /private/tmp')
    return workspace


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    stage = actions.add_parser('stage', help='create a synthetic, isolated checkout and sibling')
    stage.add_argument('workspace', type=workspace_arg)
    for action in ('reference', 'validate'):
        capture = actions.add_parser(action)
        capture.add_argument('workspace', type=workspace_arg)
        capture.add_argument('--client', required=True, type=Path)
    review = actions.add_parser('freeze', help='record independent review of a reference digest')
    review.add_argument('reference', type=Path)
    review.add_argument('--reference-sha256', required=True)
    review.add_argument('--reviewer', required=True)
    review.add_argument('--review-receipt', required=True)
    review.add_argument('--output', type=Path, required=True)
    replay = actions.add_parser('replay', help='recompute a retained verdict without launching a process')
    replay.add_argument('evidence', type=Path)
    for action in (capture, replay):
        action.add_argument('--freeze', type=Path, required=True)
        action.add_argument('--freeze-sha256', required=True)
    capture.add_argument('--ambient-control', action='store_true',
                         help='exercise failure with a synthetic global AGENTS.md instruction')
    args = parser.parse_args(argv)
    os.umask(0o077)

    if args.action == 'freeze':
        reference = read_pinned(args.reference, args.reference_sha256)
        expected = freeze(reference, args.reference_sha256, args.reviewer, args.review_receipt)
        return {'freeze_sha256': write(args.output, expected)}, 0
    if args.action in ('validate', 'replay'):
        expected = read_pinned(args.freeze, args.freeze_sha256)
        check_freeze(expected)
    if args.action == 'replay':
        result = verdict(expected, parse(args.evidence.read_bytes()), args.freeze_sha256)
        return result, 0 if result['passed'] else 1

    from stock import fixture, launch_identity, observe

    if args.action == 'stage':
        return fixture(args.workspace), 0
    client = args.client.resolve(strict=True)
    run = args.workspace / ('ambient-control' if getattr(args, 'ambient_control', False) else args.action)
    if args.action == 'reference':
        return {'reference_sha256': write(run / 'observation.json', observe(client, args.workspace, run))}, 0
    ambient = args.ambient_control
    require(digest(launch_identity(client, args.workspace, run)) == digest(expected['reference']['launch']),
            'launch drift before capture')
    observed = observe(client, args.workspace, run, ambient_control=ambient)
    result = reserve_demo(expected, observed, args.freeze_sha256,
                          lambda: launch_identity(client, args.workspace, run), run,
                          ambient_control=ambient)
    return result, 0 if result['passed'] else 1


if __name__ == '__main__':
    try:
        output, status = main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError, subprocess.SubprocessError) as error:
        # Exceptions from subprocesses and file parsing can expose paths or capture content.
        category = str(error) if type(error) is ValueError and re.fullmatch('[a-zA-Z -]+', str(error)) else 'preflight input'
        print(json.dumps({'passed': False, 'error': category}), file=sys.stderr)
        sys.exit(2)
    print(json.dumps(output, sort_keys=True))
    sys.exit(status)
