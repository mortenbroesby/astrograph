"""Dispatch exactly the published answer-stage roster with private receipts."""
import argparse
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

import trial


def git(*args):
    return subprocess.check_output(['git', *args], cwd=trial.ROOT).decode().strip()


def plans(private, fixture):
    trial.require(private.parent == Path('/private/tmp') and not private.stat().st_mode & 0o077,
                  'use the prepared private receipt root')
    frozen_path = trial.HERE / 'freeze.json'
    frozen = trial.prior.read(frozen_path)
    trial.require(trial.freeze(fixture) == frozen, 'freeze or its authenticated inputs changed')
    revision = git('rev-parse', 'HEAD')
    trial.require(git('rev-parse', '@{u}') == revision, 'publish the exact freeze before dispatch')
    for path in [frozen_path, *(trial.ROOT / name for name in frozen['artifact_sha256'])]:
        tracked = subprocess.check_output(['git', 'show', 'HEAD:' + str(path.relative_to(trial.ROOT))],
                                          cwd=trial.ROOT)
        trial.require(path.read_bytes() == tracked, 'freeze inputs must be committed')
    client = Path(shutil.which('codex')).resolve()
    for row in frozen['roster']:
        slot = private / f"slot-{row['slot']}"
        plan = trial.prior.read(slot / 'plan.json')
        workdir = slot / 'workdir'
        evidence = trial.packet(trial.blocks(fixture, row['variant']), row['order'])
        trial.require(all(plan.get(key) == value for key, value in row.items())
                      and plan['freeze_sha256'] == trial.prior.sha(frozen_path)
                      and plan['argv'] == trial.command(client, workdir, slot / 'answer', evidence)
                      and (slot / 'packet.txt').read_bytes() == evidence.encode(),
                      'prepared plan differs from frozen roster')
        trial.require(workdir.is_dir() and not workdir.is_symlink() and not any(workdir.iterdir()),
                      'answer-only workdir must be empty')
        yield slot, plan, frozen


def run(slot, plan, deadline, catalogue):
    terminal = slot / 'terminal.json'
    if terminal.exists():
        return
    trial.require(not (slot / 'launch.json').exists(), 'unfinished slot requires reconciliation')
    profile = slot / 'client-config'
    profile.mkdir(mode=0o700)
    shutil.copyfile(catalogue, profile / 'models.json')
    auth = profile / 'auth.json'
    auth.symlink_to(Path.home() / '.codex/auth.json')
    env = {k: v for k, v in os.environ.items() if k not in (
        'CODEX_THREAD_ID', 'CODEX_SESSION_ID', 'CODEX_TOOL_CALL_ID', 'CODEX_CI')}
    env.update(CODEX_HOME=str(profile), CODEX_ROLLOUT_TRACE_ROOT=str(slot / 'traces'))
    start = time.monotonic()
    state, code = 'launch-failed', None
    try:
        trial.write(slot / 'launch.json', dict(plan=plan, revision=git('rev-parse', 'HEAD'),
                                               started_unix_ns=time.time_ns()))
        with (slot / 'events').open('xb') as stdout, (slot / 'stderr').open('xb') as stderr:
            child = subprocess.Popen(plan['argv'], cwd=slot / 'workdir', env=env,
                                     stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                     start_new_session=True)
            try:
                code = child.wait(timeout=deadline)
                state = 'completed' if code == 0 else 'failed'
            except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait()
                state = 'timeout' if isinstance(error, subprocess.TimeoutExpired) else 'interrupted'
                if state == 'interrupted':
                    raise
    except OSError:
        pass
    finally:
        auth.unlink()
        trial.write(terminal, dict(state=state, exit_code=code, seconds=time.monotonic() - start))
    print(plan['slot'], state, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    catalogue = trial.ROOT / 'target/replay-review/models.json'
    staged = list(plans(args.private.resolve(), args.fixture.resolve()))
    for slot, plan, frozen in staged:
        run(slot, plan, frozen['settings']['deadline_seconds'], catalogue)


if __name__ == '__main__':
    os.umask(0o077)
    main()
