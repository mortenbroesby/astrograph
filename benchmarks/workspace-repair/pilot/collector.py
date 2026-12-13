"""Owner-only, ordered live dispatch into fresh device-local disposable stages."""
from contextlib import ExitStack, contextmanager
import fcntl
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import stat
import subprocess
import time

import controls
import host_capture as host
import stock
from compare import digest, require
from observation import answer_record, first_request, trace_record, usage
from plan import (BUDGET, CLAIM, DEADLINE, VERSION, bind_local_commit, implementation_pin,
                  live_pins, now_ms, private, read, verify_publication)

FILE_BOUND = 256 * 1024
ANSWER_BOUND = 8 * 1024 * 1024


def slot_directory(pilot, arm):
    return pilot / f'slot-{host.ARMS.index(arm) + 1}'


def next_arm(pilot):
    require(not (pilot / 'stop.json').exists(), 'pilot stopped')
    previous = []
    remaining = []
    for arm in host.ARMS:
        slot = slot_directory(pilot, arm)
        if not slot.exists():
            remaining.append(arm)
            continue
        require(not remaining and (slot / 'reservation.json').is_file(), 'reservation order')
        terminal = read(slot / 'terminal.json')
        require(terminal['arm'] == arm and terminal['valid'] is True, 'earlier slot invalid or unresolved')
        previous.append(arm)
    require(remaining, 'all slots consumed')
    return remaining[0], previous


@contextmanager
def existing_login(home):
    # This symlink is scoped to the native client. Host and adapter sandboxes
    # deny its directory and the target. No credential bytes enter the collector.
    existing = Path.home() / '.codex/auth.json'
    require(existing.is_file(), 'existing CLI login required')
    link = home / 'auth.json'
    link.symlink_to(existing)
    try:
        yield
    finally:
        link.unlink(missing_ok=True)


def safe_bytes(path, limit):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        detail = os.fstat(stream.fileno())
        require(stat.S_ISREG(detail.st_mode) and detail.st_nlink == 1 and detail.st_size <= limit,
                'unsafe or oversized artifact')
        data = stream.read(limit + 1)
        require(len(data) <= limit, 'unsafe or oversized artifact')
        return data


def collect_sources(root, current):
    allowed_link = root / controls.LINK
    require(allowed_link.is_symlink() and allowed_link.resolve() == root / 'packages/quote',
            'changed local package placement')
    entries = {p.relative_to(root).as_posix() for p in root.rglob('*')
               if (p.is_file() or p.is_symlink()) and '.git' not in p.relative_to(root).parts}
    after = {}
    for name in current:
        path = root / name
        require(path.resolve(strict=False).is_relative_to(root)
                and all(not parent.is_symlink() for parent in path.parents if parent.is_relative_to(root)),
                'unsafe fixture source path')
        if not path.exists() and not path.is_symlink():
            continue
        after[name] = safe_bytes(path, FILE_BOUND)
    return after, sorted(entries - current.keys() - {controls.LINK})


def plan_stage(stack, descriptor, arm, current, inputs, staging):
    workspace = host.local_path(Path(descriptor['workspace']), '/private/var/tmp')
    session = Path(descriptor['home']).parent
    scratch = host.local_path(session.parent, '/private/tmp')
    require(session.name == 'session' and Path(descriptor['home']) == session / 'home', 'frozen stage paths')
    denied = [workspace.with_name(workspace.name + f'-peer-{index}') for index in range(2)] + [scratch / 'verification']
    require(descriptor['denied'] == list(map(str, denied)), 'frozen peer paths')
    host.owned_folder(stack, workspace)
    host.owned_folder(stack, scratch)
    host.owned_folder(stack, session)
    for path in denied:
        host.owned_folder(stack, path)
        (path / 'private-sentinel').write_text('isolated-probe-sentinel\n', encoding='utf-8')
    trial = host.Plan(arm, session, workspace, tuple(denied))
    for path in (trial.home, trial.cache, trial.bin):
        path.mkdir(mode=0o700)
    staging['cache'] = str(trial.cache)
    for name in ('node', 'rg', 'astrograph') if arm == 'cli' else ('node', 'rg'):
        shutil.copy2(inputs[name], trial.bin / name)
        require(stock.file_digest(trial.bin / name) == stock.file_digest(inputs[name]), 'staged binary differs')
    original, _ = controls.fixture()
    host.fixture(trial, original, current)
    require(host.snapshot(trial, current) == descriptor['before'], 'live source selection differs')
    command, env, adapter, _, prep = host.args_env(trial, inputs, {'watchfiles': inputs['watchfiles']})
    staging['preparation'] = prep
    require(command == descriptor['command'] and digest(env) == descriptor['environment_sha256'],
            'live launch descriptor differs')
    require(host.adapter_probe(trial, adapter) == descriptor['adapter_probe'], 'live adapter isolation differs')
    return trial, command, env, prep


