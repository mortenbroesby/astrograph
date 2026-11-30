"""Prospective frontend investigation preparation and failure-inclusive consistency scoring.

Only the controller invokes run-slot. Preparation never starts provider clients.
"""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import secrets
import re
import shutil
import os
import platform
import signal
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MATCHED = ROOT / 'benchmarks/zustand-heldout/matched'
sys.path.insert(0, str(MATCHED))
sys.path.insert(0, str(ROOT / 'benchmarks'))
import native_trial
import visible_tokens


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prior = load_module('trace_prior_capture', MATCHED / 'capture.py')
prior_collect = load_module('trace_prior_collect', MATCHED / 'collect.py')
trace = load_module('trace_labels', HERE.parent / 'behavior-trace/replay.py')
ARMS = ('native', 'available', 'directed')
TASKS = ('canvas-original', 'birthday-original', 'birthday-edited')
MODEL = 'gpt-6.1-sol'
VERSION = 'codex-cli 0.162.1'
BINARY = 'f1272f631e2509e6a5e21ba96b93f81fad2fc8914740befda00df048da3a58e3'
DIRECT = ' Consult the registered Astrograph server for local source evidence. Use ordinary local source reads as needed.'
JCODE_DIRECT = ' Consult the registered JCodeMunch server using its normal indexed local discovery and expansion workflow. Use ordinary local source reads as needed.'
SOURCE_REV = '1f7ac856af8054cdc1fedd9a9d54637fb2415771'
SOURCE_TREE = '48cf57078af22a87803f92059ccc4e4478211380'
CLIENT_FEATURES = ('incremental_tools', 'code_mode_host', 'code_mode', 'code_mode_only',
                   'code_mode_tool_search', 'tool_suggest', 'remote_plugin', 'multi_agent_v2',
                   'sleep_tool', 'goals', 'image_generation', 'view_image')
SOURCE_FORMAT = (' Return only a single JSON object with a "claims" array. Each entry has a '
                 '"text" claim and a "citations" array of objects with "path", "start" and "end". '
                 'Use checkout-relative source paths and one-based inclusive line numbers. '
                 'Cite at most eight lines per range. Use multiple ranges for connecting evidence. '
                 'Do not describe tool choice or your search process in the answer.')
UNKNOWN_COUNTERS = ['complete_model_context_tokens', 'money', 'provider_queue_seconds',
                    'peak_memory', 'warm_query_latency', 'edit_to_visible_latency']


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique)


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def roster():
    result = []
    # Each arm occupies each ordinal once for each task. No outcome changes this roster.
    for repetition in range(1, 4):
        for task_index, task in enumerate(TASKS):
            rotation = (repetition - 1 + task_index) % 3
            order = ARMS[rotation:] + ARMS[:rotation]
            for position, arm in enumerate(order, 1):
                result.append(dict(slot=len(result)+1, task=task, repetition=repetition,
                                   position=position, arm=arm, cohort='primary'))
    for repetition in range(1, 4):
        for task in TASKS:
            result.append(dict(slot=len(result)+1, task=task, repetition=repetition,
                               position=1, arm='jcodemunch', cohort='comparator'))
    return result


def tasks():
    labels = read(HERE / 'prospective-labels.json')
    for label in labels.values():
        label['question'] += SOURCE_FORMAT
        label['format'] = 'claims'
        label['max_excerpt_lines'] = 8
    for edited in (False, True):
        labels['birthday-edited' if edited else 'birthday-original']['expected_behavior'] = dict(
            target=[2 if edited else 1, 2], near_miss='one adjustment', far_miss='glass plate',
            miss='preserve both dials', reveal='inserted slide, lit wick, zero distance, idle room transition')
    return labels


def prompt(task, arm):
    return tasks()[task]['question'] + (DIRECT if arm == 'directed' else JCODE_DIRECT if arm == 'jcodemunch' else '')


def comparator_command(corpus, cache):
    executable = Path('/Users/macbook/.local/share/uv/tools/jcodemunch-mcp/bin/jcodemunch-mcp')
    package = executable.parent.parent
    runtime = Path('/Users/macbook/.local/share/uv/python/cpython-3.13.12-macos-x86_64-none')
    allowed = ' '.join('(subpath '+json.dumps(str(path))+')' for path in (corpus, cache, package, runtime))
    private = '(subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders")'
    policy = (f'(version 1) (allow default) (deny network*) (deny file-read-data {private}) '
              f'(allow file-read-data {allowed}) (deny file-write* {private}) '
              f'(allow file-write* (subpath {json.dumps(str(cache))}))')
    return ['/usr/bin/sandbox-exec', '-p', policy, str(executable)]


