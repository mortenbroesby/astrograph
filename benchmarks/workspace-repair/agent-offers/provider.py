#!/usr/bin/env python3
"""Compare the stopped provider request and credential-free workspace offers."""
import argparse
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
sys.path[:0] = [str(BENCHMARKS / name) for name in (
    'complete-request-preflight', 'workspace-repair', 'workspace-repair/pilot', 'frontend-lab/grounded-trace-pairs')]

from compare import TURN_METADATA, UUID, digest, fingerprints, normalize, parse, require
import controls
import host_capture as host
import plan
import stock
import verify_stop
from observation import event_payload

PASSTHROUGH = verify_stop.PASSTHROUGH
MESSAGE_KINDS = verify_stop.MESSAGE_KINDS
BUNDLE = plan.PRIVATE / 'workspace-provider-envelope'
NEGATIVE = BUNDLE.with_name(BUNDLE.name + '-negative')
VERSION = 1
ABSENT = object()


def compare_envelope(request, expected, started, ended, home, workspace, revision,
                     expected_started=None, expected_ended=None, expected_home=None):
    """Check all additional provider fields and the entire remaining envelope."""
    normalized = normalize(request, started, ended, home)
    baseline = normalize(expected, started if expected_started is None else expected_started,
                         ended if expected_ended is None else expected_ended,
                         home if expected_home is None else expected_home)
    return check_fields(normalized, baseline, request['client_metadata']['turn_id'],
                        started, ended, workspace, revision, diagnostic=False)


def check_fields(observed, baseline, turn_id, started, ended, workspace, revision, *, diagnostic):
    metadata = observed['client_metadata']
    unknown = []
    attribution = metadata.pop('mcp_attribution', ABSENT)
    if attribution is ABSENT:
        require(diagnostic, 'missing attribution')
        unknown.append('mcp_attribution')
    else:
        require(isinstance(attribution, str) and parse(attribution) == {'status': 'none'}, 'attribution')
    workspaces = metadata[TURN_METADATA].pop('workspaces', ABSENT)
    if workspaces is ABSENT:
        require(diagnostic, 'missing workspace')
        unknown.append('workspaces')
    else:
        require(digest(workspaces) == digest({
            workspace: {'latest_git_commit_hash': revision, 'has_changes': True}}), 'workspace')
    frames = observed['input'][1:]
    require(len(frames) == len(MESSAGE_KINDS), 'message metadata roster')
    annotations = 0
    for index, (frame, (role, kinds)) in enumerate(zip(frames, MESSAGE_KINDS, strict=True)):
        require(frame['type'] == 'message' and frame['role'] == role, 'message metadata role')
        added = frame.pop(PASSTHROUGH, ABSENT)
        if added is ABSENT:
            require(diagnostic, 'missing message metadata')
            continue
        require(isinstance(added, dict) and added.get('content_item_kinds') == kinds, 'message metadata kinds')
        if index == 0:
            require(set(added) == {'content_item_kinds'}, 'base instruction metadata')
        else:
            timestamp = added.get('create_time')
            require(set(added) == {'content_item_kinds', 'turn_id', 'create_time'}
                    and added['turn_id'] == turn_id and type(timestamp) is float
                    and math.isfinite(timestamp) and started <= timestamp * 1000 <= ended,
                    'message turn metadata')
        annotations += 1
    if annotations < len(MESSAGE_KINDS):
        unknown.append('message_annotations')
    require(digest(observed) == digest(baseline), 'request drift')
    return {'attribution': 'none' if attribution is not ABSENT else None,
            'workspace_matches': True if workspaces is not ABSENT else None, 'message_annotations': annotations,
            'unknown': unknown, 'remaining_envelope_matches': True}


def check_runtime(request, first, config, turn, warnings, slot, provider_id):
    session, turn_id = request['prompt_cache_key'], request['client_metadata']['turn_id']
    require(request['model'] == first['model'] == config['model'] == stock.MODEL
            and request['reasoning']['effort'] == 'low' and first['provider_name'] == 'OpenAI'
            and config['model_provider_id'] == provider_id
            and config['session_id'] == config['thread_id'] == first['thread_id'] == session
            and first['codex_turn_id'] == turn['turn_id'] == turn['root_turn_id'] == turn_id,
            'provider runtime')
    context = turn['model_context_window']
    require(type(context) is int and context == slot['preflight']['context_window'] == plan.BUDGET['effective_context']
            and not any('Defaulting to fallback metadata' in item.get('message', '') for item in warnings),
            'effective model budget')
    permissions = {key: value for key, value in config.items() if key not in ('session_id', 'thread_id')}
    permissions['model_provider_id'] = stock.PROVIDER
    require(digest(permissions) == slot['preflight']['permissions_sha256'], 'effective permissions')


