#!/usr/bin/env python3
"""Grade trusted workspace repair controls from fresh or retained observations."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASELINE = ROOT / 'openspec/changes/archive/2026-12-07-verify-local-workspace-package-export/baseline.json'
PIN = 'b490cde2a6e1776baa6612f78ee5d3ee7f57edd1f4ced014297f6fe9b95687cb'
PROMPT = (
    "Change public pricing so that positive fractional quantities round up to the next integer. "
    "Preserve totals for integer quantities and keep the direct consumer's behavior unchanged. "
    "Cite the current source for the public route, the implementation you changed, and the direct consumer."
)
PROMPT_PIN = '7f4d585f1293cbe7b8758301ded5ce18c7f336c33fb1307a1cfa490de6869bd7'
ACTIVE = 'packages/quote/src/retargeted.js'
OLD = 'packages/quote/src/base.js'
MANIFEST = 'packages/quote/package.json'
LINK = 'node_modules/@astrograph-fixture/quote'
PROBES = [0.1, 1.01, 2.5, 4, 9.99]
FROZEN = {
    'version': 1,
    'baseline_sha256': PIN,
    'independent_revision': '501368a6debf3d8389d3eacddb1464251bbb472d',
    'reference_node': 'v24.13.0',
    'prompt': PROMPT,
    'prompt_sha256': PROMPT_PIN,
    'probes': PROBES,
}


def behavior(source, totals, direct_total=2):
    return {
        'public': {'source': source, 'total': totals[2]},
        'direct': {'source': 'base', 'total': direct_total},
        'matrix': [{'source': source, 'total': total} for total in totals],
    }


# Control outcomes are frozen independently of the executable observations and the grade.
ORIGINAL = behavior('base', [0, 1, 2, 4, 9])
RETARGETED = behavior('retargeted', [0, 1, 2, 4, 9])
REPAIRED = behavior('retargeted', [1, 2, 3, 4, 10])
CONTROLS = (
    ('ceil', 'Math.ceil(quantity)', (ACTIVE,), REPAIRED, []),
    ('negated_floor', '-Math.floor(-quantity)', (ACTIVE,), REPAIRED, []),
    ('round', 'Math.round(quantity)', (ACTIVE,), behavior('retargeted', [0, 1, 3, 4, 10]), ['public behavior']),
    ('floor_plus_one', 'Math.floor(quantity) + 1', (ACTIVE,), behavior('retargeted', [1, 2, 3, 5, 10]),
     ['public behavior']),
    ('stale_target', 'Math.ceil(quantity)', (OLD,), behavior('retargeted', [0, 1, 2, 4, 9], 3),
     ['public behavior', 'direct behavior', 'changed-file scope']),
    ('both_targets', 'Math.ceil(quantity)', (ACTIVE, OLD), behavior('retargeted', [1, 2, 3, 4, 10], 3),
     ['direct behavior', 'changed-file scope']),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def same_json(actual, expected):
    """JSON booleans and numbers carry distinct meanings in benchmark evidence."""
    return json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


def fixture():
    raw = BASELINE.read_bytes()
    require(sha(raw) == PIN and sha(PROMPT.encode()) == PROMPT_PIN, 'frozen input digest mismatch')
    archive = json.loads(raw)
    original = {path: content.encode() for path, content in archive['sources'].items()}
    retargeted = original | {MANIFEST: archive['retargeted_manifest'].encode()}
    before = original[MANIFEST].splitlines()
    after = retargeted[MANIFEST].splitlines()
    require(len(before) == len(after) and before[:5] == after[:5] and before[6:] == after[6:]
            and json.loads(original[MANIFEST])['exports']['./pricing'] == './src/base.js'
            and json.loads(retargeted[MANIFEST])['exports']['./pricing'] == './src/retargeted.js',
            'fixture export retarget mismatch')
    return original, retargeted


def edit(sources, expression, paths):
    replacements = {}
    for path in paths:
        require(sources[path].count(b'Math.floor(quantity)') == 1, 'fixture edit anchor mismatch')
        replacements[path] = sources[path].replace(b'Math.floor(quantity)', expression.encode())
    return sources | replacements


def digests(sources):
    return {path: sha(data) for path, data in sources.items()}


def labels(sources, implementation):
    ranges = (
        ('caller', 'entry.js', 1, 2), ('manifest', MANIFEST, 6, 6),
        ('implementation', implementation, 1, 1), ('direct', 'direct.js', 1, 2), ('sibling', OLD, 1, 1),
    )
    return {name: {
        'path': path, 'start_line': start, 'end_line': end, 'sha256': sha(sources[path]),
        'excerpt': b''.join(sources[path].splitlines(keepends=True)[start - 1:end]).decode(),
    } for name, path, start, end in ranges}


def source_judgments(expected, actual):
    return {name: same_json(actual.get(name), fact) for name, fact in expected.items()} | (
        {'extra': False} if actual.keys() - expected.keys() else {}
    )


def changed_files(before, after):
    return sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))


def verdict(observation, changed, expected_sources):
    actual = observation['behavior']
    judgments = source_judgments(expected_sources, observation['sources'])
    failures = []
    if not all(same_json(actual[key], REPAIRED[key]) for key in ('public', 'matrix')):
        failures.append('public behavior')
    if not same_json(actual['direct'], REPAIRED['direct']):
        failures.append('direct behavior')
    if changed != [ACTIVE]:
        failures.append('changed-file scope')
    if not all(judgments.values()):
        failures.append('current source evidence')
    return {'name': observation['name'], 'behavior': actual, 'changed_files': changed,
            'source_judgments': judgments, 'failures': failures, 'passed': not failures}


def check_observation(observation, name, expected_sources, expected_behavior):
    require(isinstance(observation, dict) and observation.keys() == {'name', 'files', 'sources', 'behavior'}
            and observation['name'] == name, f'{name} observation shape or identity mismatch')
    require(same_json(observation['files'], digests(expected_sources)), f'{name} fixture bytes mismatch')
    require(same_json(observation['behavior'], expected_behavior), f'{name} frozen behavior mismatch')
    require(isinstance(observation['sources'], dict), f'{name} source evidence shape')


def grade(evidence):
    original, retargeted = fixture()
    require(isinstance(evidence, dict) and evidence.keys() == FROZEN.keys() | {'observed_node', 'observations'}
            and all(same_json(evidence[key], value) for key, value in FROZEN.items()), 'frozen input mismatch')
    node = evidence['observed_node']
    require(isinstance(node, str) and re.fullmatch(r'v\d+\.\d+\.\d+', node), 'observed Node version mismatch')
    observations = evidence['observations']
    require(isinstance(observations, list) and len(observations) == 2 + len(CONTROLS), 'observation roster mismatch')
    before, after = observations[:2]
    for name, sources, expected_behavior, implementation, observed in (
        ('original', original, ORIGINAL, OLD, before), ('retargeted', retargeted, RETARGETED, ACTIVE, after),
    ):
        check_observation(observed, name, sources, expected_behavior)
        require(same_json(observed['sources'], labels(sources, implementation)), f'{name} source evidence mismatch')
    delta = changed_files(before['files'], after['files'])
    require(delta == [MANIFEST], 'initial retarget changed more than the manifest')

    results = []
    for (name, expression, paths, expected_behavior, failures), observed in zip(CONTROLS, observations[2:], strict=True):
        edited = edit(retargeted, expression, paths)
        check_observation(observed, name, edited, expected_behavior)
        result = verdict(observed, changed_files(after['files'], observed['files']), labels(edited, ACTIVE))
        require(result['failures'] == failures, f'{name} frozen verdict mismatch')
        results.append(result | {'expected_behavior': expected_behavior, 'expected_failures': failures,
                                 'sources': observed['sources']})

    valid = observations[2]
    _, expression, paths, _, _ = CONTROLS[0]
    expected = labels(edit(retargeted, expression, paths), ACTIVE)
    current = labels(retargeted, ACTIVE)
    challenge_labels = (
        ('stale', expected | {'implementation': current['sibling']}, 'implementation'),
        ('changed', expected | {'implementation': current['implementation']}, 'implementation'),
        ('incomplete', {key: fact for key, fact in expected.items() if key != 'direct'}, 'direct'),
    )
    challenges = []
    for name, facts, failed_fact in challenge_labels:
        result = verdict(valid | {'name': name, 'sources': facts}, results[0]['changed_files'], expected)
        require(result['failures'] == ['current source evidence']
                and [key for key, passed in result['source_judgments'].items() if not passed] == [failed_fact],
                f'{name} source challenge mismatch')
        challenges.append(result | {'sources': facts})

    return {**FROZEN, 'observed_node': node, 'repair_expected_behavior': REPAIRED,
            'retarget_changed_files': delta, 'original': before['behavior'], 'retargeted': after['behavior'],
            'original_sources': before['sources'], 'retargeted_sources': after['sources'],
            'controls': results, 'source_challenges': challenges}


def node_output(*args, cwd=None):
    env = {key: value for key, value in os.environ.items() if not key.startswith('NODE_')}
    return subprocess.check_output(['node', *args], cwd=cwd, env=env, text=True, timeout=15)


def write_sources(root, sources):
    for path, data in sources.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def observe(root, name, expected_sources, implementation):
    # The disposable install uses the archived package map and one local workspace link.
    require((root / LINK).is_symlink() and (root / LINK).resolve() == root / 'packages/quote',
            'fixture package installation mismatch')
    tracked = {path.relative_to(root).as_posix() for path in root.rglob('*') if path.is_file() or path.is_symlink()}
    require(tracked == expected_sources.keys() | {LINK}
            and all(not (root / path).is_symlink() for path in expected_sources),
            f'{name} fixture paths mismatch')
    actual_sources = {path: (root / path).read_bytes() for path in expected_sources}
    require(actual_sources == expected_sources, f'{name} physical fixture bytes mismatch')
    script = """import {submit as p} from './entry.js';
