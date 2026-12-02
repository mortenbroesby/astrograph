"""Reproduce the two candidate control retargets from the shared pinned Git tree."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

import shared_inputs  # noqa: F401
import fixtures

RETARGETS = {
    'browser-instrument': ('pattern', 'single-press-pattern', 1,
                           b'column === step ? !on : on', b'column === step ? true : on'),
    'lunar-lander': ('use-flight', 'use-paused-restart-flight', 2,
                     b"restart: 'flying' } as const", b"restart: 'paused' } as const"),
}


def create(repository, destination, labels):
    tree = subprocess.check_output(['git', '-C', repository, 'rev-parse', fixtures.REVISION+'^{tree}'],
                                   text=True).strip()
    if tree != fixtures.TREE:
        raise ValueError('Unexpected fixture source revision')
    archive = subprocess.check_output(['git', '-C', repository, 'archive', '--format=zip', fixtures.REVISION])
    destination.mkdir(mode=0o700)
    for control, (previous, current, expected_imports, before, after) in RETARGETS.items():
        original, edited = (destination / control / name for name in ('original', 'edited'))
        with ZipFile(io.BytesIO(archive)) as files:
            files.extractall(original)
        shutil.copytree(original, edited)
        directory = edited / 'demos' / control
        original_module = (directory / (previous + '.ts')).read_bytes()
        (directory / (current + '.ts')).write_bytes(fixtures.replace_once(original_module, before, after))
        index = directory / 'index.tsx'
        source = index.read_bytes()
        pattern = f"from './{previous}';".encode()
        if source.count(pattern) != expected_imports:
            raise ValueError('Unexpected active import topology')
        index.write_bytes(source.replace(pattern, f"from './{current}';".encode()))
        for version in ('original', 'edited'):
            fixtures.trial.verify_source(destination / control / version, version, labels[control])
    return {'controls': list(RETARGETS), 'versions': 4, 'provider_dispatches': 0}


if __name__ == '__main__':
    repo, destination, source_labels = map(Path, sys.argv[1:])
    labels = json.loads(source_labels.read_bytes())['interactions']
    print(json.dumps(create(repo, destination, labels)))