def trace_request(bundle, events, slot, provider_id):
    first, = [event for event in events if event['type'] == 'inference_started']
    check_no_inference(events)
    request = event_payload(bundle, first, 'request_payload', 'inference_request')

    def protocol(kind):
        return [event_payload(bundle, event, 'event_payload', 'protocol_event')
                for event in events if event.get('event_type') == kind]

    config, = protocol('session_configured')
    turn, = protocol('turn_started')
    check_runtime(request, first, config, turn, protocol('warning'), slot, provider_id)
    return first, request


def check_no_inference(events):
    require(not any(event['type'].startswith('tool_call_') or event['type'] == 'inference_completed'
                    for event in events), 'inference or tool completion')


def check_terminal_error(bundle, events, first):
    failed, = [event for event in events if event['type'] == 'inference_failed']
    error, = [event for event in events if event.get('event_type') == 'error']
    completion, = [event for event in events if event.get('event_type') == 'turn_complete']
    message = event_payload(bundle, error, 'event_payload', 'protocol_event')
    ended = event_payload(bundle, completion, 'event_payload', 'protocol_event')
    require(events.index(first) < events.index(failed) < events.index(error) < events.index(completion)
            and failed['inference_call_id'] == first['inference_call_id']
            and failed['partial_response_payload'] is None and failed['upstream_request_id'] is None
            and isinstance(failed['error'], str) and message['type'] == 'error'
            and message['message'] == failed['error'] and message['codex_error_info'] == 'other'
            and ended['type'] == 'task_complete' and ended['last_agent_message'] is None
            and ended['error'] == {'message': message['message'], 'codex_error_info': 'other'}
            and ended['turn_id'] == ended['root_turn_id'] == first['codex_turn_id'],
            'terminal loopback error evidence')


def transport_match(request, wire):
    require(digest(request) == digest(wire), 'native and wire request mismatch')


def retained(frozen, workspace_override=None):
    verified = verify_stop.verify()
    slot = frozen['slots']['shell']
    desc = slot['descriptor']
    directory = plan.PILOT / 'slot-1'
    bundle = directory / 'trace'
    events = read_events(bundle)
    _, request = trace_request(bundle, events, slot, 'openai')
    started = plan.read(directory / 'reservation.json')['started_ms']
    ended = plan.read(directory / 'terminal.json')['ended_ms']
    reference = baseline(frozen, 'shell')
    comparison = compare_envelope(request, reference, started, ended, desc['home'],
                                  desc['workspace'] if workspace_override is None else workspace_override,
                                  desc['before']['revision'], desc['started_ms'], desc['ended_ms'])
    return verified | {'validated_provider_metadata': comparison}


def baseline(frozen, arm):
    slot = frozen['slots'][arm]
    desc = slot['descriptor']
    raw = plan.read(Path(frozen['preflight_path']) / arm / 'wire-0.json')
    require(fingerprints(raw, desc['started_ms'], desc['ended_ms'], desc['home']) == slot['preflight']['request'],
            'frozen preflight request')
    return raw


def read_trace(bundle):
    trace = bundle / 'trace.jsonl'
    require(trace.is_file() and not trace.is_symlink() and not bundle.is_symlink(), 'native trace file')
    return [parse(line) for line in trace.read_bytes().splitlines()]


def read_events(bundle):
    return [row['payload'] for row in read_trace(bundle)]


