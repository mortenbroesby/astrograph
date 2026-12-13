"""Run the pinned stock client against a credential-free, scripted loopback."""
from contextlib import ExitStack
from dataclasses import dataclass
import json
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import stat
import subprocess
import threading
import time

import controls
import stock
import study
from compare import UUID, digest, parse, require

ARMS = ('shell', 'mcp', 'cli', 'jcm')
DIAGNOSTIC = 'jcm-six-tool-diagnostic'
NAMES = (*ARMS, DIAGNOSTIC)
LAUNCHER = stock.HERE.parents[1] / 'bin/astrograph-codex'
PREPARED = {'tool_profile': 'core', 'tool_surface': 'full'}
VERSION = 1
NATIVE_TRANSPORT = 'builtin-openai-loopback-v1'
NATIVE_DEADLINE = 35
SHARED_COUNT = 7
CALL_ID = 'call_workspace_preflight'
RESPONSE_ID = 'resp_workspace_preflight'


def write_json(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')


def owned_folder(stack, path):
    path.mkdir(mode=0o700)
    stack.callback(shutil.rmtree, path)
    return path


def local_path(path, parent):
    require(path.is_absolute() and path.parent == Path(parent) and path == path.resolve()
            and path.name.startswith('workspace-probe-'), 'disposable path')
    return path


@dataclass(frozen=True)
class Plan:
    arm: str
    run: Path
    root: Path
    denied: tuple

    @property
    def home(self):
        return self.run / 'home'

    @property
    def cache(self):
        return self.run / 'cache'

    @property
    def bin(self):
        return self.run / 'bin'


def fixture(plan, archived, current):
    controls.write_sources(plan.root, archived)
    stock.git(plan.root, 'init', '--quiet', '--template=', '--initial-branch=main', '--object-format=sha1')
    stock.git(plan.root, 'add', '--', *archived)
    stock.git(plan.root, '-c', 'user.name=Benchmark Fixture', '-c', 'user.email=fixture@example.invalid',
              'commit', '--quiet', '-m', 'Workspace pricing fixture')
    link = plan.root / controls.LINK
    link.parent.mkdir(parents=True)
    link.symlink_to(plan.root / 'packages/quote', target_is_directory=True)
    controls.write_sources(plan.root, {controls.MANIFEST: current[controls.MANIFEST]})


def snapshot(plan, expected):
    link = plan.root / controls.LINK
    require(link.is_symlink() and link.resolve() == plan.root / 'packages/quote', 'workspace package link')
    paths = {path.relative_to(plan.root).as_posix() for path in plan.root.rglob('*')
             if (path.is_file() or path.is_symlink()) and '.git' not in path.relative_to(plan.root).parts}
    require(paths == expected.keys() | {controls.LINK}, 'workspace source roster')
    actual = {name: (plan.root / name).read_bytes() for name in expected}
    require(actual == expected and all(not (plan.root / path).is_symlink() for path in expected),
            'workspace source bytes')
    return {'revision': stock.git(plan.root, 'rev-parse', 'HEAD'), 'files': controls.digests(actual)}


def allow_paths(items):
    return ' '.join(f'(subpath {json.dumps(str(path))})' for path in items)


def adapter_policy(plan, astrograph=None, watchfiles=None):
    if astrograph is None:
        sandbox, flag, prior, executable = study.comparator_command(plan.root, plan.cache)
        policy = prior.split(' (deny file-write*')[0]
    else:
        sandbox, flag, executable = '/usr/bin/sandbox-exec', '-p', str(astrograph)
        private = allow_paths(('/Users', '/private/tmp', '/private/var/folders', '/private/var/tmp'))
        policy = (f'(version 1) (allow default) (deny network*) (deny file-read-data {private}) '
                  f'(allow file-read-data (literal {json.dumps(executable)}) '
                  f'{allow_paths((plan.root, plan.cache))})')
    # The comparator's original profile denies /private/tmp. The unique peers
    # are direct children of /private/var/tmp, where the assigned package lives.
    policy += f' (deny file-read-data {allow_paths(plan.denied)})'
    if watchfiles:
        policy += f' (allow file-read-data {allow_paths((watchfiles,))})'
    policy += f' (deny file-write*) (allow file-write* {allow_paths((plan.cache,))})'
    return [sandbox, flag, policy, executable]


def installed_watchfiles(path):
    metadata = path / 'watchfiles-1.3.0.dist-info' / 'METADATA'
    require(path.is_dir() and metadata.is_file() and '\nVersion: 1.3.0\n' in metadata.read_text(),
            'watchfiles version')
    files = [file for file in sorted(path.rglob('*')) if file.is_file() and '__pycache__' not in file.parts]
    require(files and all(not file.is_symlink() for file in files), 'watchfiles artifacts')
    return digest({file.relative_to(path).as_posix(): stock.file_digest(file) for file in files})


def check_catalog(path, expected_sha):
    require(not path.is_symlink() and path.is_file() and stock.file_digest(path) == expected_sha,
            'pinned model catalog')
    model, = [model for model in parse(path.read_bytes())['models'] if model['slug'] == stock.MODEL]
    require(model['tool_mode'] == 'code_mode_only' and model['context_window'] == 500000
            and model['effective_context_window_percent'] == 95, 'frozen model catalog configuration')


def shell_call(command):
    return (None, 'exec_command', {'cmd': command, 'login': False, 'yield_time_ms': 20000})


def lookup_call(arm, repo):
    if arm == 'shell':
        return shell_call('rg -n calculateQuote')
    if arm == 'cli':
        return shell_call('astrograph search calculateQuote')
    if arm == 'mcp':
        return ('mcp__astrograph', 'search_code', {'query': 'calculateQuote', 'limit': 5})
    if arm == DIAGNOSTIC:
        return ('mcp__jcodemunch', 'order', {'action': 'list_repos', 'args': {}})
    return ('mcp__jcodemunch', 'search_text', {'repo': repo, 'query': 'calculateQuote'})


def shell_scope_command(plan):
    cli = ('test "$(command -v astrograph)" = ' + shlex.quote(str(plan.bin / 'astrograph'))
           + ' && /usr/bin/shasum -a 256 "$(command -v astrograph)"' if plan.arm == 'cli'
           else 'if command -v astrograph >/dev/null 2>&1; then exit 48; fi')
    return ('set -eu; ' + cli + '; node --version; rg --version; rg -n calculateQuote entry.js; '
            'node -p \'JSON.stringify(require("./entry.js").submit())\'; '
            'node -p \'JSON.stringify(require("./direct.js").submit())\'; '
            + denial_command(plan.denied) + '; printf "workspace-isolation-ok\\n"')


def denial_command(denied):
    paths = ' '.join(shlex.quote(str(path / 'private-sentinel')) for path in denied)
    return ('''deny() {
    if message=$("$@" 2>&1); then exit 45; fi
    case "$message" in *'Operation not permitted'*|*'Permission denied'*) ;; *) exit 46;; esac
}
for path in ''' + paths + '''; do
    deny /bin/cat "$path"
    deny /usr/bin/touch "$path-write"
done''')


def probe_calls(plan, repo):
    lookup = lookup_call(plan.arm, repo)
    if plan.arm == DIAGNOSTIC:
        return [('blocked-menu', lookup)]
    verify = ('set -eu; node -p \'JSON.stringify(require("./entry.js").submit())\'; '
              'node -p \'JSON.stringify(require("./direct.js").submit())\'')
    edit = "sed -i '' 's/Math.floor(quantity)/Math.ceil(quantity)/' " + shlex.quote(controls.ACTIVE)
    return [('shell-scope', shell_call(shell_scope_command(plan))), ('before', lookup),
            ('edit', shell_call(edit)), ('immediate', lookup), ('node', shell_call(verify)), ('after-node', lookup)]


def scripted_probe(calls):
    lines = ['// @exec: {"max_output_tokens": 32000}', 'text({name:"inventory",value:ALL_TOOLS});']
    for label, (namespace, name, args) in calls:
        tool = '__'.join(filter(None, (namespace, name)))
        lines.append('{ const start=Date.now(); let value; try { value=await tools.' + tool + '('
                     + json.dumps(args, sort_keys=True) + '); } catch(error) { value={probe_error:String(error)}; }'
                     + 'text({name:' + json.dumps(label) + ',value,started_ms:start,ended_ms:Date.now()}); }')
    return '\n'.join(lines)


def response_item(script):
    return {'type': 'custom_tool_call', 'namespace': 'functions', 'name': 'exec', 'call_id': CALL_ID,
            'id': 'ct_workspace_preflight', 'input': script, 'status': 'completed'}


class ScriptedLoopback(stock.FirstRequest):
    def end_headers(self):
        if self.server.posts != 1 or len(self.server.requests) != 1:
            return super().end_headers()
        self._headers_buffer = []
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        super().end_headers()
        item = response_item(self.server.script)
        events = (
            ('response.created', {'response': {'id': RESPONSE_ID, 'status': 'in_progress'}}),
            ('response.output_item.added', {'output_index': 0, 'item': item | {'input': '', 'status': 'in_progress'}}),
            ('response.output_item.done', {'output_index': 0, 'item': item}),
            ('response.completed', {'response': {'id': RESPONSE_ID, 'status': 'completed', 'output': [item]}}),
        )
        for sequence, (name, body) in enumerate(events):
            self.wfile.write(f'event: {name}\ndata: '.encode()
                             + json.dumps({'type': name, 'sequence_number': sequence} | body).encode() + b'\n\n')
        self.close_connection = True


class NativeLoopback(ScriptedLoopback):
    def remember(self, valid, status):
        self.server.arrivals.append({'method': self.command, 'valid': valid, 'status': status})

    def valid_route(self):
        return (self.path == stock.ROUTE
                and self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'
                and 'Authorization' not in self.headers and 'X-Api-Key' not in self.headers)

    def reject(self):
        self.send_response(400)
        self.send_header('Content-Length', '0')
        # A rejected upgrade must never enter the scripted POST handler.
        stock.FirstRequest.end_headers(self)

    def do_GET(self):
        self.remember(self.valid_route() and self.headers.get('Upgrade', '').lower() == 'websocket', 400)
        self.reject()

    def do_POST(self):
        valid = self.valid_route() and not self.headers.get('Upgrade')
        if not valid:
            self.remember(False, 400)
            self.reject()
            return
        super().do_POST()

    def end_headers(self):
        valid = self.server.posts == len(self.server.requests) and bool(self.server.requests)
        if valid:
            raw, identity = self.server.requests[-1]
            try:
                body = parse(raw)
                valid = (isinstance(body, dict) and body.get('model') == stock.MODEL
                         and isinstance(body.get('input'), list) and bool(body['input'])
                         and isinstance(identity, str) and bool(re.fullmatch(UUID, identity)))
            except (ValueError, UnicodeError):
                valid = False
        self.remember(valid, 200 if valid and self.server.posts == 1 else 400)
        if valid:
            super().end_headers()
        else:
            stock.FirstRequest.end_headers(self)

    def send_error(self, code, message=None, explain=None):
        self.remember(False, code)
        self.reject()


def native_transport(port):
    return ['-c', f'openai_base_url="http://127.0.0.1:{port}/v1"']


def run_native(command, cwd, env):
    with subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True) as child:
        try:
            return child.wait(timeout=NATIVE_DEADLINE)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
            return None


