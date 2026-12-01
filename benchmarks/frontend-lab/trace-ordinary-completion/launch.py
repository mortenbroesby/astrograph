"""Prepare private slots; dispatch only a controller-committed freeze, once per slot."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

import trial as t

native = t.load('handoff_native_launcher', t.ROOT / 'benchmarks/native-cli-trial/preflight.py')



def shim_bytes(arm, tools, binary):
    python = sys.executable
    argv = [python, '-B', str(tools / 'proxy.py'), arm, str(binary)]
    return ('#!/usr/bin/env python3\nimport os\nos.execv(' + repr(python) + ', ' +
            repr(argv) + ' + __import__("sys").argv[1:])\n').encode()


def prepare(private, fixture, binary, catalog):
    t.require(private.parent == Path('/private/tmp') and not private.exists(), 'need fresh private directory')
    frozen = t.read(t.HERE / 'freeze.json')
    t.require(t.freeze(fixture, binary, catalog) == frozen, 'frozen inputs changed')
    private.mkdir(mode=0o700)
    stages = [private / f"slot-{row['slot']}" for row in t.ROSTER]
    plans = []
    for row, stage in zip(t.ROSTER, stages, strict=True):
        stage.mkdir(mode=0o700)
        source = native.validate_source(fixture / row['variant'])
        corpus = stage / 'corpus'
        shutil.copytree(source, corpus, ignore=shutil.ignore_patterns('.git'))
        t.verify_source(corpus, row['variant'], frozen)
        (stage / 'cache').mkdir(mode=0o700)
        arm = 'shell' if row['arm'] == 'shell' else 'mcp'
        client = str(Path(shutil.which('codex')).resolve())
        argv = t.command(row['arm'], stage, binary, client)
        tools = stage / 'tools'
        tools.mkdir(mode=0o700)
        tool_pins = {}
        if arm == 'mcp':
            # The existing launcher and schemas are unchanged. Only the sibling
            # executable forwards through the frozen one-field proxy.
            wrapper = tools / 'astrograph-codex'
            shutil.copyfile(t.ROOT / 'bin/astrograph-codex', wrapper)
            wrapper.chmod(0o700)
            shutil.copyfile(t.HERE / 'proxy.py', tools / 'proxy.py')
            executable = tools / 'astrograph-local'
            executable.write_bytes(shim_bytes(row['arm'], tools, binary))
            executable.chmod(0o700)
            # Force unchanged wrapper's execvp to the authenticated client.
            (tools / 'codex').symlink_to(client)
            tool_pins = {p.name: t.sha(p) for p in (wrapper, executable, tools / 'proxy.py')}
        native.scope(argv, corpus, [*stages, Path('/private/var/tmp')], stage, arm)
        plan = dict(row, frozen_arm=row['arm'], arm=arm, task='room-to-think-' + row['variant'],
            stage=str(stage), source_pin=frozen['source_pins'][row['variant']], argv=argv,
            binary=str(binary), binary_sha256=t.sha(binary), tool_pins=tool_pins,
            freeze_sha256=t.sha(t.HERE / 'freeze.json'))
        native.write(stage / 'plan.json', plan)
        plans.append(plan)
    native.write(private / 'preparation.json', dict(plans=plans,
        freeze_sha256=t.sha(t.HERE / 'freeze.json'), client=str(Path(shutil.which('codex')).resolve()),
        client_sha256=frozen['client_executable_sha256'], binary=str(binary), binary_sha256=t.sha(binary),
        catalog_sha256=t.sha(catalog), revision=native.git('rev-parse', 'HEAD').decode().strip()))
    print('Prepared four unlaunched slots:', private)


def verify(private, catalog):
    t.require(private.parent == Path('/private/tmp') and not private.stat().st_mode & 0o077,
              'private receipt directory required')
    frozen = t.read(t.HERE / 'freeze.json')
    visibility = t.load('ordinary_launch_visibility', t.HERE / 'guidance.py').inspect(
        (t.ROOT / 'target/replay-review/guidance-probe').resolve())
    t.require(visibility == frozen['guidance_preflight'], 'exact guidance delivery receipt changed')
    preparation = t.read(private / 'preparation.json')
    t.require(preparation['freeze_sha256'] == t.sha(t.HERE / 'freeze.json'), 'freeze changed')
    t.require(preparation['revision'] == native.git('rev-parse', 'HEAD').decode().strip(),
              'prepared revision changed')
    t.require(t.sha(catalog) == preparation['catalog_sha256'] == frozen['model_catalog_sha256'], 'catalog changed')
    t.require(t.sha(preparation['client']) == preparation['client_sha256'] == frozen['client_executable_sha256'], 'client changed')
    t.require(t.sha(preparation['binary']) == preparation['binary_sha256'] == frozen['binary_sha256'], 'release changed')
    t.require([(p['slot'], p['variant'], p['frozen_arm']) for p in preparation['plans']] ==
              [(p['slot'], p['variant'], p['arm']) for p in frozen['roster']], 'roster changed')
    for path, digest in frozen['artifact_sha256'].items():
        t.require(t.sha(t.ROOT / path) == digest, 'artifact changed: ' + path)
    for plan in preparation['plans']:
        slot = Path(plan['stage'])
        t.require(slot == private / f"slot-{plan['slot']}" and plan == t.read(slot / 'plan.json'), 'plan changed')
        t.verify_source(slot / 'corpus', plan['variant'], frozen)
        expected = t.command(plan['frozen_arm'], slot, preparation['binary'], preparation['client'])
        native.scope(expected, slot / 'corpus', [*(private / f"slot-{p['slot']}" for p in preparation['plans']),
                     Path('/private/var/tmp')], slot, plan['arm'])
        t.require(expected == plan['argv'], 'launch command differs from frozen treatment')
        tools = slot / 'tools'
        expected_arm = 'shell' if plan['frozen_arm'] == 'shell' else 'mcp'
        t.require(plan['arm'] == expected_arm, 'prepared client arm changed')
        if plan['arm'] == 'mcp':
            staged = {
                'astrograph-codex': (t.ROOT / 'bin/astrograph-codex').read_bytes(),
                'proxy.py': (t.HERE / 'proxy.py').read_bytes(),
                'astrograph-local': shim_bytes(plan['frozen_arm'], tools, preparation['binary']),
            }
            t.require(plan['tool_pins'].keys() == staged.keys(), 'staged tool set changed')
            for name, data in staged.items():
                target = tools / name
                t.require(not target.is_symlink() and target.read_bytes() == data
                          and t.sha(target) == plan['tool_pins'][name], 'staged tool changed')
            client = tools / 'codex'
            t.require(client.is_symlink() and client.resolve() == Path(preparation['client']),
                      'staged Codex changed')
        else:
            t.require(not plan['tool_pins'] and not any(tools.iterdir()), 'shell tools changed')
        if plan['arm'] == 'mcp':
            t.require((slot / 'tools/codex').resolve(strict=True) == Path(preparation['client']),
                      'wrapper client destination changed')
    return frozen, preparation


def dispatch(private, catalog):
    frozen, preparation = verify(private, catalog)
    # Controller owns commit, independent freeze review and external anchoring.
    # No bypass flag: unpublished mutable inputs must not produce scored results.
    for path in [t.HERE / 'freeze.json', *(t.ROOT / p for p in frozen['artifact_sha256'])]:
        t.require(path.read_bytes() == native.git('show', 'HEAD:' + str(path.relative_to(t.ROOT))),
                  'controller must commit frozen inputs before dispatch')
    for plan in preparation['plans']:
        slot = Path(plan['stage'])
        if (slot / 'terminal.json').exists():
            continue
        t.require(not (slot / 'launch.json').exists(), 'unfinished slot requires controller reconciliation')
        profile = slot / 'client-config'
        profile.mkdir(mode=0o700)
        shutil.copyfile(catalog, profile / 'models.json')
        auth = profile / 'auth.json'
        auth.symlink_to(Path.home() / '.codex/auth.json')
        env = {k: v for k, v in os.environ.items() if k not in (
            'CODEX_THREAD_ID', 'CODEX_SESSION_ID', 'CODEX_TOOL_CALL_ID', 'CODEX_CI')}
        env.update(CODEX_HOME=str(profile), CODEX_ROLLOUT_TRACE_ROOT=str(slot / 'traces'),
                   PATH=str(slot / 'tools') + os.pathsep + os.environ['PATH'])
        code, state, start = None, 'launch-failed', time.monotonic()
        try:
            native.write(slot / 'launch.json', dict(plan=plan, started_unix_ns=time.time_ns()))
            with (slot / 'events').open('xb') as stdout, (slot / 'stderr').open('xb') as stderr:
                child = subprocess.Popen(plan['argv'], cwd=slot / 'corpus', env=env,
                    stdout=stdout, stderr=stderr, start_new_session=True)
                try:
                    code = child.wait(timeout=frozen['settings']['deadline_seconds'])
                    state = 'completed' if code == 0 else 'failed'
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    code, state = child.wait(), 'timeout'
        finally:
            auth.unlink()
            native.write(slot / 'terminal.json', dict(state=state, exit_code=code, seconds=time.monotonic()-start))
        print(plan['slot'], plan['frozen_arm'], state, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'verify', 'dispatch'))
    for name in ('private', 'fixture', 'binary', 'catalog'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    private, fixture, binary, catalog = (getattr(args, p).resolve() for p in ('private', 'fixture', 'binary', 'catalog'))
    if args.action == 'prepare':
        prepare(private, fixture, binary, catalog)
    elif args.action == 'verify':
        verify(private, catalog)
        print('Four plans, staged exports, executables and frozen artifacts verified; no model launched.')
    else:
        dispatch(private, catalog)


if __name__ == '__main__':
    main()
