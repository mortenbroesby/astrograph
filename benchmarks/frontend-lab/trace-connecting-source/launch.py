"""Controller launch utility. Preparation never launches a provider client."""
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
import guidance

native = t.load('connecting_native_launcher', t.ROOT / 'benchmarks/native-cli-trial/preflight.py')


def shim_bytes(tools, binary):
    argv = [sys.executable, '-B', str(tools / 'proxy.py'), 'candidate', str(binary)]
    return ('#!/usr/bin/env python3\nimport os,sys\nos.execv(' + repr(sys.executable) + ', ' +
            repr(argv) + ' + sys.argv[1:])\n').encode()


def pins(binary, catalog):
    client = Path(shutil.which('codex')).resolve()
    return dict(client=t.sha(client), binary=t.sha(binary), catalog=t.sha(catalog),
                proxy=t.sha(t.HERE / 'proxy.py'), wrapper=t.sha(t.ROOT / 'bin/astrograph-codex'))


PROBE_SETTINGS = dict(model=t.legacy.study.MODEL, effort='low', deadline_seconds=100)


def settings(frozen):
    if frozen is None:
        return PROBE_SETTINGS
    return {key: frozen['settings'][key] for key in PROBE_SETTINGS}


def verify_preparation_inputs(prep, frozen, current):
    t.require(prep['settings'] == settings(frozen)
              and type(prep['settings']['deadline_seconds']) is int,
              'prepared model, effort or deadline differs from frozen settings')
    expected = prep['pins'] if frozen is None else frozen['guidance_preflight']['pins']
    t.require(current == prep['pins'] == expected, 'prepared executable/catalogue differs from frozen pins')


def prepare(private, labels_path, binary, catalog, probe=False):
    t.require(private.parent == Path('/private/tmp') and not private.exists(), 'need fresh private directory')
    client = Path(shutil.which('codex')).resolve()
    current_pins = pins(binary, catalog)
    frozen = None if probe else t.read(t.HERE / 'freeze.json')
    labels = None if probe else t.read(labels_path)
    if not probe:
        t.validate_labels(labels)
        t.require(t.sha(labels_path) == frozen['labels_sha256'], 'independent labels changed')
        t.require(current_pins['client'] == frozen['client_executable_sha256'] and
                  current_pins['binary'] == frozen['binary_sha256'] and
                  current_pins['catalog'] == frozen['model_catalog_sha256'], 'executable pins changed')
    private.mkdir(mode=0o700)
    roster = [dict(slot=1, arm='shell'), dict(slot=2, arm='candidate')] if probe else t.ROSTER
    stages = [private / f"slot-{row['slot']}" for row in roster]
    plans = []
    for row, stage in zip(roster, stages, strict=True):
        stage.mkdir(mode=0o700)
        corpus = stage / 'corpus'
        if probe:
            corpus.mkdir(mode=0o700)
            question = guidance.PROBE_QUESTION
        else:
            task = labels['interactions'][row['interaction']]
            source = native.validate_source(Path(labels['fixture_root']) / row['interaction'] / row['variant'])
            shutil.copytree(source, corpus, ignore=shutil.ignore_patterns('.git'))
            t.verify_source(corpus, row['variant'], task)
            question = task['question']
        (stage / 'cache').mkdir(mode=0o700)
        tools = stage / 'tools'
        tools.mkdir(mode=0o700)
        tool_pins = {}
        if row['arm'] == 'candidate':
            for name, data in {
                'astrograph-codex': (t.ROOT / 'bin/astrograph-codex').read_bytes(),
                'proxy.py': (t.HERE / 'proxy.py').read_bytes(),
                'astrograph-local': shim_bytes(tools, binary),
            }.items():
                path = tools / name
                path.write_bytes(data)
                path.chmod(0o700)
                tool_pins[name] = t.sha(path)
            (tools / 'codex').symlink_to(client)
        argv = t.command(row['arm'], stage, binary, client, question)
        if probe:
            argv[-1] = question
        runtime_arm = 'shell' if row['arm'] == 'shell' else 'mcp'
        native.scope(argv, corpus, [*stages, Path('/private/var/tmp')], stage, runtime_arm)
        plan = dict(row, frozen_arm=row['arm'], arm=runtime_arm, stage=str(stage),
            task='preflight' if probe else row['interaction'] + '-' + row['variant'],
            source_pin=t.source_pin(corpus), argv=argv, binary=str(binary),
            binary_sha256=t.sha(binary), tool_pins=tool_pins,
            freeze_sha256=None if probe else t.sha(t.HERE / 'freeze.json'))
        native.write(stage / 'plan.json', plan)
        plans.append(plan)
    native.write(private / 'preparation.json', dict(plans=plans, scored=not probe, pins=current_pins,
        revision=native.git('rev-parse', 'HEAD').decode().strip(),
        freeze_sha256=None if probe else t.sha(t.HERE / 'freeze.json'),
        client=str(client), binary=str(binary), catalog=str(catalog),
        settings=settings(frozen),
        labels_path=None if probe else str(labels_path)))
    print('Prepared', len(plans), 'unlaunched', 'preflight' if probe else 'scored', 'slots:', private)


