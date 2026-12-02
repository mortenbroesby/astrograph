"""Prepare or read-only verify eight opaque reservations; never dispatch Codex."""
import argparse
import json
import os
import stat
from pathlib import Path
import re
import secrets

import shared_inputs  # noqa: F401
import preflight
import prepare
import verify_citation_controls as controls

HERE = Path(__file__).resolve().parent
trial = prepare.trial
BASE = '4c9df96a601e57a5e34766f88359791595061aa6'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def require_executable(path):
    require(path.is_file() and bool(path.stat().st_mode & 0o111)
            and os.access(path, os.X_OK), f'Tool is not executable: {path.name}')


def schedule():
    for pair, (name, version) in enumerate((n, v) for n in
            ('browser-instrument', 'lunar-lander') for v in ('original', 'edited')):
        for member in range(2):
            yield name, version, 'shell' if member == (0, 1, 1, 0)[pair] else 'candidate'


def checked_controls(source, labels):
    """Recreate every exact answer, rather than trusting its recorded digest."""
    labels_file = HERE / 'source-labels.json'
    expected = trial.read(HERE / 'citation-controls.json')
    actual = dict(scored=False, provider_dispatches=0, labels_sha256=trial.sha(labels_file),
                  rows=controls.run(source, labels))
    require(actual == expected, 'Reconstructed question or control answer digests differ')
    # Authenticate line alternatives independently of the scorer's coverage decision.
    for name, case in labels['interactions'].items():
        for version, facts in case['tasks'].items():
            for fact in facts:
                raw = (source / name / version / fact['path']).read_bytes()
                require(trial.blob(raw) == fact['blob'], 'Fact blob differs')
                lines = raw.splitlines(keepends=True)
                offsets = [0]
                for line in lines:
                    offsets.append(offsets[-1] + len(line))
                spans = []
                for alternative in fact['alternatives']:
                    spans.append([[offsets[a-1], offsets[b] - len(lines[b-1]) +
                                   len(lines[b-1].rstrip(b'\r\n'))] for a, b in alternative])
                require(spans == fact['byte_alternatives'], 'Fact byte coordinates differ')
    return actual


def ordered_stages(root):
    require(root.parent == Path('/private/tmp') and not root.is_symlink()
            and root.is_dir() and not root.stat().st_mode & 0o077,
            'Use a private directory directly under /private/tmp')
    entries = []
    for stage in root.iterdir():
        if re.fullmatch(r'[0-9a-f]{32}', stage.name):
            require(not stage.is_symlink() and stage.is_dir(), 'Invalid opaque stage')
            plan = stage / 'plan.json'
            require(not plan.is_symlink() and plan.is_file(), 'Invalid plan file')
            slot = trial.read(plan)['slot']
            require(type(slot) is int, 'Invalid slot number')
            entries.append((slot, stage))
    require(sorted(i for i, _ in entries) == list(range(1, 9)), 'Expected eight distinct slots')
    return [stage for _, stage in sorted(entries)]


def require_unused_stage(stage):
    require({entry.name for entry in stage.iterdir()} == {'plan.json', 'corpus', 'tools', 'cache'},
            'Reservation already used or stage inventory differs')


def check(root, source, binary, catalog):
    settings, client = preflight.pins(binary, catalog)
    require_executable(binary)
    require_executable(client)
    labels = trial.read(HERE / 'source-labels.json')
    checked = checked_controls(source, labels)
    stages = ordered_stages(root)
    rows = []
    for index, (stage, (name, version, arm)) in enumerate(zip(stages, schedule(), strict=True), 1):
        case = labels['interactions'][name]
        pins = {} if arm == 'shell' else {
            'astrograph-codex': trial.sha(trial.ROOT / 'bin/astrograph-codex'),
            'astrograph-local': trial.sha(binary)}
        expected = dict(slot=index, interaction=name, variant=version,
            arm='shell' if arm == 'shell' else 'mcp', frozen_arm=arm, stage=str(stage),
            task=f'{name}-{version}', source_pin=case['source_pins'][version], tool_pins=pins,
            question_sha256=trial.digest(case['question'].encode()),
            argv=prepare.command(arm, stage, stages, binary, client, case['question']))
        require(trial.read(stage / 'plan.json') == expected, 'Staged invocation differs')
        trial.verify_source(stage / 'corpus', version, case)
        tools = stage / 'tools'
        require(not tools.is_symlink(), 'Tool directory is a symlink')
        require({p.name for p in tools.iterdir()} ==
                (set() if arm == 'shell' else {'astrograph-codex', 'astrograph-local', 'codex'}),
                'Staged tool inventory differs')
        if arm == 'candidate':
            wrapper = tools / 'astrograph-codex'
            for executable in (wrapper, tools / 'astrograph-local', tools / 'codex'):
                require_executable(executable)
            require(not wrapper.is_symlink() and trial.sha(wrapper) == pins['astrograph-codex']
                    and (tools / 'astrograph-local').is_symlink()
                    and (tools / 'astrograph-local').resolve(strict=True) == binary
                    and (tools / 'codex').is_symlink()
                    and (tools / 'codex').resolve(strict=True) == client, 'Staged launcher differs')
        require_unused_stage(stage)
        rows.append(dict(slot=index, control=name, version=version, arm=arm,
            private_stage=stage.name, plan_sha256=trial.sha(stage / 'plan.json'),
            source_pin=expected['source_pin'], question_sha256=expected['question_sha256']))
    return dict(preparation_only=True, scored=False, provider_dispatches=0,
                settings=settings, rows=rows, controls_sha256=trial.sha(HERE / 'citation-controls.json'),
                labels_sha256=checked['labels_sha256'])


