"""Replay the frozen local probe against the prospective descriptive labels."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import local_probe
import study


def probe_labels():
    labels = study.tasks()
    for task, filename in (('birthday-original', 'game.ts'), ('birthday-edited', 'projector-game.ts')):
        path = 'demos/birthday-house/' + filename
        distance = [fact for fact in labels[task]['facts']
                    if fact['path'] == path and fact['lines'] == [51, 53]]
        study.require(len(distance) == 1, 'expected one pinned active distance label')
        distance[0]['expected'] = 'Distance'
    return labels


def run(binary, original, edited):
    # The frozen probe selects a display name. Adapt only that name for the
    # local diagnostic. The study inputs and source coordinates stay pinned.
    previous = local_probe.study
    local_probe.study = SimpleNamespace(**(vars(study) | {'tasks': probe_labels}))
    try:
        return local_probe.run(binary, original, edited)
    finally:
        local_probe.study = previous


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary', 'original', 'edited'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.binary.resolve(), args.original.resolve(), args.edited.resolve()), indent=2))