def verify(private):
    t.require(private.parent == Path('/private/tmp') and not private.stat().st_mode & 0o077,
              'private receipt directory required')
    prep = t.read(private / 'preparation.json')
    binary, catalog = Path(prep['binary']), Path(prep['catalog'])
    t.require(prep['client'] == str(Path(shutil.which('codex')).resolve()), 'client destination changed')
    probe = not prep['scored']
    frozen = None if probe else t.read(t.HERE / 'freeze.json')
    verify_preparation_inputs(prep, frozen, pins(binary, catalog))
    if probe:
        t.require([(p['slot'], p['frozen_arm']) for p in prep['plans']] ==
                  [(1, 'shell'), (2, 'candidate')], 'preflight roster differs')
    else:
        t.roster(prep['plans'], 'frozen_arm')
        t.require(prep['freeze_sha256'] == t.sha(t.HERE / 'freeze.json'), 'freeze changed')
        t.require(t.sha(prep['labels_path']) == frozen['labels_sha256'], 'independent labels changed')
        for path, digest in frozen['artifact_sha256'].items():
            t.require(t.sha(t.ROOT / path) == digest, 'artifact changed: ' + path)
    for plan in prep['plans']:
        slot = private / f"slot-{plan['slot']}"
        t.require(plan['stage'] == str(slot) and plan == t.read(slot / 'plan.json') and
                  plan['freeze_sha256'] == prep['freeze_sha256'], 'prepared plan or freeze differs')
        corpus = slot / 'corpus'
        if probe:
            t.require(not any(corpus.iterdir()), 'preflight source must be empty')
            question = guidance.PROBE_QUESTION
        else:
            task = frozen['interactions'][plan['interaction']]
            t.verify_source(corpus, plan['variant'], task)
            question = task['question']
            t.require(plan['source_pin'] == task['source_pins'][plan['variant']], 'source pin differs')
        expected = t.command(plan['frozen_arm'], slot, binary, prep['client'], question)
        if probe:
            expected[-1] = question
        runtime_arm = 'shell' if plan['frozen_arm'] == 'shell' else 'mcp'
        native.scope(expected, corpus, [*(private / f"slot-{p['slot']}" for p in prep['plans']),
                     Path('/private/var/tmp')], slot, runtime_arm)
        t.require(expected == plan['argv'] and plan['arm'] == runtime_arm, 'prepared command differs')
        t.require(plan['binary'] == str(binary) and plan['binary_sha256'] == t.sha(binary), 'plan release differs')
        tools = slot / 'tools'
        if runtime_arm == 'shell':
            t.require(not plan['tool_pins'] and not any(tools.iterdir()), 'shell tools differ')
        else:
            staged = {'astrograph-codex': (t.ROOT / 'bin/astrograph-codex').read_bytes(),
                'proxy.py': (t.HERE / 'proxy.py').read_bytes(),
                'astrograph-local': shim_bytes(tools, binary)}
            t.require(plan['tool_pins'].keys() == staged.keys(), 'staged tool set differs')
            for name, raw in staged.items():
                target = tools / name
                t.require(not target.is_symlink() and target.read_bytes() == raw and
                          t.sha(target) == plan['tool_pins'][name], 'staged tool bytes differ')
            t.require((tools / 'codex').is_symlink() and (tools / 'codex').resolve() == Path(prep['client']),
                      'staged client differs')
    return prep