def dependencies():
    # Include the predecessor's transitive helpers, including modules loaded via
    # importlib that do not appear in sys.modules. Keep this independent of the
    # calling process's incidental imports.
    previous = HERE.parent / 'trace-direct-visibility'
    manifest = previous / 'replay-dependencies.json'
    paths = {trial.ROOT / name for name in trial.read(manifest)['sha256']}
    paths.add(manifest)
    paths.update(previous.glob('*.py'))
    paths.add(previous / 'preflight-inputs.json')
    diagnostic = HERE.parent / 'trace-exact-lines-diagnostic'
    paths.update(diagnostic / name for name in ('blind_material.py', 'wording_replay.py', 'wording_transport.py',
                  'score_wording.py', 'paired_report.py', 'shared_inputs.py'))
    paths.update(HERE / name for name in ('source-labels.json', 'citation-controls.json',
                                         'grading.md', 'browser-witness.json', 'tool-offers.json'))
    paths.update(HERE.glob('*.py'))
    return {str(p.relative_to(trial.ROOT)): trial.sha(p) for p in sorted(paths) if p.is_file()}


def public_receipt(root, record):
    contract = next(c for c in trial.read(trial.ROOT / 'engineering/tasks.json')
                    if c['id'] == 'frontend-trace-held-out-controls')
    runtime_keys = ('adapter_sha256', 'launcher_sha256', 'client_version', 'client_sha256',
                    'model_catalog_sha256', 'model', 'effort', 'context_window',
                    'adapter_config', 'available_schema_sha256')
    return dict(approved_base=BASE, preparation_only=True, scored=False, provider_dispatches=0,
        independent_freeze_review='pending controller',
        contract_sha256=trial.digest(json.dumps(contract, sort_keys=True, separators=(',', ':'),
                                               ensure_ascii=False).encode()),
        spec_sha256={name: trial.sha(trial.ROOT / name) for name in contract['specs']},
        private_roster_sha256=trial.sha(root / 'roster.json'),
        runtime={k: record['settings'][k] for k in runtime_keys},
        deadline_seconds=100, context_window=500000,
        token_limit=None, money_limit=None, max_launches_per_slot=1,
        roster=[{k: v for k, v in row.items() if k != 'private_stage'} for row in record['rows']],
        dependency_sha256=dependencies())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'verify'))
    for name in ('private', 'source', 'binary', 'catalog'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--receipt', type=Path)
    args = parser.parse_args()
    root, source, binary, catalog = (getattr(args, name).absolute() for name in
                                     ('private', 'source', 'binary', 'catalog'))
    require(root.parent == Path('/private/tmp'), 'Unexpected private root')
    if args.action == 'prepare':
        require_executable(binary)
        settings, client = preflight.pins(binary, catalog)
        require_executable(client)
        labels = trial.read(HERE / 'source-labels.json')
        checked_controls(source, labels)
        root.mkdir(mode=0o700)
        stages = [root / secrets.token_hex(16) for _ in range(8)]
        for index, (stage, (name, version, arm)) in enumerate(zip(stages, schedule(), strict=True), 1):
            case = labels['interactions'][name]
            prepare.plan_slot(stage, stages, index, name, version, arm, case['question'],
                source / name / version, case['source_pins'][version], binary, client)
        record = check(root, source, binary, catalog)
        trial.write(root / 'roster.json', record)
        trial.write(root / 'prospective-freeze.json', public_receipt(root, record))
    else:
        record = check(root, source, binary, catalog)
        require(record == trial.read(root / 'roster.json'), 'Private roster differs')
        require(public_receipt(root, record) == trial.read(root / 'prospective-freeze.json'),
                'Prospective freeze differs')
    if args.receipt:
        require(args.receipt.read_bytes() == (root / 'prospective-freeze.json').read_bytes(),
                'Public receipt differs')
    print(json.dumps(dict(preparation_only=True, provider_dispatches=0, verified_plans=8,
                         private_roster_sha256=trial.sha(root / 'roster.json'))))


if __name__ == '__main__':
    main()