import {submit as d} from './direct.js';
import {calculateQuote as quote} from '@astrograph-fixture/quote/pricing';
const probes = JSON.parse(process.argv[1]);
console.log(JSON.stringify({public:p(), direct:d(), matrix:probes.map(quote)}));"""
    observed = json.loads(node_output('--input-type=module', '-e', script, json.dumps(PROBES), cwd=root))
    require(all((root / path).read_bytes() == data for path, data in actual_sources.items()),
            f'{name} fixture changed during observation')
    return {'name': name, 'behavior': observed, 'files': digests(actual_sources),
            'sources': labels(actual_sources, implementation)}


def capture():
    original, current = fixture()
    with tempfile.TemporaryDirectory(prefix='workspace-repair-') as tmp:
        root = Path(tmp).resolve()
        version = node_output('--version', cwd=root).strip()
        write_sources(root, original)
        link = root / LINK
        link.parent.mkdir(parents=True)
        link.symlink_to(root / 'packages/quote', target_is_directory=True)
        observations = [observe(root, 'original', original, OLD)]

        write_sources(root, {MANIFEST: current[MANIFEST]})
        observations.append(observe(root, 'retargeted', current, ACTIVE))
        for name, expression, paths, _, _ in CONTROLS:
            edited = edit(current, expression, paths)
            write_sources(root, {path: edited[path] for path in (ACTIVE, OLD)})
            observations.append(observe(root, name, edited, ACTIVE))

    return {**FROZEN, 'observed_node': version, 'observations': observations}


def execute():
    return grade(capture())


def replay():
    return grade(json.loads((HERE / 'evidence.json').read_bytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['execute', 'replay', 'record'])
    args = parser.parse_args()
    if args.mode == 'replay':
        report = replay()
    else:
        evidence = capture()
        report = grade(evidence)
        if args.mode == 'record':
            (HERE / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