def dispatch(private):
    prep = verify(private)
    if prep['scored']:
        frozen = t.read(t.HERE / 'freeze.json')
        for path in [t.HERE / 'freeze.json', *(t.ROOT / p for p in frozen['artifact_sha256'])]:
            t.require(path.read_bytes() == native.git('show', 'HEAD:' + str(path.relative_to(t.ROOT))),
                      'controller must commit frozen inputs before scored dispatch')
        acceptance = t.read(private / 'freeze-acceptance.json')
        t.require(acceptance['independent_review'] is True and acceptance['accepted'] is True and
                  acceptance['freeze_sha256'] == t.sha(t.HERE / 'freeze.json') and
                  acceptance['revision'] == prep['revision'] ==
                  native.git('rev-parse', 'HEAD').decode().strip(),
                  'controller independent exact-freeze acceptance missing or stale')
        t.require(guidance.inspect_pair(Path(acceptance['preflight'])) == frozen['guidance_preflight'],
                  'first-request preflight changed')
    for plan in prep['plans']:
        slot = private / f"slot-{plan['slot']}"
        if (slot / 'terminal.json').exists():
            continue
        t.require(not (slot / 'launch.json').exists(), 'unfinished slot requires controller reconciliation')
        profile = slot / 'client-config'
        profile.mkdir(mode=0o700)
        shutil.copyfile(prep['catalog'], profile / 'models.json')
        auth = profile / 'auth.json'
        auth.symlink_to(Path.home() / '.codex/auth.json')
        env = {k: v for k, v in os.environ.items() if k not in
            ('CODEX_THREAD_ID', 'CODEX_SESSION_ID', 'CODEX_TOOL_CALL_ID', 'CODEX_CI')}
        env.update(CODEX_HOME=str(profile), CODEX_ROLLOUT_TRACE_ROOT=str(slot / 'traces'),
                   PATH=str(slot / 'tools') + os.pathsep + os.environ['PATH'])
        code, state, start = None, 'launch-failed', time.monotonic()
        try:
            native.write(slot / 'launch.json', dict(plan=plan, started_unix_ns=time.time_ns()))
            with (slot / 'events').open('xb') as stdout, (slot / 'stderr').open('xb') as stderr:
                child = subprocess.Popen(plan['argv'], cwd=slot / 'corpus', env=env,
                    stdout=stdout, stderr=stderr, start_new_session=True)
                try:
                    code = child.wait(timeout=prep['settings']['deadline_seconds'])
                    state = 'completed' if code == 0 else 'failed'
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    code, state = child.wait(), 'timeout'
        finally:
            auth.unlink()
            native.write(slot / 'terminal.json', dict(state=state, exit_code=code, seconds=time.monotonic()-start))
        print(plan['slot'], plan['frozen_arm'], state, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'prepare-preflight', 'verify', 'dispatch'))
    parser.add_argument('private', type=Path)
    for name in ('labels', 'binary', 'catalog'):
        parser.add_argument('--' + name, type=Path)
    args = parser.parse_args()
    if args.action.startswith('prepare'):
        t.require(args.binary and args.catalog and (args.labels or args.action == 'prepare-preflight'),
                  'preparation needs binary/catalogue and scored preparation needs independent labels')
        prepare(args.private.resolve(), args.labels.resolve() if args.labels else None,
                args.binary.resolve(), args.catalog.resolve(), args.action == 'prepare-preflight')
    elif args.action == 'verify':
        verify(args.private.resolve())
        print('Prepared plans and pins verified; no model launched.')
    else:
        dispatch(args.private.resolve())