def capture_identity(bundle, rows, request, started, ended):
    manifest = plan.read(bundle / 'manifest.json')
    root, = [row for row in rows if row['payload']['type'] == 'rollout_started']
    requests = [row for row in rows if row['payload']['type'] == 'inference_started']
    require(requests, 'missing native requests')
    session = request['prompt_cache_key']
    turn = request['client_metadata']['turn_id']
    calls = [row['payload']['inference_call_id'] for row in requests]
    trace = manifest['trace_id']
    times = (started, manifest['started_at_unix_ms'], root['wall_time_unix_ms'],
             *(row['wall_time_unix_ms'] for row in requests), ended)
    require(all(type(value) is int for value in times) and times == tuple(sorted(times)),
            'native trace chronology')
    identities = (session, turn, trace, *calls)
    require(all(isinstance(value, str) and re.fullmatch(UUID, value) for value in identities)
            and len(set(identities)) == len(identities) and type(manifest['schema_version']) is int
            and manifest['schema_version'] == 1 and manifest['raw_event_log'] == 'trace.jsonl'
            and manifest['payloads_dir'] == 'payloads' and manifest['root_thread_id'] == session
            and root['payload']['trace_id'] == trace and root['payload']['root_thread_id'] == session
            and root['rollout_id'] == manifest['rollout_id']
            and all(row['rollout_id'] == manifest['rollout_id'] and row['thread_id'] == row['payload']['thread_id'] == session
                    and row['codex_turn_id'] == row['payload']['codex_turn_id'] == turn for row in requests),
            'native trace identity')
    return {'ids': identities, 'started': started, 'ended': ended}


def reference_identities(frozen):
    preflight = Path(frozen['preflight_path'])
    historical = plan.PILOT / 'slot-1'
    attempts = [(preflight / arm, plan.read(preflight / arm / 'capture.json')) for arm in host.NAMES]
    attempts.append((historical, {
        'started_ms': plan.read(historical / 'reservation.json')['started_ms'],
        'ended_ms': plan.read(historical / 'terminal.json')['ended_ms'],
    }))
    identities = []
    for directory, window in attempts:
        bundle = directory / 'trace'
        rows = read_trace(bundle)
        first = next(row['payload'] for row in rows if row['payload']['type'] == 'inference_started')
        request = event_payload(bundle, first, 'request_payload', 'inference_request')
        identities.append(capture_identity(bundle, rows, request, window['started_ms'], window['ended_ms']))
    return identities


def check_freshness(captures, earlier):
    seen = {value for identity in earlier for value in identity['ids']}
    previous_end = max(identity['ended'] for identity in earlier)
    for identity in captures:
        incoming = set(identity['ids'])
        require(not incoming & seen, 'reused native capture identity')
        seen.update(incoming)
        require(identity['started'] > previous_end and identity['ended'] >= identity['started'],
                'out of order or stale arm capture')
        previous_end = identity['ended']


def diagnostic_transport(port):
    command = stock.transport(port)
    require(command[-1].endswith('}') and command[-1].count('name="Localtest"') == 1, 'provider transport option')
    command[-1] = command[-1].replace('name="Localtest"', 'name="OpenAI"', 1)[:-1] + ',supports_websockets=true}'
    return command


class TerminalProbe(stock.FirstRequest):
    def remember(self):
        websocket = self.headers.get('Upgrade', '').lower() == 'websocket'
        valid = (self.path == stock.ROUTE and self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'
                 and 'Authorization' not in self.headers and 'X-Api-Key' not in self.headers
                 and ((self.command == 'GET' and websocket) or (self.command == 'POST' and not websocket)))
        self.server.arrivals.append({'method': self.command, 'websocket': websocket, 'valid': valid})

    def do_GET(self):
        self.remember()
        self.send_response(400)
        self.send_header('Content-Length', '0')
        self.end_headers()

    do_HEAD = do_GET

    def do_POST(self):
        self.remember()
        super().do_POST()

    def send_error(self, code, message=None, explain=None):
        self.server.arrivals.append({'method': 'unexpected', 'websocket': False, 'valid': False})
        super().send_error(code, message, explain)


