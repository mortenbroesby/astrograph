"""Prospective full-path evidence gate. This module never launches a model."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREFIX = 'demos/birthday-house/'
BASE = '37bcbc883324bfa6da821f2d76e189452ae488bb'
QUESTION = ('In Birthday House, what happens when I press “Release the light” on the attic '
            'projector, which dial settings make it reveal the picture, and which round state '
            'changes? Explain the complete path from the control to that state change, '
            'including what happens on a miss.')
FORMAT = (' Return only JSON with a claims array; each claim has text and citations '
          '[{path,start,end}]. Use checkout-relative paths and one-based inclusive ranges '
          'of at most eight lines. Use multiple ranges for connecting evidence.')
DIRECT = (' Consult the registered Astrograph server for local source evidence. '
          'Use ordinary local source reads as needed.')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique)


def blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def verify_source(root, variant, freeze):
    """Authenticate the entire export, including the inactive sibling, before grading."""
    root = Path(root).resolve()
    inventory = {}
    for path in root.rglob('*'):
        relative = path.relative_to(root)
        if '.git' in relative.parts:
            continue
        require(not path.is_symlink(), 'source symlink')
        if path.is_file():
            inventory[relative.as_posix()] = blob(path.read_bytes())
    pin = dict(files=len(inventory), manifest_sha256=hashlib.sha256(
        json.dumps(inventory, sort_keys=True).encode()).hexdigest())
    require(pin == freeze['source_pins'][variant], 'stale or different source export')
    for fact in freeze['tasks'][variant]:
        require(inventory.get(fact['path']) == fact['blob'], 'wrong label blob')
    return pin


def evidence(answer, variant, root, freeze, supporting_claims=None):
    """Per-claim coordinate coverage only; semantic and tool audits remain independent."""
    verify_source(root, variant, freeze)
    claims = answer['claims']
    require(isinstance(claims, list) and claims, 'missing claims')
    covered = []
    for claim in claims:
        require(isinstance(claim['text'], str) and claim['text'].strip(), 'empty claim')
        require(isinstance(claim['citations'], list) and claim['citations'], 'uncited claim')
        lines = {}
        for citation in claim['citations']:
            path, start, end = (citation[key] for key in ('path', 'start', 'end'))
            require(isinstance(path, str) and path == Path(path).as_posix()
                    and not Path(path).is_absolute() and not {'.git', '..'}.intersection(Path(path).parts),
                    'invalid citation path')
            require(type(start) is int and type(end) is int and 1 <= start <= end
                    and end - start < 8, 'invalid citation range')
            source = Path(root) / path
            require(source.is_file() and end <= len(source.read_bytes().splitlines()),
                    'citation outside source')
            lines.setdefault(path, set()).update(range(start, end + 1))
        covered.append(lines)
    facts = {}
    for fact in freeze['tasks'][variant]:
        candidates = ([supporting_claims.get(fact['id'], [])] if supporting_claims is not None
                      else ([index] for index in range(len(covered))))
        matching = []
        for indices in candidates:
            require(isinstance(indices, list) and all(type(index) is int and 0 <= index < len(covered)
                    for index in indices), 'invalid supporting claim indices')
            actual = set().union(*(covered[index].get(fact['path'], set()) for index in indices))
            if any(all(set(range(a, b + 1)) <= actual for a, b in alternative)
                   for alternative in fact['alternatives']):
                matching.extend(indices)
        facts[fact['id']] = sorted(set(matching))
    return dict(citation_coverage=all(facts.values()), supporting_claim_indices=facts,
                missing=[key for key, value in facts.items() if not value],
                factual_correctness=None, edit_correctness=None, tool_provenance=None,
                qualified=False)


def freeze(fixture, binary):
    prior = load('qualification_prior', HERE.parent / 'grounded-trace-pairs/study.py')
    pins = prior.verify_sources(fixture / 'original', fixture / 'edited')
    old = read(ROOT / 'benchmarks/native-cli-trial/freeze.json')
    require(sha(binary) == old['binary_sha256'], 'wrong released binary')
    # Independent source review in local-inputs.md supplies these expressions.
    # Each alternative is a set of required inclusive intervals in ONE claim.
    definitions = [
        ('round-origin', 'index.tsx', [[33, 33], [40, 40]], 'Demo obtains perform from useHouseRound.'),
        ('demo-dialogs', 'index.tsx', [[129, 129], [133, 133]], 'Demo forwards perform to HouseDialogs.'),
        ('dialogs-overlay', 'index.tsx', [[258, 258], [262, 262]], 'HouseDialogs forwards perform to Overlays.'),
        ('overlay-inspection', 'index.tsx', [[174, 174]], 'Overlays forwards perform to Inspection.'),
        ('inspection-lantern', 'inspection.tsx', [[152, 152], [159, 159]], 'Projector Inspection spreads its props into Lantern.'),
        ('lantern-callback', 'inspection.tsx', [[263, 263]], 'Lantern receives game and perform from Props.'),
        ('inserted-control', 'inspection.tsx', [[269, 270], [286, 288]], 'The uninserted-slide branch returns before the release control.'),
        ('control-label', 'inspection.tsx', [[314, 314]], 'This handler belongs to Release the light.'),
        ('click', 'inspection.tsx', [[307, 311]], 'Wick guard; distance > 0 sets miss and passes it as keep with project.'),
        ('ui-import', 'inspection.tsx', [[5, 5]], 'UI beamDistance comes from the active rule module.'),
        ('round-import', 'use-house-round.ts', [[2, 2]], 'Round act comes from the active rule module.'),
        ('perform-export', 'use-house-round.ts', [[67, 67], [75, 75]], 'The round returns its local perform callback.'),
        ('react-state', 'use-house-round.ts', [[26, 27]], 'Round game is held in React state.'),
        ('dispatch-commit', 'use-house-round.ts', [[35, 37], [39, 40]], 'Busy transition returns; act(game, action) supplies next; commit calls setGame(next).'),
        ('same-room', 'use-house-round.ts', [[43, 43], [52, 52], [55, 55]], 'Same-room action commits immediately; keep controls dialog close.'),
        ('distance', '@active', [[51, 52]], 'Active Manhattan distance is zero at the checkout-specific target.'),
        ('reveal', '@active', [[54, 54], [56, 56], [60, 61]], 'Inserted slide and lit wick, project and zero distance set revealed; misses return the same state and dials.'),
        ('attic-dispatch', '@active', [[63, 63], [69, 69]], 'act selects the attic reducer at room 2.'),
        ('feedback-render', 'inspection.tsx', [[290, 291]], 'Rendered status uses game and local miss.'),
        ('feedback-miss', 'inspection.tsx', [[330, 330], [333, 333], [335, 335], [337, 337]], 'Distance one asks for one dial; farther miss points to the glass plate.'),
    ]
    tasks = {}
    for variant in ('original', 'edited'):
        active = 'game.ts' if variant == 'original' else 'projector-game.ts'
        facts = []
        for identifier, path, intervals, expected in definitions:
            path = PREFIX + (active if path == '@active' else path)
            data = (fixture / variant / path).read_bytes()
            lines = data.splitlines(keepends=True)
            alternatives = [intervals]
            # Equivalent whole-expression ranges were labeled before any dispatch.
            # Contiguous supersets and split ranges already work through line unions.
            if identifier == 'inserted-control':
                alternatives.append([[269, 270], [279, 285]])
            if identifier == 'reveal':
                alternatives.append([[54, 56], [60, 61]])
            facts.append(dict(id=identifier, path=path, blob=blob(data), expected=expected,
                              alternatives=alternatives,
                              byte_alternatives=[[[sum(map(len, lines[:a-1])),
                                  sum(map(len, lines[:b])) - len(lines[b-1])
                                  + len(lines[b-1].rstrip(b'\r\n'))] for a, b in spans]
                                  for spans in alternatives]))
        tasks[variant] = facts
    templates = {}
    for arm in ('shell', 'directed'):
        command = prior.command('birthday-original', 'native' if arm == 'shell' else 'directed',
                                '/CORPUS', '/BINARY', '/CACHE', '/ANSWER')
        command[-1] = QUESTION + FORMAT + (DIRECT if arm == 'directed' else '')
        templates[arm] = command
    dependencies = [ROOT / p for p in (
        'benchmarks/native-cli-trial/preflight.py',
        'benchmarks/native-cli-trial/audit.py',
        'benchmarks/frontend-lab/grounded-trace-pairs/study.py',
        'benchmarks/frontend-lab/grounded-trace-pairs/prospective-labels.json',
        'benchmarks/zustand-heldout/matched/capture.py',
        'openspec/changes/trace-frontend-behavior/tasks.md',
        'specs/implementation/benchmarks.md')]
    dependencies.append(HERE / 'launch.py')
    return dict(version=1, base=BASE, status='prospective; four scheduled slots',
        client_executable_sha256=old['client_executable_sha256'],
        model_catalog_sha256=old['model_catalog_sha256'], binary_sha256=old['binary_sha256'],
        question=QUESTION, answer_format=FORMAT, directed_suffix=DIRECT, tasks=tasks,
        acceptance=next(c['acceptance'] for c in read(ROOT / 'engineering/tasks.json')
                        if c['id'] == 'frontend-trace-qualification'),
        source_revision=prior.SOURCE_REV, source_tree=prior.SOURCE_TREE, source_pins=pins,
        source_review=dict(path='target/replay-review/local-inputs.md',
                           sha256=sha(ROOT / 'target/replay-review/local-inputs.md'),
                           status='Supplied independent source review, not independent review of this freeze.'),
        source_policy='No source excerpts or raw private transcripts in published artifacts.',
        expected_targets={'original': [1, 2], 'edited': [2, 2]},
        wrong_targets=['Edited inactive game.ts, even with correct answer text.',
                       'engine-puzzles.ts rendering geometry, not the active reveal rule.',
                       'Correct endpoints without HouseDialogs-to-Overlays forwarding.',
                       'Original source export presented as current edited source.'],
        roster=[dict(slot=i, variant=v, arm=a, state='not-launched') for i, (v, a) in enumerate([
            ('original', 'shell'), ('original', 'directed'),
            ('edited', 'directed'), ('edited', 'shell')], 1)],
        settings=dict(client=old['client'], client_sha256=old['client_executable_sha256'],
            model=old['model'], effort='low', model_catalog_sha256=old['model_catalog_sha256'],
            binary_sha256=old['binary_sha256'], deadline_seconds=100, context_window=500000,
            max_launches_per_slot=1, token_limit=None, money_limit=None,
            state='New conversation, full export, private profile and empty cache per slot.',
            arms='Shell has no Astrograph. Directed registers MCP; shell fallback retained.',
            scope='Source-only read scope; deny oracle, this repo, siblings and receipts; no shell network.',
            command_templates=templates),
        dependency_sha256={str(p.relative_to(ROOT)): sha(p) for p in dependencies},
        implementation_sha256=sha(__file__),
        gate='All four fresh sessions must pass independent factual, per-claim citation, edit and provenance review. Otherwise stopped; no cost study.',
        qualification='Coordinate coverage alone never qualifies an answer. A blind reviewer may '
                      'bind more than one supporting claim to the same fact. Missing review stays unknown.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'verify', 'score'))
    parser.add_argument('--fixture', type=Path, required=True)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--answer', type=Path)
    parser.add_argument('--variant', choices=('original', 'edited'))
    args = parser.parse_args()
    candidate = freeze(args.fixture.resolve(), args.binary.resolve())
    if args.action == 'freeze':
        with (HERE / 'freeze.json').open('x') as stream:
            json.dump(candidate, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
    else:
        frozen = read(HERE / 'freeze.json')
        require(candidate == frozen, 'prospective freeze or its inputs changed')
        for variant in ('original', 'edited'):
            verify_source(args.fixture / variant, variant, frozen)
        if args.action == 'score':
            require(args.variant and args.answer, 'score needs --variant and --answer')
            print(json.dumps(evidence(read(args.answer), args.variant,
                                      args.fixture / args.variant, frozen), indent=2))
        else:
            print('Freeze and both complete source exports verified; no model launched.')


if __name__ == '__main__':
    main()
