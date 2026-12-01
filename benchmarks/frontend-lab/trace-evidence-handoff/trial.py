"""Freeze and verify the held-out handoff trial; coordinates never prove semantics."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

from proxy import GUIDANCE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '054c6f63414fb67fafd618d0cf8dfe6153755e46'
PREFIX = 'demos/merge-bouncer/'
QUESTION = ('In Merge Bouncer, what happens to the round clock when I click the extra-time '
            'button once or try to use it again? Trace the click to the game state, with source citations.')
FORMAT = (' Return only JSON with a claims array; each claim has text and citations '
          '[{path,start,end}]. Use checkout-relative paths and one-based inclusive line ranges.')
ROSTER = [dict(slot=i, variant=v, arm=a) for i, (v, a) in enumerate([
    ('original', 'shell'), ('original', 'released'), ('original', 'candidate'),
    ('edited', 'candidate'), ('edited', 'released'), ('edited', 'shell')], 1)]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prior = load('handoff_qualification', HERE.parent / 'trace-qualification/qualification.py')
sha, read, require, blob = prior.sha, prior.read, prior.require, prior.blob
study = load('handoff_command_study', HERE.parent / 'grounded-trace-pairs/study.py')


def command(arm, stage, binary, client):
    corpus = stage / 'corpus'
    argv = study.command('birthday-original', 'native' if arm == 'shell' else 'available',
                         corpus, binary, stage / 'cache', stage / 'answer')
    argv[0], argv[-1] = str(client), QUESTION + FORMAT
    if arm == 'shell':
        return argv
    kept, index = [], 1
    while index < len(argv):
        if argv[index] == '-c' and argv[index+1].startswith((
                'mcp_servers.astrograph.command=', 'mcp_servers.astrograph.args=')):
            index += 2
        else:
            kept.append(argv[index])
            index += 1
    return [str(stage / 'tools/astrograph-codex'), str(corpus), *kept]


def source_pin(root):
    inventory = {}
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if '.git' in relative.parts:
            continue
        require(not path.is_symlink(), 'source symlink')
        if path.is_file():
            inventory[relative.as_posix()] = blob(path.read_bytes())
    return dict(files=len(inventory), manifest_sha256=hashlib.sha256(
        json.dumps(inventory, sort_keys=True).encode()).hexdigest())


def verify_source(root, variant, frozen):
    require(source_pin(root) == frozen['source_pins'][variant], 'stale or different full export')


def evidence(answer, variant, root, frozen, supporting_claims=None):
    verify_source(root, variant, frozen)
    require(isinstance(answer.get('claims'), list) and answer['claims'], 'missing claims')
    coverage, lengths = [], []
    for claim in answer['claims']:
        require(isinstance(claim.get('text'), str) and claim['text'].strip(), 'empty claim')
        require(isinstance(claim.get('citations'), list) and claim['citations'], 'uncited claim')
        lines = {}
        for citation in claim['citations']:
            path, start, end = (citation[k] for k in ('path', 'start', 'end'))
            require(isinstance(path, str) and path == Path(path).as_posix()
                and not Path(path).is_absolute() and not {'.git', '..'}.intersection(Path(path).parts),
                'invalid citation path')
            require(type(start) is int and type(end) is int and 1 <= start <= end, 'invalid lines')
            target = root / path
            require(target.is_file() and end <= len(target.read_bytes().splitlines()), 'citation outside source')
            lines.setdefault(path, set()).update(range(start, end + 1))
            lengths.append(end - start + 1)
        coverage.append(lines)
    missing, supporting = [], {}
    for fact in frozen['tasks'][variant]:
        indices = (supporting_claims or {}).get(fact['id'], [])
        require(isinstance(indices, list) and all(type(i) is int and 0 <= i < len(coverage)
                                                for i in indices), 'invalid claim indices')
        actual = set().union(*(coverage[i].get(fact['path'], set()) for i in indices))
        found = any(all(set(range(a, b + 1)) <= actual for a, b in alternative)
                    for alternative in fact['alternatives'])
        supporting[fact['id']] = indices if found else []
        if not found:
            missing.append(fact['id'])
    return dict(citation_coverage=not missing, missing=missing,
        supporting_claim_indices=supporting, factual_correctness=None, tool_provenance=None,
        qualified=False, citation_format=dict(valid=True, longest_range=max(lengths),
        ranges=len(lengths), historical_eight_line_cap_pass=max(lengths) <= 8))


def outcome(rows):
    if len(rows) != 6 or {r.get('slot') for r in rows} != set(range(1, 7)):
        return dict(name=None, measured_savings=False, reason='Six retained sessions required; trial pending.')
    if not all(r.get('independent_review') is True for r in rows):
        return dict(name=None, measured_savings=False, reason='Independent audit pending.')
    # Each boolean must be established by the controller's independent, digest-bound review.
    failed = []
    for plan in ROSTER:
        r = next(r for r in rows if r['slot'] == plan['slot'])
        checks = ['tool_offer_audit', 'source_delivery_audit', 'launch_audit']
        if plan['arm'] != 'released':
            checks += ['complete', 'factual_correctness', 'active_source', 'citation_support']
        missing = [k for k in checks if r.get(k) is not True]
        if missing:
            failed.append(dict(slot=r['slot'], checks=missing))
        if plan['arm'] == 'candidate' and r.get('natural_active_binding_evidence') is not True:
            failed.append(dict(slot=r['slot'], checks=['natural_active_binding_evidence']))
    return dict(name='stopped' if failed else 'qualified', measured_savings=False,
                failed=failed, reason='Frozen gates checked; no effectiveness or savings comparison.')


def freeze(fixture, binary, catalog):
    definitions = [
        ('control', 'index.tsx', [[337, 337], [352, 352]], 'Running control dispatches extend; flag disables repeat.'),
        ('hook-state', 'index.tsx', [[80, 81], [83, 84]], 'Hook owns a stable current round and redraw.'),
        ('handler-return', 'index.tsx', [[136, 137], [140, 140]], 'Hook returns the choose handler and round.'),
        ('component-wiring', 'index.tsx', [[270, 270], [276, 277]], 'Component consumes the hook handler and current state.'),
        ('handler', 'index.tsx', [[128, 129], [131, 131], [134, 134]], 'Running guard calls act on live state then refreshes.'),
        ('active-binding', 'index.tsx', [[4, 4], [13, 13]], 'Imported act name and current module specifier.'),
        ('playing-guard', '@active', [[259, 260]], 'Rule ignores ended rounds.'),
        ('extend-once', '@active', [[269, 273], [275, 276]], 'First extend sets flag and adds the current increment to remaining and deadline; repeat changes nothing.'),
        ('tick-deadline', '@active', [[229, 232], [248, 249]], 'Later valid ticks use deadline minus elapsed.'),
        ('clock-display', 'index.tsx', [[314, 314], [152, 153], [169, 169]], 'HUD receives current state and displays remaining.'),
    ]
    tasks = {}
    for variant in ('original', 'edited'):
        tasks[variant] = []
        for identifier, name, spans, expected in definitions:
            name = ('rules.ts' if variant == 'original' else 'deadline-rules.ts') if name == '@active' else name
            path = PREFIX + name
            raw = (fixture / variant / path).read_bytes()
            lines = raw.splitlines(keepends=True)
            tasks[variant].append(dict(id=identifier, path=path, blob=blob(raw),
                expected=expected, alternatives=[spans], byte_alternatives=[[
                    [sum(map(len, lines[:a-1])), sum(map(len, lines[:b-1])) + len(lines[b-1].rstrip(b'\r\n'))]
                    for a, b in spans]]))
    pins = {v: source_pin(fixture / v) for v in ('original', 'edited')}
    require(pins == {
        'original': {'files': 566, 'manifest_sha256': 'be7d1ca31a981177d510e77ed50f427050d28ba2cc398bbda8a13a2ead13128d'},
        'edited': {'files': 567, 'manifest_sha256': 'b57d7695cc045e0fb2ca23d5ce22de9a524b65acc93511d03a49eec638814062'}},
        'independent full-source manifests differ')
    old = read(HERE.parent / 'trace-qualification/freeze.json')
    require(sha(binary) == old['binary_sha256'] and sha(catalog) == old['model_catalog_sha256'],
            'release or catalog changed')
    client = Path(shutil.which('codex')).resolve()
    require(sha(client) == old['client_executable_sha256'], 'client changed')
    contract = next(c for c in read(ROOT / 'engineering/tasks.json')
                    if c['id'] == 'frontend-trace-evidence-handoff')
    files = [HERE / name for name in ('trial.py', 'proxy.py', 'launch.py', 'collect.py', 'replay.py',
                                     'rules.mjs', 'test_trial.py', 'audit_probes.py')]
    files += [ROOT / p for p in ('bin/astrograph-codex',
        'benchmarks/native-cli-trial/preflight.py', 'benchmarks/native-cli-trial/audit.py',
        'benchmarks/frontend-lab/trace-qualification/qualification.py',
        'benchmarks/frontend-lab/trace-qualification/collect.py',
        'benchmarks/frontend-lab/grounded-trace-pairs/study.py',
        'benchmarks/frontend-lab/grounded-trace-pairs/audit_live.py',
        'benchmarks/zustand-heldout/matched/capture.py',
        'openspec/changes/trace-frontend-behavior/tasks.md',
        'specs/architecture/agent-interfaces.md', 'specs/implementation/benchmarks.md')]
    return dict(version=1, base=BASE, contract=contract, question=QUESTION, answer_format=FORMAT,
        treatment=dict(surface='initialize.result.instructions', text=GUIDANCE,
            client_delivery='Developer-role tool_search description source entry; verified by provider request.',
            control='Identical proxy forwarding the original initialize response.', product_change=False),
        source_revision='1f7ac856af8054cdc1fedd9a9d54637fb2415771',
        source_tree='48cf57078af22a87803f92059ccc4e4478211380', source_pins=pins, tasks=tasks,
        source_review=dict(path='target/replay-review/held-out-source.md',
            sha256=sha(ROOT / 'target/replay-review/held-out-source.md'), independent=True,
            scope='Source and held-out selection; review of this freeze still pending.'),
        source_policy='Existing local Frontend Lab corpus; publish identities and original labels, no source or private transcripts.',
        expected_increment={'original': 10, 'edited': 7}, roster=ROSTER,
        settings=dict(client=old['settings']['client'], model=old['settings']['model'], effort='low', context_window=500000,
            deadline_seconds=100, max_launches_per_slot=1, token_limit=None, money_limit=None,
            isolation='Private ephemeral profile, full source export, empty per-slot cache; no shell network; own source only.',
            prompt=QUESTION + FORMAT, tool_hints=False, launcher='Unchanged bin/astrograph-codex for both MCP arms.',
            command_templates={arm: command(arm, Path('/SLOT'), '/BINARY', '/CLIENT')
                               for arm in ('shell', 'released', 'candidate')}),
        client_executable_sha256=sha(client), binary_sha256=sha(binary), model_catalog_sha256=sha(catalog),
        artifact_sha256={str(p.relative_to(ROOT)): sha(p) for p in files},
        optional_claims={'initial-state': 'If asserted, cite active module 166–182.',
            'expiration': 'If asserted, cite active module 253–255.',
            'sound': 'If asserted, cite index.tsx 130–132.',
            'feedback': 'If asserted, cite active module 274. To mention displayed feedback, also cite index.tsx 343.',
            'visible-button-label': 'If asserted, cite index.tsx 353; the label does not prove the inline state update.'},
        negative_controls=['Inactive rules.ts on retarget, even with correct answer prose.',
            'Unchanged +10 button label on edited source.', 'Correct rule without imported-name/specifier proof.',
            'Correct endpoints without hook-to-component handler and state forwarding.',
            'Original export or same-length changed bytes claimed as current edited evidence.',
            'Citations on an unrelated claim used to cover missing source support.'],
        scoring='Independent digest-bound semantic review maps supporting claims to each required fact; '
            'coordinate coverage cannot qualify. Reject unsupported material claims. Report JSON/range format separately.',
        gate='Six retained audited sessions. Shell and candidate complete on both versions; candidate naturally uses '
            'Astrograph evidence for active binding twice. Preserve all released, fallback, negative and failed results. '
            'A failed gate stops; no cost or savings claims.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'verify'))
    parser.add_argument('--fixture', type=Path, required=True)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--catalog', type=Path, required=True)
    args = parser.parse_args()
    frozen = freeze(args.fixture.resolve(), args.binary.resolve(), args.catalog.resolve())
    if args.action == 'freeze':
        with (HERE / 'freeze.json').open('x') as stream:
            json.dump(frozen, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
    else:
        require(read(HERE / 'freeze.json') == frozen, 'freeze or its authenticated inputs changed')
        print('Freeze, independent manifests, source labels, release, client and catalogue verified; no model launched.')


if __name__ == '__main__':
    main()