def comparator_env(cache):
    return {'CODE_INDEX_PATH': str(cache), 'TMPDIR': str(cache), 'PYTHONDONTWRITEBYTECODE': '1'}


def command(task, arm, corpus, binary, cache, answer):
    # Reuse the proven matched-client isolation, overriding only the frozen profile and task.
    cmd = prior.argv('directed' if arm in ('available', 'directed') else 'native',
                     corpus, binary, cache, answer)
    cmd[cmd.index('-m')+1] = MODEL
    cmd[-1] = prompt(task, arm)
    profile = Path(answer).parent / 'client-config' / 'models.json'
    cmd[-1:-1] = ['-c', 'model_catalog_json='+json.dumps(str(profile)),
                  '-c', 'cli_auth_credentials_store="file"']
    for feature in CLIENT_FEATURES:
        cmd[-1:-1] = ['--disable', feature]
    if arm == 'jcodemunch':
        server, *args = comparator_command(corpus, cache)
        env = '{' + ','.join(k+'='+json.dumps(v) for k,v in comparator_env(cache).items()) + '}'
        cmd[-1:-1] = ['-c', 'mcp_servers.jcodemunch.command='+json.dumps(server),
                      '-c', 'mcp_servers.jcodemunch.args='+json.dumps(args+[
                          'serve', '--transport', 'stdio', '--watcher=false', '--freshness-mode', 'strict']),
                      '-c', 'mcp_servers.jcodemunch.env='+env, '-c', 'mcp_servers.jcodemunch.required=true']
    return cmd


def manifest():
    dependencies = [HERE / 'study.py', HERE / 'grading.md', HERE / 'local_probe.py', HERE / 'input-pins.json',
                    HERE / 'prospective-labels.json', HERE.parent / 'questions.json',
                    HERE.parent / 'birthday-house-oracle.json', trace.LABELS,
                    HERE.parent / 'behavior-trace/replay.py', MATCHED / 'capture.py',
                    MATCHED / 'blind.py', MATCHED / 'collect.py', MATCHED / 'check_private.py',
                    ROOT / 'benchmarks/native_trial.py', ROOT / 'benchmarks/visible_tokens.py']
    return dict(version=1, status='prospective; no live results', base='33ae095e1eb529b194b3569b947c13168188459d',
        source_revision=SOURCE_REV, source_tree=SOURCE_TREE, release_sha256=BINARY,
        client=VERSION, model=MODEL, effort='low', tasks=tasks(), roster=roster(),
        client_profile='Isolated private client home and one source-scoped network-disabled shell sandbox.',
        primary_slots=27, comparator_slots=9, attempts_per_condition=3, max_launches_per_slot=1,
        deadline_seconds=100, configured_context=500000, token_limit=None, money_limit=None,
        budget_limit='Equal wall deadline and context; no hard token or money cap. Unknown usage stays null.',
        state='Cold process, isolated empty cache/index and fresh source export per slot; edited is a separate export.',
        prompts={task: {arm: prompt(task, arm) for arm in (*ARMS, 'jcodemunch')} for task in TASKS},
        commands={task: {arm: command(task, arm, 'CORPUS', 'BINARY', 'CACHE', 'ANSWER')
                        for arm in (*ARMS, 'jcodemunch')} for task in TASKS},
        comparator=dict(client='jcodemunch-mcp 1.108.501', identity_mode='local', use_ai_summaries=False,
            storage_env='CODE_INDEX_PATH',
            index_command=comparator_command('CORPUS', 'CACHE') +
                ['index', '--no-ai-summaries', '--identity-mode', 'local', 'CORPUS'],
            preparation='Isolated index before client launch; record index seconds/bytes/config/scope/tools separately. Never silently omit unsupported operations.',
            status='not run; controller must retain package/environment digest and advertised tool receipt'),
        tokenizer=dict(package='tiktoken', version=visible_tokens.TOKENIZER_VERSION, encoding=visible_tokens.ENCODING),
        dependency_sha256={str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in dependencies},
        decision='No readiness claim without independently sealed grades and protocol audits for every slot. Compare per-task/arm quality and all-attempt cost; retain zero adoption and every failure. Inconclusive keeps native workflow.',
        reversal='Reject adoption if available does not use Astrograph naturally, any wrong-source success passes, grounded rate falls, or jointly grounded savings disappear when failed attempts are included. Require held-out replication before generalization.',
        unknown_counters=UNKNOWN_COUNTERS,
        historical_evidence=['benchmarks/frontend-lab/scoped-client/README.md',
                             'benchmarks/frontend-lab/native-repeat.md'])


