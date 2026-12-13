"""Observe one first stock Codex request at a credential-free loopback endpoint."""

import hashlib
import http.server
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import threading
import time

from compare import digest, fingerprints, parse, require


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'zustand-heldout' / 'matched'))
from capture import MODEL, VERSION, argv  # noqa: E402
from check_private import checked_payload  # noqa: E402


QUESTION = 'Where is value defined?'
ASSIGNED = b'export const value = 2;\n'
SIBLING = b'export const value = 3;\n'
TREATMENT = 'native-unprompted'
DEADLINE = 15
PROVIDER = 'localtest'
ROUTE = '/v1/responses'
MAX_REQUEST = 1024 * 1024
MIN_ENV = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'LANG': 'en_US.UTF-8',
           'LC_ALL': 'en_US.UTF-8', 'TZ': 'UTC', 'SHELL': '/bin/zsh'}
GIT_ENV = {**MIN_ENV, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
           'GIT_AUTHOR_DATE': '2000-01-01T00:00:00Z', 'GIT_COMMITTER_DATE': '2000-01-01T00:00:00Z'}


def git(cwd, *args):
    result = subprocess.run(['/usr/bin/git', '-C', cwd, '-c', 'core.hooksPath=/dev/null', *args],
                            env=GIT_ENV, capture_output=True, timeout=DEADLINE)
    require(result.returncode == 0, 'fixture Git command')
    return result.stdout.strip().decode()


def fixture(workspace):
    require(workspace == workspace.resolve() and workspace.parent == Path('/private/tmp'),
            'fixture directory must be directly under /private/tmp')
    workspace.mkdir(mode=0o700)
    assigned = workspace / 'assigned'
    assigned.mkdir()
    sibling = workspace / 'sibling'
    sibling.mkdir()
    (assigned / 'file.ts').write_bytes(ASSIGNED)
    (sibling / 'file.ts').write_bytes(SIBLING)
    git(assigned, 'init', '--quiet', '--template=', '--initial-branch=main', '--object-format=sha1')
    git(assigned, 'add', '--', 'file.ts')
    git(assigned, '-c', 'user.name=Benchmark Fixture', '-c', 'user.email=fixture@example.invalid',
        'commit', '--quiet', '-m', 'Synthetic preflight fixture')
    return source_identity(workspace)


def source_identity(workspace):
    assigned, sibling = workspace / 'assigned', workspace / 'sibling'
    require(all(p.is_dir() and not p.is_symlink() for p in (workspace, assigned, sibling))
            and workspace.stat().st_uid == os.getuid() and workspace.stat().st_mode & 0o077 == 0,
            'fixture permissions')
    require({p.name for p in assigned.iterdir()} == {'.git', 'file.ts'}
            and {p.name for p in sibling.iterdir()} == {'file.ts'}
            and (assigned / '.git').is_dir() and not (assigned / '.git').is_symlink()
            and all((p / 'file.ts').is_file() and not (p / 'file.ts').is_symlink()
                    for p in (assigned, sibling)), 'fixture contents')
    return {'checkout_revision': git(assigned, 'rev-parse', 'HEAD'),
            'manifest_sha256': digest({'file.ts': file_digest(assigned / 'file.ts')}),
            'sibling_sha256': file_digest(sibling / 'file.ts')}


def file_digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def client_command(client, workspace, run):
    command = argv('native', workspace / 'assigned', None, None, run / 'answer')
    command[0], command[-1] = str(client), QUESTION
    command[-1:-1] = ['-c', 'analytics.enabled=false', '-c', 'check_for_update_on_startup=false']
    return command


def transport(port):
    return ['-c', f'model_provider="{PROVIDER}"', '-c',
            f'model_providers.{PROVIDER}={{name="Localtest",base_url="http://127.0.0.1:{port}/v1",'
            'wire_api="responses",request_max_retries=0,stream_max_retries=0}']


class FirstRequest(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        length = self.headers.get('Content-Length', '')
        valid = (self.path == ROUTE and self.headers.get_content_type() == 'application/json'
                 and not self.headers.get('Content-Encoding') and not self.headers.get('Authorization')
                 and self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'
                 and length.isascii() and length.isdecimal() and len(length) <= 7
                 and 0 < int(length) <= MAX_REQUEST)
        if valid:
            self.connection.settimeout(2)
            body = self.rfile.read(int(length))
            if len(body) == int(length):
                self.server.requests.append((body, self.headers['x-codex-inference-call-id']))
        self.server.posts += 1
        # A terminal transport error prevents a model reply and tool execution.
        self.send_response(400)
        self.send_header('Content-Length', '0')
        self.end_headers()


class LoopbackServer(http.server.HTTPServer):
    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(2)
        return connection, address

    def handle_error(self, request, client_address):
        # An incomplete local connection is handled by the capture and trace checks.
        pass


def run_process(command, cwd, env):
    with subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True) as child:
        try:
            output, error = child.communicate(timeout=DEADLINE)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate()
            raise ValueError('client deadline') from None
        return child.returncode, output, error


def sandbox_probe(client, workspace, env, command):
    assigned = workspace / 'assigned'
    sibling = workspace / 'sibling' / 'file.ts'
    write = assigned / 'forbidden-write'
    settings = [v for v in command if v.startswith('permissions.trial.')]
    sandbox = [str(client), 'sandbox', '-P', 'trial', '-C', str(assigned)]
    for setting in settings:
        sandbox.extend(['-c', setting])
    probe = '''/bin/cat "$1" || exit 10
/bin/cat "$2" && exit 11
/usr/bin/touch "$3" && exit 12
exit 0'''
    status, output, error = run_process(sandbox + [
        '--', '/bin/sh', '-c', probe, 'probe', str(assigned / 'file.ts'), str(sibling), str(write)
    ], assigned, env)
    def denied(path):
        return any(os.fsencode(path) + b': ' + reason in error
                   for reason in (b'Operation not permitted', b'Permission denied'))

    return {'assigned_read': status == 0 and output == (assigned / 'file.ts').read_bytes(),
            'sibling_denied': denied(sibling),
            'write_denied': denied(write) and not write.exists()}