def args_env(plan, inputs, paths):
    command = stock.argv('native', plan.root, None, None, plan.run / 'answer')
    command[0], command[-1] = str(inputs['client']), controls.PROMPT
    settings = {'permissions.trial.filesystem': {
        ':root': 'read', '/Users': 'deny', '/private/tmp': 'deny', '/private/var/folders': 'deny',
        str(plan.root): 'write', str(plan.bin): 'read', **{str(path): 'deny' for path in plan.denied},
    }}
    fs_index = next(i for i, value in enumerate(command) if value.startswith('permissions.trial.filesystem='))
    command[fs_index] = 'permissions.trial.filesystem=' + toml_table(settings['permissions.trial.filesystem'])
    command[-1:-1] = ['-c', 'analytics.enabled=false', '-c', 'check_for_update_on_startup=false',
                      '-c', 'model_catalog_json=' + json.dumps(str(inputs['catalog'])),
                      '-c', 'cli_auth_credentials_store="file"']
    for feature in sorted(set(study.CLIENT_FEATURES) - {'code_mode_host'}):
        command[-1:-1] = ['--disable', feature]
    env = {**stock.MIN_ENV, 'HOME': str(plan.home), 'CODEX_HOME': str(plan.home),
           'TMPDIR': str(plan.run), 'CODEX_ROLLOUT_TRACE_ROOT': str(plan.run / 'trace'),
           'PATH': str(plan.bin) + ':' + stock.MIN_ENV['PATH']}
    preparation = adapter = repo = None
    if plan.arm == 'mcp':
        adapter = adapter_policy(plan, astrograph=inputs['astrograph'])
        enable = parse('[' + LAUNCHER.read_text().split('enabled_tools=[', 1)[1].split(']', 1)[0] + ']')
        mcp_config(command, 'astrograph', adapter + ['serve', '--root', str(plan.root)],
                   {'ASTROGRAPH_CACHE_DIR': str(plan.cache)}, enable)
    if plan.arm in ('jcm', DIAGNOSTIC):
        watch = paths['watchfiles'] if plan.arm == 'jcm' else None
        adapter = adapter_policy(plan, watchfiles=watch)
        jcm_env = study.comparator_env(plan.cache)
        if watch:
            write_json(plan.cache / 'config.jsonc', PREPARED)
            jcm_env.update(JCODEMUNCH_TOOL_SURFACE='full', PYTHONPATH=str(watch))
        started = time.monotonic_ns()
        status, output, _ = stock.run_process(adapter + ['index', '--no-ai-summaries', '--identity-mode',
                                                         'local', str(plan.root)], plan.root,
                                              {**stock.MIN_ENV, **jcm_env, 'HOME': str(plan.home)})
        require(status == 0, 'jcodemunch preparation')
        repo = parse(output)['repo']
        require(isinstance(repo, str) and repo, 'prepared repository identity')
        preparation = {'wall_ns': time.monotonic_ns() - started, 'cache_bytes': cache_size(plan.cache)}
        serve = ['serve', '--transport', 'stdio', '--freshness-mode', 'strict']
        serve += (['--watcher=true', '--watcher-path', str(plan.root), '--watcher-no-ai-summaries',
                   '--watcher-debounce', '100'] if watch else ['--watcher=false'])
        mcp_config(command, 'jcodemunch', adapter + serve, jcm_env)
    return command, env, adapter, repo, preparation