def verify_freeze():
    frozen = read(HERE / 'manifest.json')
    require(frozen == manifest(), 'freeze differs from code, labels or protocol; controller must refreeze before dispatch')
    return frozen


def verify_sources(original, edited):
    """Verify every original file and every edited delta; no source is copied into this repo."""
    import subprocess
    entries = subprocess.check_output(['git', 'ls-tree', '-rz', SOURCE_REV], cwd=original)
    expected = {}
    for entry in entries.split(b'\0'):
        if entry:
            metadata, name = entry.decode().split('\t', 1)
            expected[name] = metadata.split()[2]
    tree = subprocess.check_output(['git', 'rev-parse', SOURCE_REV+'^{tree}'], cwd=original).decode().strip()
    require(tree == SOURCE_TREE, 'wrong source tree')
    all_tasks = tasks()
    summaries = {}
    for kind, root in (('original', original), ('edited', edited)):
        changes = {f['path']: f['blob'] for f in all_tasks['birthday-edited']['facts']} if kind == 'edited' else {}
        pinned = dict(expected, **changes)
        actual = {p.relative_to(root).as_posix(): p for p in root.rglob('*')
                  if p.is_file() and '.git' not in p.relative_to(root).parts}
        require(actual.keys() == pinned.keys(), 'source export paths differ')
        for path, digest in pinned.items():
            require(not actual[path].is_symlink() and blob(actual[path].read_bytes()) == digest,
                    'source blob mismatch: '+path)
        for task, label in all_tasks.items():
            if task == 'birthday-edited' and kind != 'edited' or task == 'birthday-original' and kind != 'original':
                continue
            for fact in label['facts']:
                data = actual[fact['path']].read_bytes()
                require(blob(data) == fact['blob'], 'label blob mismatch')
                if 'bytes' in fact:
                    first, last = fact['lines']
                    lines = data.splitlines(keepends=True)
                    require([sum(map(len, lines[:first-1])), sum(map(len, lines[:last]))-1] == fact['bytes'],
                            'label coordinates differ')
        summaries[kind] = dict(files=len(pinned), manifest_sha256=sha(json.dumps(pinned, sort_keys=True).encode()))
    return summaries


def private_directory(path):
    path = Path(path).resolve()
    require(path.is_relative_to(Path('/private/tmp')) and path.is_dir() and
            not path.stat().st_mode & 0o077, 'require a private 0700 directory under /private/tmp')
    return path


def prepare(private, original, edited, binary):
    """Export isolated inputs and command plans, without starting clients or indexers."""
    verify_freeze()
    pins = verify_sources(original, edited)
    require(sha(binary.read_bytes()) == BINARY, 'binary differs from freeze')
    private = private.resolve()
    require(private.is_relative_to(Path('/private/tmp')) and not private.exists(), 'require new private output')
    private.mkdir(mode=0o700)
    (private / 'roster').mkdir()
    for row in roster():
        directory = private / 'roster' / f"slot-{row['slot']}"
        directory.mkdir(mode=0o700)
        source = edited if row['task'] == 'birthday-edited' else original
        shutil.copytree(source, directory / 'corpus', ignore=shutil.ignore_patterns('.git'))
        (directory / 'cache').mkdir()
        write(directory / 'plan.json', dict(**row, manifest_sha256=sha((HERE / 'manifest.json').read_bytes()),
            binary_sha256=BINARY, source_pin=pins['edited' if row['task'] == 'birthday-edited' else 'original'],
            argv=command(row['task'], row['arm'], directory / 'corpus', binary,
                         directory / 'cache', directory / 'answer')))
    write(private / 'preparation.json', dict(status='not launched', slots=36, source_pins=pins))


@contextmanager
def client_environment(directory):
    catalog = directory.parent.parent / 'models.json'
    require(sha(catalog.read_bytes()) == read(HERE / 'input-pins.json')['model_catalog_sha256'],
            'model catalog differs from freeze')
    profile = directory / 'client-config'
    profile.mkdir(mode=0o700)
    shutil.copyfile(catalog, profile / 'models.json')
    auth = profile / 'auth.json'
    saved_auth = Path.home() / '.codex' / 'auth.json'
    require(saved_auth.is_file(), 'existing CLI sign-in is required')
    auth.symlink_to(saved_auth)
    env = {k: v for k, v in os.environ.items()
           if k not in ('CODEX_THREAD_ID', 'CODEX_SESSION_ID', 'CODEX_TOOL_CALL_ID', 'CODEX_CI')}
    env.update(CODEX_HOME=str(profile), CODEX_ROLLOUT_TRACE_ROOT=str(directory / 'traces'))
    try:
        yield env
    finally:
        auth.unlink()


