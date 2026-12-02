"""Read-only dry-run guard for the wording diagnostic."""
import argparse
import json
import re
from pathlib import Path
import shutil

import shared_inputs  # noqa: F401
import prepare
import qualification

BASELINE_SUFFIX = 'Trace the control to the state change and cite the source at each step.'
EXACT_SUFFIX = ('Trace the control to the state change. For each step, cite the exact source line that '
                'supports it. If the step depends on more than one line, cite each line needed to verify it.')


def ordered_opaque_stages(root, trial):
    entries = []
    for stage in root.iterdir():
        if not re.fullmatch(r"[0-9a-f]{32}", stage.name):
            continue
        if stage.is_symlink() or not stage.is_dir():
            raise ValueError("Opaque stage must be a real directory")
        plan_file = stage / "plan.json"
        if plan_file.is_symlink():
            raise ValueError("Opaque plan must be a regular file")
        slot = trial.read(plan_file)["slot"]
        if type(slot) is not int:
            raise ValueError("Opaque slot must be an integer")
        entries.append((slot, stage))
    if sorted(slot for slot, _ in entries) != list(range(1, 9)):
        raise ValueError("Opaque stage roster must contain eight unique slots")
    return [stage for _, stage in sorted(entries)]


def verify(root, binary, opaque=False):
    trial = prepare.trial
    labels = trial.read(qualification.LABELS)
    client = Path(shutil.which('codex')).resolve(strict=True)
    cases = [(name, variant) for name in ('signal-garden', 'pond') for variant in ('original', 'edited')]
    stages = (ordered_opaque_stages(root, trial) if opaque
              else [root / f'slot-{i}' for i in range(1, 9)])
    rows = []
    for i, stage in enumerate(stages, 1):
        pair, member = divmod(i-1, 2)
        name, variant = cases[pair]
        exact = member != (0, 1, 1, 0)[pair]
        case = labels['interactions'][name]
        question = case['question']
        if not question.endswith(BASELINE_SUFFIX):
            raise ValueError('Historical question changed')
        if exact:
            question = question.removesuffix(BASELINE_SUFFIX) + EXACT_SUFFIX
        plan = trial.read(stage / 'plan.json')
        pins = {'astrograph-codex': trial.sha(trial.ROOT / 'bin/astrograph-codex'),
                'astrograph-local': trial.sha(binary)}
        expected = dict(slot=i, interaction=name, variant=variant, arm='mcp', frozen_arm='candidate',
            stage=str(stage), task=f'{name}-{variant}',
            argv=prepare.command('candidate', stage, stages, binary, client, question),
            source_pin=case['source_pins'][variant], tool_pins=pins,
            question_sha256=trial.digest(question.encode()))
        if plan != expected:
            raise ValueError(f'Changed dry plan at slot {i}')
        trial.verify_source(stage / 'corpus', variant, case)
        tools = stage / 'tools'
        if any((stage / name).exists() for name in ('launch.json', 'terminal.json', 'process.json')):
            raise ValueError(f'Unexpected launched dry slot {i}')
        if ((tools / 'astrograph-codex').is_symlink()
                or trial.sha(tools / 'astrograph-codex') != pins['astrograph-codex']
                or (tools / 'astrograph-local').resolve(strict=True) != binary
                or (tools / 'codex').resolve(strict=True) != client):
            raise ValueError(f'Changed dry launcher at slot {i}')
        rows.append(dict(slot=i, control=name, source_version=variant, revised_question=exact,
                         question_sha256=expected['question_sha256'], source_pin=expected['source_pin']))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument("--opaque", action="store_true")
    args = parser.parse_args()
    rows = verify(args.stage.resolve(), args.binary.resolve(), opaque=args.opaque)
    print(json.dumps({"scored": False, "opaque_stages": args.opaque, "rows": rows}, indent=2))