def capture_arm(arm, slot, inputs, output):
    # plan_stage performs the same clean staging and adapter confinement checks
    # as the pinned pilot. The live dispatch and auth helpers are never called.
    from collector import plan_stage

    output.mkdir(mode=0o700)
    _, current = controls.fixture()
    captured = {'arm': arm, 'failure': None}
    with ExitStack() as stage:
        try:
            trial, command, env, _ = plan_stage(stage, slot['descriptor'], arm, current, inputs, {})
            require(not list(trial.home.iterdir()) and env['HOME'] == env['CODEX_HOME'] == str(trial.home),
                    'empty disposable client home')
            # This is model endpoint confinement, not whole-client network
            # confinement. A second Seatbelt layer would block the adapters.
            with stock.LoopbackServer(('127.0.0.1', 0), TerminalProbe) as server:
                server.arrivals, server.requests, server.posts = [], [], 0
                transport = diagnostic_transport(server.server_port)
                argv = command[:-1] + transport + command[-1:]
                captured |= {'started_ms': time.time_ns() // 1_000_000, 'port': server.server_port,
                             'argv_sha256': digest(argv), 'env_sha256': digest(env),
                             'before': host.snapshot(trial, current)}
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    status, _, _ = stock.run_process(argv, trial.root, env)
                    captured['exit'] = status
                except ValueError as error:
                    if str(error) != 'client deadline':
                        raise
                    captured['failure'] = 'client deadline'
                finally:
                    server.shutdown()
                    thread.join()
                    captured |= {'ended_ms': time.time_ns() // 1_000_000, 'arrivals': server.arrivals,
                                 'wire_ids': [item[1] for item in server.requests]}
                    for index, (raw, _) in enumerate(server.requests):
                        (output / f'wire-{index}.json').write_bytes(raw)
            traces = list((trial.run / 'trace').glob('trace-*/trace.jsonl'))
            require(len(traces) <= 1, 'multiple native traces')
            if traces:
                source = traces[0].parent
                require(not source.is_symlink() and not any(path.is_symlink() for path in source.rglob('*')),
                        'linked native trace')
                shutil.copytree(source, output / 'trace')
            captured['after'] = host.snapshot(trial, current)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError, subprocess.SubprocessError) as error:
            captured['failure'] = category(error)
    host.write_json(output / 'capture.json', captured)


def category(error):
    reason = str(error)
    return reason if type(error) is ValueError and reason.replace('-', '').replace(' ', '').isalpha() else 'invalid evidence'


def arm_report(directory, frozen, arm):
    record = plan.read(directory / 'capture.json')
    slot = frozen['slots'][arm]
    desc = slot['descriptor']
    require(record['arm'] == arm, 'wrong arm')
    result = {'arm': arm, 'capture_failure': record['failure'], 'observation': 'no launch receipt',
              'provider_metadata': None,
              'live_parity': 'unverified', 'scoring': 'blocked'}
    if 'port' not in record:
        require(record['failure'], 'missing launch receipt')
        return result, None
    result['loopback_requests'] = record['arrivals']
    port = record['port']
    require(type(port) is int and 0 < port < 65536, 'local port')
    command = desc['command']
    require(record['argv_sha256'] == digest(command[:-1] + diagnostic_transport(port) + command[-1:])
            and record['env_sha256'] == desc['environment_sha256'], 'launch descriptor drift')
    require(record['before'] == record['after'] == desc['before'], 'assigned source changed')
    require(all(item['valid'] is True for item in record['arrivals']), 'unexpected loopback request')
    posts = [item for item in record['arrivals'] if item['method'] == 'POST']
    require(len(record['wire_ids']) == len(posts) <= 1
            and (not posts or record['arrivals'][-1] == posts[0]), 'wire post count or sequence')
    bundle = directory / 'trace'
    if not bundle.is_dir():
        result['observation'] = 'no native request'
        return result, None
    traces = read_trace(bundle)
    events = [row['payload'] for row in traces]
    check_no_inference(events)
    requests = [item for item in events if item['type'] == 'inference_started']
    if not requests or not posts:
        result['observation'] = 'no matched native and wire request'
        return result, None
    require(len(requests) == 1 and (record.get('exit') == 1 or record['failure'] == 'client deadline'),
            'terminal loopback boundary')
    first, request = trace_request(bundle, events, slot, stock.PROVIDER)
    if record.get('exit') == 1:
        check_terminal_error(bundle, events, first)
    require([first['inference_call_id']] == record['wire_ids'], 'wire request identity')
    wire_path = directory / 'wire-0.json'
    transport_match(request, plan.read(wire_path))
    normalized = normalize(request, record['started_ms'], record['ended_ms'], desc['home'])
    request_sha = digest(normalized)
    expected = normalize(baseline(frozen, arm), desc['started_ms'], desc['ended_ms'], desc['home'])
    result['local_metadata'] = check_fields(normalized, expected, request['client_metadata']['turn_id'],
                                            record['started_ms'], record['ended_ms'], desc['workspace'],
                                            desc['before']['revision'], diagnostic=True)
    result |= {'observation': 'native request matches loopback', 'terminal_error_verified': record.get('exit') == 1,
               'normalized_request_sha256': request_sha, 'wire_sha256': stock.file_digest(wire_path),
               'trace_sha256': stock.file_digest(bundle / 'trace.jsonl')}
    identity = capture_identity(bundle, traces, request, record['started_ms'], record['ended_ms'])
    return result, identity