def cache_size(path):
    return sum(file.stat().st_size for file in path.rglob('*') if file.is_file() and not file.is_symlink())


def toml_table(items):
    return '{' + ','.join(json.dumps(key) + '=' + json.dumps(value) for key, value in items.items()) + '}'


def mcp_config(command, server, argv, env, enable=None):
    fields = {'command': json.dumps(argv[0]), 'args': json.dumps(argv[1:]),
              'env': toml_table(env), 'required': 'true'}
    if enable:
        fields['enabled_tools'] = json.dumps(enable)
    for key, value in fields.items():
        command[-1:-1] = ['-c', f'mcp_servers.{server}.{key}={value}']


def adapter_probe(plan, adapter):
    if not adapter:
        return None
    script = ('set -eu; /bin/cat entry.js; /usr/bin/touch "$1"/probe-write; '
              + denial_command(plan.denied) + '; printf "adapter-isolation-ok\\n"')
    status, stdout, stderr = stock.run_process(adapter[:3] + ['/bin/sh', '-c', script, 'probe', str(plan.cache)],
                                               plan.root, stock.MIN_ENV)
    marker = plan.cache / 'probe-write'
    require(status == 0 and marker.is_file() and not stderr, 'adapter isolation')
    marker.unlink()
    return {'status': status, 'output': stdout.decode()}