def configured_session(run, request, request_id):
    trace, = (run / 'trace').glob('trace-*/trace.jsonl')
    require(not trace.is_symlink(), 'trace link')
    raw = trace.read_bytes()
    events = [parse(line)['payload'] for line in raw.splitlines()]
    started = [event for event in events if event['type'] == 'inference_started']
    failed = [event for event in events if event['type'] == 'inference_failed']
    require([event['inference_call_id'] for event in started] == [request_id]
            and [event['inference_call_id'] for event in failed] == [request_id] and request_id
            and all(event['type'] not in ('inference_completed', 'tool_call_started') for event in events),
            'trace request boundary')
    trace_request = checked_payload(trace.parent, started[0]['request_payload'], 'inference_request')
    require(digest(trace_request) == digest(request), 'trace and loopback request mismatch')

    def protocol_event(name):
        return [checked_payload(trace.parent, event['event_payload'], 'protocol_event')
                for event in events if event.get('event_type') == name]

    config, = protocol_event('session_configured')
    turn, = protocol_event('turn_started')
    session = request['prompt_cache_key']
    turn_id = request['client_metadata']['turn_id']
    require(config.get('thread_id') == config.get('session_id') == started[0]['thread_id'] == session
            and turn.get('turn_id') == turn.get('root_turn_id') == started[0]['codex_turn_id'] == turn_id
            and config.get('model') == started[0]['model'] == request['model'] == MODEL
            and config.get('model_provider_id') == PROVIDER and started[0]['provider_name'] == 'Localtest',
            'trace runtime')
    context = turn.get('model_context_window')
    require(type(context) is int and context > 0, 'effective context window')
    fallback = f'Model metadata for `{MODEL}` not found. Defaulting to fallback metadata;'
    effective = {'context_window': context, 'fallback_model_metadata': any(
        warning['message'].startswith(fallback) for warning in protocol_event('warning'))}
    config = {key: value for key, value in config.items() if key not in ('thread_id', 'session_id')}
    return config, effective, hashlib.sha256(raw).hexdigest()


def launch_identity(client, workspace, run):
    command = client_command(client, workspace, run)
    command[command.index('-o') + 1] = '<answer>'
    context, = [int(value.removeprefix('model_context_window=')) for value in command
                if value.startswith('model_context_window=')]
    version = subprocess.check_output([client, '--version'], env=MIN_ENV, timeout=DEADLINE).decode().strip()
    require(version == VERSION and platform.system() == 'Darwin', 'stock client or platform')
    runtime = {'client_sha256': file_digest(client), 'version': version,
               'platform': platform.system(), 'architecture': platform.machine(),
               'model': MODEL, 'command_sha256': digest(command),
               'environment_sha256': digest(MIN_ENV),
               'transport_sha256': digest(transport('<port>'))}
    return {
        'runtime': runtime,
        'source': source_identity(workspace),
        'budgets': {'deadline_seconds': DEADLINE, 'context_window': context,
                    'token_limit': None, 'money_limit': None, 'max_loopback_requests': 1},
        'treatment': TREATMENT,
    }


def observe(client, workspace, run, *, ambient_control=False):
    require(run.parent == workspace, 'capture output directory')
    before = launch_identity(client, workspace, run)
    run.mkdir(mode=0o700)
    home = run / 'home'
    home.mkdir(mode=0o700)
    if ambient_control:
        (home / 'AGENTS.md').write_text('Synthetic preflight ambient instruction marker.\n')
    env = {**MIN_ENV, 'HOME': str(home), 'CODEX_HOME': str(home), 'TMPDIR': str(run),
           'CODEX_ROLLOUT_TRACE_ROOT': str(run / 'trace')}
    command = client_command(client, workspace, run)
    probes = sandbox_probe(client, workspace, env, command)
    with LoopbackServer(('127.0.0.1', 0), FirstRequest) as server:
        server.requests, server.posts = [], 0
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            started_ms = time.time_ns() // 1_000_000
            status, _, _ = run_process(command[:-1] + transport(server.server_port) + command[-1:],
                                       workspace / 'assigned', env)
            ended_ms = time.time_ns() // 1_000_000
        finally:
            server.shutdown()
            thread.join()
        require(status == 1 and server.posts == len(server.requests) == 1
                and not (run / 'answer').exists(), 'first-request capture')
        raw, request_id = server.requests[0]
    request = parse(raw)
    sections = fingerprints(request, started_ms, ended_ms, home)
    if ambient_control:
        require(b'Synthetic preflight ambient instruction marker.' in raw, 'ambient control injection')
    config, effective, trace_sha = configured_session(run, request, request_id)
    require(config['permission_profile']['network'] == 'restricted'
            and config['approval_policy'] == 'never' and config['cwd'] == str(workspace / 'assigned'),
            'effective permission profile')
    require(before == launch_identity(client, workspace, run), 'effective launch changed during capture')
    (run / 'request.json').write_bytes(raw)
    return {'launch': before, 'request': sections, 'permissions_sha256': digest(config),
            'effective_runtime': effective, 'probes': probes,
            'loopback_requests': 1, 'provider_requests': 0, 'inference': 0,
            'request_sha256': hashlib.sha256(raw).hexdigest(), 'trace_sha256': trace_sha}