def files(directory):
    require(directory.is_dir() and not directory.is_symlink(), 'private evidence directory')
    rows = {}
    for path in sorted(directory.rglob('*')):
        require(not path.is_symlink(), 'linked evidence')
        if path.is_file() and path != directory / 'bundle.json':
            rows[path.relative_to(directory).as_posix()] = stock.file_digest(path)
    return rows


def capture(directory, frozen):
    require(platform.system() == 'Darwin', 'macOS stock capture')
    historical = retained(frozen)
    inputs = plan.live_pins(frozen['paths'], frozen['pins'])
    directory.mkdir(mode=0o700)
    for arm in host.ARMS:
        capture_arm(arm, frozen['slots'][arm], inputs, directory / arm)
    host.write_json(directory / 'bundle.json', {'version': VERSION, 'arms': list(host.ARMS), 'files': files(directory)})
    return replay(directory, frozen, historical)


def replay(directory, frozen, historical=None):
    if directory == NEGATIVE:
        challenge = plan.read(directory / 'challenge.json')
        require(challenge == challenge_record(frozen), 'wrong-checkout challenge identity')
        return retained(frozen, challenge['different_workspace'])
    if historical is None:
        historical = retained(frozen)
    manifest = plan.read(directory / 'bundle.json')
    require(digest(manifest) == digest({'version': VERSION, 'arms': list(host.ARMS), 'files': files(directory)}),
            'capture bundle changed')
    rows, identities = [], []
    for arm in host.ARMS:
        try:
            row, identity = arm_report(directory / arm, frozen, arm)
            if identity is not None:
                identities.append(identity)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError) as error:
            row = {'arm': arm, 'observation': 'capture rejected', 'capture_failure': category(error),
                   'live_parity': 'unverified', 'provider_metadata': None, 'scoring': 'blocked'}
        if arm == 'shell':
            row['provider_metadata'] = historical['validated_provider_metadata']
        rows.append(row)
    check_freshness(identities, reference_identities(frozen))
    return {'version': VERSION, 'historical': historical, 'arms': rows,
            'bundle_sha256': digest(manifest), 'model_transport': 'assigned loopback endpoint',
            'whole_client_network_isolation': 'not established',
            'receipts_verified': all(row['observation'] == 'native request matches loopback' for row in rows),
            'provider_requests': 0, 'inferences': 0, 'scored_reservations': 0, 'live_scoring': 'blocked'}


def challenge_record(frozen):
    desc = frozen['slots']['shell']['descriptor']
    return {'version': VERSION, 'different_workspace': desc['workspace'] + '-different-checkout',
            'same_revision': desc['before']['revision'], 'same_source_sha256': digest(desc['before']['files']),
            'retained_first_request_sha256': verify_stop.FIRST_SHA}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('capture', 'replay', 'challenge'))
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    directory = args.evidence_dir.resolve()
    require(directory == (NEGATIVE if args.action == 'challenge' else BUNDLE)
            or (args.action == 'replay' and directory == NEGATIVE), 'private evidence path')
    frozen = plan.read(plan.PILOT / 'plan.json')
    if args.action == 'challenge':
        retained(frozen)
        directory.mkdir(mode=0o700)
        host.write_json(directory / 'challenge.json', challenge_record(frozen))
        result = {'prepared': 'wrong checkout with identical revision and source'}
    else:
        result = (capture if args.action == 'capture' else replay)(directory, frozen)
    print(json.dumps(result, sort_keys=True, indent=2))
    if result.get('receipts_verified') is False:
        sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError) as error:
        print(json.dumps({'passed': False, 'error': category(error)}), file=sys.stderr)
        sys.exit(1)