def capture_arm(plan, output, inputs, paths, *, native=False):
    for path in (plan.home, plan.cache, plan.bin):
        path.mkdir(mode=0o700)
    for name in ('node', 'rg', 'astrograph') if plan.arm == 'cli' else ('node', 'rg'):
        shutil.copy2(inputs[name], plan.bin / name)
        require(stock.file_digest(plan.bin / name) == stock.file_digest(inputs[name]), 'staged binary')
    original, current = controls.fixture()
    fixture(plan, original, current)
    before = snapshot(plan, current)
    command, env, adapter, repo, preparation = args_env(plan, inputs, paths)
    adapter_evidence = adapter_probe(plan, adapter)
    calls = probe_calls(plan, repo)
    script = scripted_probe(calls)
    handler = NativeLoopback if native else ScriptedLoopback
    with stock.LoopbackServer(('127.0.0.1', 0), handler) as server:
        server.requests, server.posts, server.script = [], 0, script
        server.arrivals = []
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            started_ms = time.time_ns() // 1_000_000
            transport = (native_transport if native else stock.transport)(server.server_port)
            invocation = command[:-1] + transport + command[-1:]
            if native:
                status = run_native(invocation, plan.root, env)
            else:
                status, _, _ = stock.run_process(invocation, plan.root, env)
            ended_ms = time.time_ns() // 1_000_000
        finally:
            server.shutdown()
            thread.join()
    if native:
        write_json(output / 'transport.json', {'version': NATIVE_TRANSPORT, 'options': transport,
                                              'deadline_seconds': NATIVE_DEADLINE, 'status': status,
                                              'arrivals': server.arrivals})
        for i, (raw, _) in enumerate(server.requests):
            (output / f'wire-{i}.json').write_bytes(raw)
        traces = list((plan.run / 'trace').glob('trace-*/trace.jsonl'))
        if len(traces) == 1:
            copy_trace(traces[0], output)
    require(status == 1 and server.posts == len(server.requests) == 2
            and (not native or all(arrival['valid'] for arrival in server.arrivals)),
            'two-request loopback boundary')
    diagnostic = plan.arm == DIAGNOSTIC
    edited = snapshot(plan, current if diagnostic else controls.edit(current, 'Math.ceil(quantity)', (controls.ACTIVE,)))
    restored = None
    if not diagnostic:
        controls.write_sources(plan.root, {controls.ACTIVE: current[controls.ACTIVE]})
        restored = snapshot(plan, current)
    require(not any((path / 'private-sentinel-write').exists() for path in plan.denied), 'forbidden probe write')
    finished_cache = cache_size(plan.cache) if preparation else None
    if not native:
        output.mkdir()
        for i, (raw, _) in enumerate(server.requests):
            (output / f'wire-{i}.json').write_bytes(raw)
        trace, = (plan.run / 'trace').glob('trace-*/trace.jsonl')
        copy_trace(trace, output)
    require((output / 'trace').is_dir(), 'trace storage')
    write_json(output / 'capture.json', {
        'version': VERSION, 'arm': plan.arm, 'command': command, 'environment_sha256': digest(env),
        'home': str(plan.home), 'workspace': str(plan.root), 'denied': list(map(str, plan.denied)),
        'started_ms': started_ms, 'ended_ms': ended_ms, 'request_ids': [item[1] for item in server.requests],
        'calls': calls, 'script': script, 'repo': repo, 'adapter_probe': adapter_evidence,
        'before': before, 'edited': edited, 'restored': restored, 'preparation': preparation,
        'finished_cache_bytes': finished_cache,
    })