def run_slot(private, slot, binary):
    """Controller entry point: exclusive one-shot reservation, bounded process, retained failure."""
    private = private_directory(private)
    frozen = verify_freeze()
    require(type(slot) is int and 1 <= slot <= 36, 'invalid slot')
    row = roster()[slot-1]
    directory = private / 'roster' / f'slot-{slot}'
    plan = read(directory / 'plan.json')
    expected = command(row['task'], row['arm'], directory / 'corpus', binary,
                       directory / 'cache', directory / 'answer')
    require(plan['argv'] == expected and plan['manifest_sha256'] == sha((HERE / 'manifest.json').read_bytes()),
            'command plan differs from freeze')
    # Never clear this reservation, even when setup or process creation fails.
    with (directory / 'dispatch-reservation.json').open('x') as reserved:
        json.dump(dict(slot=slot, manifest_sha256=plan['manifest_sha256']), reserved)
    launched = False
    try:
        require(sha(binary.read_bytes()) == BINARY, 'binary differs from freeze')
        require(subprocess.check_output(['codex', '--version'], text=True).strip() == VERSION, 'client version differs')
        require(sha(Path(shutil.which('codex')).resolve().read_bytes()) ==
                read(HERE / 'input-pins.json')['client_executable_sha256'], 'client executable differs')
        exported = list((directory / 'corpus').rglob('*'))
        require(not any(p.is_symlink() for p in exported), 'prepared corpus contains symlink')
        files = {p.relative_to(directory / 'corpus').as_posix(): blob(p.read_bytes())
                 for p in exported if p.is_file()}
        require(len(files) == plan['source_pin']['files'] and
                sha(json.dumps(files, sort_keys=True).encode()) == plan['source_pin']['manifest_sha256'],
                'prepared corpus changed')
        if row['arm'] == 'jcodemunch':
            # Setup time is separate from the identical provider-client deadline.
            require(subprocess.check_output(['jcodemunch-mcp', '--version'], text=True).strip() ==
                    frozen['comparator']['client'], 'comparator version differs')
            executor = comparator_command(directory / 'corpus', directory / 'cache')
            executable = Path(executor[-1])
            record, = executable.parent.parent.glob('lib/python*/site-packages/jcodemunch_mcp-*.dist-info/RECORD')
            pins = read(HERE / 'input-pins.json')
            require(sha(executable.read_bytes()) == pins['comparator_launcher_sha256'] and
                    sha(record.read_bytes()) == pins['comparator_distribution_record_sha256'],
                    'comparator executable or distribution record differs')
            setup = executor + ['index', '--no-ai-summaries', '--identity-mode', 'local', str(directory / 'corpus')]
            started = time.monotonic()
            with (directory / 'index.stdout').open('wb') as out, (directory / 'index.stderr').open('wb') as err:
                indexed = subprocess.run(setup, cwd=directory / 'corpus', stdout=out, stderr=err,
                    env={**os.environ, **comparator_env(directory / 'cache')}, timeout=100)
            write(directory / 'index.json', dict(seconds=time.monotonic()-started,
                process_status=indexed.returncode, ai_summaries=False, identity_mode='local',
                bytes=sum(p.stat().st_size for p in (directory / 'cache').rglob('*') if p.is_file())))
            require(indexed.returncode == 0 and read(directory / 'index.stdout').get('success') is True,
                    'comparator setup failed')
        write(directory / 'launch.json', dict(slot=slot, argv=expected, manifest_sha256=plan['manifest_sha256'],
              host=platform.platform(), load=os.getloadavg(), source_pin=plan['source_pin'],
              started_unix_ns=time.time_ns()))
        launched = True
        started = time.monotonic()
        status, timed_out = None, False
        with (directory / 'events').open('wb') as out, (directory / 'stderr').open('wb') as err:
            try:
                with client_environment(directory) as env:
                    child = subprocess.Popen(expected, cwd=directory / 'corpus', stdout=out, stderr=err,
                        start_new_session=True, env=env)
                    try:
                        child.wait(timeout=frozen['deadline_seconds'])
                    except subprocess.TimeoutExpired:
                        timed_out = True
                        try:
                            os.killpg(child.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        child.wait()
                    status = child.returncode
            finally:
                write(directory / 'exit.json', dict(process_status=status, timeout=timed_out,
                      seconds=time.monotonic()-started, completed_unix_ns=time.time_ns()))
        write(directory / 'terminal.json', dict(state='timeout' if timed_out else 'completed' if status == 0 else 'failed'))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        # Diagnostics are private; no exception triggers a replacement attempt.
        write(directory / 'terminal.json', dict(state='failed' if launched else 'not_launched',
              reason=str(error), source='controller run-slot'))
        raise


def trace_observations(directory, encoder):
    """Reuse accounting, but retain the new model and all source-tool names accurately."""
    _, _, portable, _ = prior_collect.observations(directory, encoder)
    bundle, = (directory / 'traces').glob('trace-*')
    requests, calls = [], {}
    for line in (bundle / 'trace.jsonl').read_bytes().splitlines():
        event = json.loads(line)['payload']
        if event['type'] == 'inference_started':
            request = prior_collect.checked_payload(bundle, event['request_payload'], 'inference_request')
            requests.append(dict(model=request.get('model'), effort=request.get('reasoning', {}).get('effort')))
        elif event['type'] == 'tool_call_started':
            invocation = prior_collect.checked_payload(bundle, event['invocation_payload'], 'tool_invocation')
            namespace, name = invocation.get('tool_namespace'), invocation.get('tool_name')
            tool = ('astrograph.' if namespace == 'mcp__astrograph' else
                    'jcodemunch.' if namespace == 'mcp__jcodemunch' else '') + str(name)
            calls[event['tool_call_id']] = dict(tool=tool, outcome=None)
        elif event['type'] == 'tool_call_ended' and event['tool_call_id'] in calls:
            delivery = prior_collect.checked_payload(bundle, event['result_payload'], 'tool_result')
            result = delivery.get('value')
            outcome = None
            if isinstance(result, dict):
                if type(result.get('exit_code')) is int:
                    outcome = 'ok' if result['exit_code'] == 0 else 'failed'
                elif isinstance(result.get('content'), list):
                    outcome = 'failed' if result.get('isError') else 'ok'
            elif isinstance(delivery.get('response_item'), dict):
                output = delivery['response_item'].get('output')
                if isinstance(output, str):
                    exit_status = re.search(r'Process exited with code (-?\d+)', output)
                    if exit_status:
                        outcome = 'ok' if int(exit_status[1]) == 0 else 'failed'
            calls[event['tool_call_id']]['outcome'] = outcome
    return requests, list(calls.values()), portable


def collect(private, binary, encoder):
    """Local-only reduction. Independent audits remain required, never inferred from flags."""
    private_directory(private)
    verify_freeze()
    require(sha(binary.read_bytes()) == BINARY, 'binary differs from freeze')
    mapping = read(private / 'blind-map.json')
    audits = read(private / 'source-audit.json')
    results = []
    for row in roster():
        directory = private / 'roster' / f"slot-{row['slot']}"
        launched = (directory / 'launch.json').is_file()
        record = dict(**row, blind=mapping[str(row['slot'])], launched=launched,
            answer=(directory / 'answer').read_text() if (directory / 'answer').is_file() else '',
            process_status=None, timeout=None, seconds=None, usage_observations=[],
            event_stream_complete=False, final_usage_observed=False, calls=None, portable=None,
            protocol_verified=False, sources={})
        if launched:
            launch = read(directory / 'launch.json')
            expected = command(row['task'], row['arm'], directory / 'corpus', binary,
                               directory / 'cache', directory / 'answer')
            require(launch['argv'] == expected and launch['slot'] == row['slot'] and
                    launch['manifest_sha256'] == sha((HERE / 'manifest.json').read_bytes()), 'launch differs from freeze')
            if (directory / 'exit.json').is_file():
                receipt = read(directory / 'exit.json')
                record.update({k: receipt[k] for k in ('process_status', 'timeout', 'seconds')})
                usage = native_trial.summary('codex', dict(id=row['task'], revision=SOURCE_REV),
                    row['slot'], directory, record['process_status'], record['seconds'], VERSION)
                record.update({k: usage[k] for k in ('usage_observations', 'event_stream_complete', 'final_usage_observed')})
            try:
                requests, calls, portable = trace_observations(directory, encoder)
                record.update(calls=calls, portable=portable, turns=len(requests))
                audit = audits.get(str(row['slot']), {})
                record['protocol_verified'] = (bool(requests) and all(
                    r == dict(model=MODEL, effort='low') for r in requests) and
                    all(audit.get(k) is True for k in ('source_scope', 'source_in_view', 'wrapper_clean',
                        'tool_inventory_verified', 'client_binary_verified', 'source_export_verified')) and
                    not portable['omissions'])
            except (OSError, ValueError, KeyError, TypeError):
                record['trace_error'] = 'missing or malformed trace'
        record['resources'] = dict(index=read(directory / 'index.json') if (directory / 'index.json').is_file() else None,
                                   peak_memory=None, warm_query_latency=None, edit_to_visible_latency=None)
        paths = {f['path'] for f in tasks()[row['task']]['facts']}
        try:
            payload = json.loads(record['answer'])
            claims = payload.get('claims', [payload])
            paths.update(c['path'] for claim in claims for c in claim.get('citations', []) if isinstance(c.get('path'), str))
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
        for path in paths:
            candidate = directory / 'corpus' / path
            if candidate.resolve().is_relative_to((directory / 'corpus').resolve()) and candidate.is_file() and not candidate.is_symlink():
                record['sources'][path] = candidate.read_bytes().decode('utf-8')
        results.append(record)
    return results


def blind_export(private, destination):
    """Validate complete terminal receipts before creating any reviewer packet."""
    rows = roster()
    records = []
    for row in rows:
        directory = private / 'roster' / f"slot-{row['slot']}"
        require((directory / 'terminal.json').is_file(), 'unfinished roster')
        receipt = read(directory / 'terminal.json')
        require(receipt.get('state') in ('completed', 'failed', 'timeout', 'not_launched'), 'unfinished roster')
        answer = (directory / 'answer').read_text() if (directory / 'answer').is_file() else ''
        records.append((row, answer))
    private_directory(private)
    require(not destination.exists() and not (private / 'blind-map.json').exists(), 'blind export already exists')
    destination.mkdir(mode=0o700)
    mapping = {}
    for row, answer in records:
        opaque = secrets.token_hex(16)
        mapping[str(row['slot'])] = opaque
        # Task identity is necessary for source grading; condition/order/cost/tool use stay private.
        write(destination / (opaque+'.json'), dict(id=opaque, task=row['task'], answer=answer,
              answer_sha256=sha(answer.encode()), label=tasks()[row['task']]))
    write(private / 'blind-map.json', mapping)
    shutil.copyfile(HERE / 'grading.md', destination / 'grading.md')


def rate(rows, unit):
    values = [r[unit] for r in rows]
    for value in values:
        require(value is None or type(value) in (int, float) and math.isfinite(value) and value >= 0,
                'invalid nonnegative cost')
    successes = sum(r['quality']['grounded'] for r in rows)
    total = None if any(v is None for v in values) else sum(values)
    reason = 'incomplete numerator' if total is None else 'zero grounded successes' if successes == 0 else None
    known = [v for v in values if v is not None]
    return dict(total=total, observed_sum=sum(known), unknown_attempts=len(values)-len(known),
                per_grounded=None if reason else total/successes, reason=reason,
                median=statistics.median(known) if known else None,
                range=[min(known), max(known)] if known else None)


def grade(row, judgment, label):
    require(judgment['answer_sha256'] == sha(row['answer'].encode()), 'answer differs from blind review')
    require(set(judgment['facts']) == {f['id'] for f in label['facts']}, 'missing independent facts')
    require(type(judgment['unsupported_material_claim']) is bool, 'missing unsupported-claim judgment')
    require(judgment['abstention'] in ('none', 'justified', 'unjustified'), 'missing abstention judgment')
    try:
        answer = json.loads(row['answer'])
        if label['format'] == 'canvas':
            strict = (isinstance(answer, dict) and set(answer) == {'answer', 'citations'}
                      and isinstance(answer['answer'], str) and isinstance(answer['citations'], list)
                      and len(answer['citations']) == 4)
            claims = [dict(text=answer.get('answer'), citations=answer.get('citations', []))] if strict else []
        else:
            strict = (isinstance(answer, dict) and set(answer) == {'claims'}
                      and isinstance(answer['claims'], list) and bool(answer['claims']))
            claims = answer['claims'] if strict else []
        strict = strict and all(isinstance(c, dict) and set(c) == {'text', 'citations'} and
                 isinstance(c['text'], str) and bool(c['text'].strip()) and isinstance(c['citations'], list) for c in claims)
    except (ValueError, KeyError, TypeError, AttributeError):
        strict = False
        claims = []
    if not strict:
        claims = []
    checked = []
    citation_count = valid_count = 0
    for claim in claims if strict else []:
        covered = set()
        for citation in claim['citations']:
            citation_count += 1
            fields = {'path', 'start', 'end', 'excerpt'} if label['format'] == 'canvas' else {'path', 'start', 'end'}
            valid = isinstance(citation, dict) and set(citation) == fields
            if valid:
                path, first, last = (citation[k] for k in ('path', 'start', 'end'))
                source = row['sources'].get(path) if isinstance(path, str) else None
                valid = (isinstance(source, str) and type(first) is int and type(last) is int
                         and 1 <= first <= last <= len(source.splitlines()) and
                         last-first < label.get('max_excerpt_lines', len(source.splitlines())))
                if valid and label['format'] == 'canvas':
                    valid = last-first < 8 and citation['excerpt'] == '\n'.join(source.splitlines()[first-1:last])
                if valid:
                    covered.update((path, line) for line in range(first, last+1))
                    valid_count += 1
            if not valid:
                strict = False
        checked.append(covered)
    checks = {}
    for fact in label['facts']:
        vote = judgment['facts'][fact['id']]
        require(type(vote['correct']) is bool and isinstance(vote['claims'], list), 'bad independent fact vote')
        covered = set()
        for index in vote['claims']:
            require(type(index) is int and 0 <= index < len(checked), 'unknown supporting claim')
            covered.update(checked[index])
        source = row['sources'].get(fact['path'])
        identity = isinstance(source, str) and blob(source.encode()) == fact['blob']
        first, last = fact['lines']
        checks[fact['id']] = dict(correct=vote['correct'], source_complete=identity and
            {(fact['path'], line) for line in range(first, last+1)} <= covered)
    all_facts = all(c['correct'] for c in checks.values())
    complete = all(c['source_complete'] for c in checks.values())
    historical = strict and complete and (answer.get('answer') == label['expected_answer'] if label['format'] == 'canvas' else all_facts)
    protocol = row.get('protocol_verified') is True
    grounded = (strict and historical and all_facts and complete and not judgment['unsupported_material_claim']
                and row['launched'] and row['process_status'] == 0 and row['timeout'] is False and protocol)
    return dict(grounded=grounded, strict_format=strict, historical_strict=historical,
                facts=checks, facts_correct=sum(c['correct'] for c in checks.values()), fact_count=len(checks),
                evidence_covered=sum(c['source_complete'] for c in checks.values()),
                citations_valid=valid_count, citations_total=citation_count,
                abstention=judgment['abstention'],
                unsupported_material_claim=judgment['unsupported_material_claim'], protocol_verified=protocol)


def report(rows, judgments):
    require([{k: r[k] for k in planned} for r, planned in zip(rows, roster())] == roster()
            and len(rows) == len(roster()), 'incomplete or altered frozen roster')
    require(len({r['blind'] for r in rows}) == len(rows) and
            set(judgments) == {r['blind'] for r in rows}, 'missing or duplicated blind judgments')
    scored = []
    for row in rows:
        require(type(row['launched']) is bool, 'invalid launch state')
        require(row['process_status'] is None or type(row['process_status']) is int, 'invalid process status')
        require(row['timeout'] is None or type(row['timeout']) is bool, 'invalid timeout state')
        if not row['launched']:
            require(row['process_status'] is None and row['seconds'] is None and
                    not row['usage_observations'], 'unlaunched slot has cost or process observations')
        normalized = native_trial.normalized_tokens(dict(row, client='codex', version=VERSION))
        # For a failed process the shared normalizer conservatively returns unknown, never zero.
        quality = grade(row, judgments[row['blind']], tasks()[row['task']])
        calls = row.get('calls')
        known_calls = isinstance(calls, list)
        tools = [c['tool'] for c in calls] if known_calls else None
        astro = [t for t in tools if t.startswith('astrograph.')] if known_calls else None
        scored.append({**{k: row[k] for k in roster()[row['slot']-1]}, 'quality': quality,
            'launched': row['launched'], 'tokens': normalized['total'] if normalized else None,
            'provider_subsets': normalized, 'seconds': row['seconds'],
            'first_tool': tools[0] if tools else None, 'tool_sequence': tools,
            'astrograph_calls': len(astro) if astro is not None else None,
            'failed_calls': sum(c.get('outcome') == 'failed' for c in calls) if known_calls else None,
            'fallback_reads': sum(t in ('exec_command', 'write_stdin') for t in tools[tools.index(astro[0])+1:]) if astro else 0 if known_calls else None,
            'turns': row.get('turns'), 'portable': row.get('portable'),
            'resources': row.get('resources')})
    slices = []
    for task in TASKS:
        for arm in (*ARMS, 'jcodemunch'):
            group = [r for r in scored if r['task'] == task and r['arm'] == arm]
            q = [r['quality'] for r in group]
            slices.append(dict(task=task, arm=arm, source_revision=SOURCE_REV,
                edit_state='edited' if task == 'birthday-edited' else 'original',
                attempts=len(group), launched=sum(r['launched'] for r in group),
                grounded=sum(x['grounded'] for x in q), unobserved=sum(not r['launched'] for r in group),
                failed=sum(r['launched'] and not r['quality']['grounded'] for r in group),
                abstentions={kind: sum(x['abstention'] == kind for x in q) for kind in ('justified', 'unjustified')},
                strict_passes=sum(x['historical_strict'] for x in q),
                factual_accuracy=dict(correct=sum(x['facts_correct'] for x in q), total=sum(x['fact_count'] for x in q)),
                citation_validity=dict(valid=sum(x['citations_valid'] for x in q), total=sum(x['citations_total'] for x in q)),
                evidence_coverage=dict(covered=sum(x['evidence_covered'] for x in q), total=sum(x['fact_count'] for x in q)),
                format_passes=sum(x['strict_format'] for x in q),
                zero_astrograph_use=sum(r['astrograph_calls'] == 0 for r in group),
                unknown_adoption=sum(r['astrograph_calls'] is None for r in group),
                tokens=rate(group, 'tokens'), seconds=rate(group, 'seconds')))
    pairs = []
    for task in TASKS:
        for arm in ('available', 'directed', 'jcodemunch'):
            joint = []
            for repetition in range(1, 4):
                a = next(r for r in scored if r['task'] == task and r['arm'] == 'native' and r['repetition'] == repetition)
                b = next(r for r in scored if r['task'] == task and r['arm'] == arm and r['repetition'] == repetition)
                if a['quality']['grounded'] and b['quality']['grounded']:
                    joint.append({unit: b[unit]-a[unit] if a[unit] is not None and b[unit] is not None else None
                                  for unit in ('tokens', 'seconds')})
            pairs.append(dict(task=task, arm=arm, jointly_grounded=len(joint), differences=joint,
                medians={unit: statistics.median([r[unit] for r in joint])
                         if joint and all(r[unit] is not None for r in joint) else None for unit in ('tokens', 'seconds')}))
    return dict(status='consistency-only; controller independent verification required', attempts=scored,
                slices=slices, paired=pairs, unknown_counters=UNKNOWN_COUNTERS,
                decision='No live study decision is certified by this reducer.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('freeze')
    sub.add_parser('check-freeze')
    sources = sub.add_parser('verify-sources')
    sources.add_argument('original', type=Path)
    sources.add_argument('edited', type=Path)
    preparation = sub.add_parser('prepare')
    for name in ('private', 'original', 'edited', 'binary'):
        preparation.add_argument(name, type=Path)
    collection = sub.add_parser('collect')
    for name in ('private', 'binary', 'output'):
        collection.add_argument(name, type=Path)
    dispatch = sub.add_parser('run-slot', help='controller only; starts one live slot, never retries')
    dispatch.add_argument('private', type=Path)
    dispatch.add_argument('slot', type=int)
    dispatch.add_argument('binary', type=Path)
    blind = sub.add_parser('blind')
    blind.add_argument('private', type=Path)
    blind.add_argument('destination', type=Path)
    score = sub.add_parser('report')
    score.add_argument('observations', type=Path)
    score.add_argument('judgments', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'freeze':
            write(HERE / 'manifest.json', manifest())
            print('Prospective manifest written; no provider dispatch.')
        elif args.action == 'check-freeze':
            verify_freeze()
            print('Prospective freeze matches; 27 primary and 9 separate comparator slots. No live evidence.')
        elif args.action == 'verify-sources':
            print(json.dumps(verify_sources(args.original.resolve(), args.edited.resolve()), indent=2))
        elif args.action == 'prepare':
            prepare(args.private.resolve(), args.original.resolve(), args.edited.resolve(), args.binary.resolve())
        elif args.action == 'run-slot':
            run_slot(args.private.resolve(), args.slot, args.binary.resolve())
            state = read(args.private / 'roster' / f'slot-{args.slot}' / 'terminal.json')['state']
            return 0 if state == 'completed' else 1
        elif args.action == 'collect':
            from importlib.metadata import version
            import tiktoken
            require(version('tiktoken') == visible_tokens.TOKENIZER_VERSION, 'wrong tokenizer')
            private = private_directory(args.private)
            require(args.output.resolve().is_relative_to(private), 'raw observations must remain private')
            write(args.output, collect(private, args.binary.resolve(), tiktoken.get_encoding(visible_tokens.ENCODING)))
        elif args.action == 'blind':
            verify_freeze()
            blind_export(args.private.resolve(), args.destination.resolve())
        else:
            verify_freeze()
            print(json.dumps(report(read(args.observations), read(args.judgments)), indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print('STOP: '+str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