def check_trace_ready(path, slot, started_ms):
    # Native writers can append a log line and its referenced payload at
    # different times. Only an unclosed tail or absent/partial payload waits.
    lines = path.read_bytes().split(b'\n')
    entries = [stock.parse(line)['payload'] for line in lines[:-1]]
    first = next((event for event in entries if event['type'] == 'inference_started'), None)
    if first is None:
        return False
    prerequisites = [event for event in entries if event.get('event_type') in ('session_configured', 'turn_started')]
    if len(prerequisites) < 2:
        return False
    references = [first['request_payload'], *(event['event_payload'] for event in prerequisites)]
    for ref in references:
        relative = Path(ref['path'])
        require(relative.parent == Path('payloads') and relative.suffix == '.json'
                and relative.stem.isdecimal(), 'native trace payload path')
        payload = path.parent / relative
        if not payload.exists():
            return False
        require(payload.is_file() and not payload.is_symlink() and not payload.parent.is_symlink(),
                'native trace payload file')
        raw = payload.read_bytes().strip()
        if not raw:
            return False
        try:
            stock.parse(raw)
        except json.JSONDecodeError:
            if raw.startswith(b'{') and not raw.endswith(b'}'):
                return False
            raise
    first_request(path.parent, entries, slot, started_ms, now_ms())
    return True


def kill_group(child):
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def run_client(slot, trial, command, env, directory, started_ms):
    with (directory / 'events.jsonl').open('xb') as out, (directory / 'stderr.log').open('xb') as err:
        started = time.monotonic_ns()
        try:
            child = subprocess.Popen(command, cwd=trial.root, env=env, stdin=subprocess.DEVNULL,
                                     stdout=out, stderr=err, start_new_session=True)
        except OSError:
            return 'launch-error', None, time.monotonic_ns() - started
        reason = None
        checked = False
        try:
            while child.poll() is None:
                elapsed = (time.monotonic_ns() - started) / 1e9
                if elapsed >= DEADLINE:
                    reason = 'timeout'
                    break
                if not checked:
                    paths = list((trial.run / 'trace').glob('trace-*/trace.jsonl'))
                    if paths:
                        try:
                            require(len(paths) == 1, 'multiple live traces')
                            checked = check_trace_ready(paths[0], slot, started_ms)
                        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError):
                            reason = 'launch-parity'
                            break
                time.sleep(min(0.05, DEADLINE - elapsed))
        except KeyboardInterrupt:
            reason = 'interrupted'
        finally:
            ended = time.monotonic_ns()
            kill_group(child)
            status = child.wait()
    return reason or ('completed' if status == 0 else 'client-error'), status, ended - started


def copy_trace(trial, directory):
    paths = list((trial.run / 'trace').glob('trace-*/trace.jsonl'))
    if len(paths) != 1:
        return None
    bundle = paths[0].parent
    require(not bundle.is_symlink() and not any(p.is_symlink() for p in bundle.rglob('*')), 'linked trace bundle')
    return Path(shutil.copytree(bundle, directory / 'trace')) / 'trace.jsonl'


def write_stop(pilot, arm, reason, publication, owner=None, costs=None):
    path = pilot / 'stop.json'
    if not path.exists():
        host.write_json(path, {'version': VERSION, 'arm': arm, 'reason': reason, 'at_ms': now_ms(),
                               'freeze_sha256': publication['freeze_sha256'], 'owner': owner, 'costs': costs})


def owner_ok(path, arm, publication):
    owner = read(private(path))
    require(owner.get('version') == VERSION and owner.get('claim') == CLAIM and owner.get('arm') == arm
            and owner.get('freeze_sha256') == publication['freeze_sha256']
            and owner.get('publication_sha256') == publication['publication_sha256']
            and owner.get('approved') is True and isinstance(owner.get('owner_thread'), str)
            and owner['owner_thread'].strip() and type(owner.get('approved_at_ms')) is int
            and publication['at_ms'] + 1000 <= owner['approved_at_ms'] <= now_ms(), 'owner dispatch authorization')
    return owner


def dispatch(args):
    pilot = private(args.pilot, exact=True)
    require(pilot.is_dir() and not pilot.is_symlink(), 'private pilot directory')
    plan, publication = verify_publication(pilot, args.freeze, private(args.publication))
    bind_local_commit(args.freeze, publication['commit'])
    owner = owner_ok(args.owner_dispatch, args.arm, publication)
    require(plan['implementation_sha256'] == implementation_pin(), 'reviewed implementation changed')
    with (pilot / 'dispatch.lock').open('a') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        arm, _ = next_arm(pilot)
        require(arm == args.arm, 'requested slot is out of order')
        return dispatch_one(pilot, arm, plan, publication, owner)