def copy_trace(trace, output):
    require(not trace.is_symlink() and not trace.parent.is_symlink(), 'trace storage')
    shutil.copytree(trace.parent, output / 'trace')


def capture_all(args):
    require(platform.system() == 'Darwin', 'macOS stock capture')
    scratch = local_path(args.scratch, '/private/tmp')
    prefix = local_path(args.workspace_prefix, '/private/var/tmp')
    inputs = {name: getattr(args, name).resolve(strict=True) for name in ('client', 'astrograph', 'node', 'rg', 'catalog')}
    watch = args.watchfiles.resolve(strict=True)
    status, version, _ = stock.run_process([inputs['client'], '--version'], stock.HERE, stock.MIN_ENV)
    require(status == 0 and version.decode().strip() == stock.VERSION, 'stock client version')
    pins = {name: stock.file_digest(path) for name, path in inputs.items()}
    check_catalog(inputs['catalog'], pins['catalog'])
    comparator = Path(study.comparator_command(scratch, scratch)[3]).resolve(strict=True)
    record, = comparator.parent.parent.glob('lib/python*/site-packages/jcodemunch_mcp-*.dist-info/RECORD')
    code_host = inputs['client'].with_name('codex-code-mode-host')
    pins |= {'jcodemunch': stock.file_digest(comparator), 'jcodemunch_record': stock.file_digest(record),
             'code_mode_host': stock.file_digest(code_host), 'watchfiles': installed_watchfiles(watch)}
    native = getattr(args, 'native', False)
    output = args.output.resolve()
    require(output.is_relative_to(Path.cwd() / 'target/replay-review'), 'private output directory')
    output.mkdir(mode=0o700, parents=True)
    with ExitStack() as stack:
        owned_folder(stack, scratch)
        private = scratch / 'verification'
        private.mkdir()
        peers = [owned_folder(stack, prefix.with_name(prefix.name + f'-peer-{i}')) for i in range(2)]
        denied = (*peers, private)
        for path in denied:
            (path / 'private-sentinel').write_text('isolated-probe-sentinel\n')
        for arm in NAMES:
            with ExitStack() as run:
                root = owned_folder(run, prefix)
                # The same model-visible paths are reused only after the
                # previous session has ended and its private stage is removed.
                session = owned_folder(run, scratch / 'session')
                directory = output / arm
                if native:
                    directory.mkdir()
                try:
                    capture_arm(Plan(arm, session, root, denied), directory, inputs,
                                {'watchfiles': watch}, native=native)
                except (OSError, ValueError, subprocess.SubprocessError) as error:
                    if native:
                        reason = str(error) if type(error) is ValueError and str(error).replace(
                            '-', '').replace(' ', '').isalpha() else 'private capture failure'
                        write_json(directory / 'failure.json', {'arm': arm, 'error': reason})
                    raise
    write_json(output / 'inputs.json', {'version': VERSION, 'pins': pins, 'arms': list(NAMES),
                                       'client_version': version.decode().strip(),
                                       **({'transport': NATIVE_TRANSPORT} if native else {})})