def dispatch_one(pilot, arm, plan, publication, owner):
    slot = plan['slots'][arm]
    directory = slot_directory(pilot, arm)
    _, current = controls.fixture()
    stage_started = time.monotonic_ns()
    staging = {}
    with ExitStack() as stack:
        try:
            inputs = live_pins(plan['paths'], plan['pins'])
            trial, command, env, prep = plan_stage(stack, slot['descriptor'], arm, current, inputs, staging)
            stack.enter_context(existing_login(trial.home))
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError, subprocess.SubprocessError) as error:
            reason = public_reason(error, 'pre-dispatch launch gate')
            costs = {'staging_ns': time.monotonic_ns() - stage_started,
                     'preparation': staging.get('preparation'),
                     'cache_after_bytes': host.cache_size(Path(staging['cache'])) if 'cache' in staging else None}
            write_stop(pilot, arm, reason, publication, owner, costs)
            return {'arm': arm, 'disposition': 'stopped', 'boundary': reason, 'dispatched': False}

        directory.mkdir(mode=0o700)
        started_ms = now_ms()
        host.write_json(directory / 'reservation.json', {
            'version': VERSION, 'arm': arm, 'opaque_id': secrets.token_hex(16),
            'publication': publication, 'owner': owner, 'started_ms': started_ms,
            'launch': {'descriptor_sha256': digest(slot['descriptor']), 'staging_ns': time.monotonic_ns() - stage_started,
                       'before': slot['descriptor']['before'], 'adapter_probe': slot['descriptor']['adapter_probe'],
                       'budget': BUDGET, 'preparation': prep}})
        status, code, elapsed_ns = run_client(slot, trial, command, env, directory, started_ms)
        ended_ms = now_ms()
        return collect_terminal(pilot, arm, slot, publication, directory, trial, current, prep,
                                status, code, elapsed_ns, started_ms, ended_ms)


def public_reason(error, default):
    value = str(error)
    return value if type(error) is ValueError and re_words(value) else default


def re_words(value):
    return value.replace('-', '').replace(' ', '').isalpha()


def collect_terminal(pilot, arm, slot, publication, directory, trial, current, prep,
                     status, code, elapsed_ns, started_ms, ended_ms):
    reason = None
    transport = None
    try:
        trace = copy_trace(trial, directory)
        if status in ('interrupted', 'launch-error', 'launch-parity'):
            reason = status
        if reason is None:
            require(trace is not None, 'missing actual first request receipt')
            transport = trace_record(trace, slot, started_ms, ended_ms)
            require(status != 'client-error' and not transport['provider_error'], 'provider or runtime failure')
            require(not any((path / 'private-sentinel-write').exists() for path in trial.denied),
                    'denied workspace write')
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError) as error:
        reason = public_reason(error, 'malformed native evidence')

    unsafe = None
    answer = None
    extra = []
    after = None
    try:
        after, extra = collect_sources(trial.root, current)
        after = {name: data.decode('utf-8') for name, data in after.items()}
    except (OSError, ValueError, UnicodeError) as error:
        unsafe = public_reason(error, 'unsafe edited source')
        after = None
    try:
        if (trial.run / 'answer').exists() or (trial.run / 'answer').is_symlink():
            raw = safe_bytes(trial.run / 'answer', ANSWER_BOUND)
            (directory / 'answer.txt').write_bytes(raw)
            answer = raw
    except (OSError, ValueError, UnicodeError) as error:
        unsafe = unsafe or public_reason(error, 'unsafe final answer')
    patch = {'before': {name: data.decode() for name, data in current.items()},
             'after': after,
             'extra_files': extra, 'unsafe': unsafe}
    host.write_json(directory / 'patch.json', patch)
    result = {'version': VERSION, 'arm': arm, 'status': status, 'exit_code': code, 'valid': reason is None,
              'reason': reason, 'elapsed_ns': elapsed_ns, 'ended_ms': ended_ms, 'transport': transport,
              'prep': prep, 'cache_after_bytes': host.cache_size(trial.cache) if prep else None,
              'refresh_ns': None, 'answer': answer_record(answer),
              'usage': usage(directory / 'events.jsonl', code),
              'patch_file_sha256': stock.file_digest(directory / 'patch.json')}
    host.write_json(directory / 'terminal.json', result)
    if reason:
        write_stop(pilot, arm, reason, publication)
    return {'arm': arm, 'dispatched': status != 'launch-error', 'valid': reason is None,
            'status': status, 'reason': reason}
