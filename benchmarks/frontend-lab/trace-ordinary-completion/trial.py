"""Frozen ordinary-client qualification. No source packets and no model calls here."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

from proxy import GUIDANCE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '4c30a1200c1f43727c97be281a5b5a5b99fba735'
PREFIX = 'demos/web-worker-comparison/'
QUESTION = ('In Room to think, with 500,000 selected, what happens when I click Compare on main thread? '
            'Trace how the button reaches the calculation, what range it actually counts, and which '
            'component owns the state behind the status line. Cite the source at each step.')
FORMAT = (' Return only JSON with a claims array; each claim has text and citations '
          '[{path,start,end}]. Use checkout-relative paths and one-based inclusive line ranges.')
ROSTER = [dict(slot=i, variant=v, arm=a) for i, (v, a) in enumerate([
    ('original', 'shell'), ('original', 'candidate'), ('edited', 'candidate'), ('edited', 'shell')], 1)]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prior = load('ordinary_qualification', HERE.parent / 'trace-qualification/qualification.py')
sha, read, require, blob = prior.sha, prior.read, prior.require, prior.blob
study = load('ordinary_command_study', HERE.parent / 'grounded-trace-pairs/study.py')
# Reuse the established source inventory, citation validator and command builder.
legacy = load('ordinary_preserved_handoff', HERE.parent / 'trace-evidence-handoff/trial.py')
source_pin, verify_source, evidence = legacy.source_pin, legacy.verify_source, legacy.evidence


def command(arm, stage, binary, client):
    require(arm in ('shell', 'candidate'), 'unknown arm')
    argv = legacy.command(arm, stage, binary, client)
    argv[-1] = QUESTION + FORMAT
    return argv


def outcome(rows):
    if len(rows) != 4 or {r.get('slot') for r in rows} != set(range(1, 5)):
        return dict(name=None, measured_savings=False, reason='Four retained sessions required; pending.')
    if not all(r.get('independent_review') is True for r in rows):
        return dict(name=None, measured_savings=False, reason='Independent audit pending.')
    failed = []
    for plan in ROSTER:
        row = next(r for r in rows if r['slot'] == plan['slot'])
        checks = ['tool_offer_audit', 'source_delivery_audit', 'launch_audit', 'complete',
                  'factual_correctness', 'active_source', 'citation_support']
        if plan['arm'] == 'candidate':
            checks += ['natural_active_binding_evidence', 'unique_cited_binding_attribution']
        missing = [key for key in checks if row.get(key) is not True]
        if missing:
            failed.append(dict(slot=plan['slot'], checks=missing))
    return dict(name='stopped' if failed else 'qualified', failed=failed, measured_savings=False,
                reason='No comparative effectiveness or cost trial.')


def freeze(fixture, binary, catalog):
    visibility = load('ordinary_visibility_check', HERE / 'guidance.py').inspect(
        (ROOT / 'target/replay-review/guidance-probe').resolve())
    definitions = [
        ('control', 'index.tsx', [[120, 121]], 'Named button forwards click to runMain.'),
        ('state-owner', 'index.tsx', [[16, 17], [20, 20]], 'Workers owns the selected limit and status state.'),
        ('handler', 'index.tsx', [[83, 84], [86, 86]], 'runMain begins main mode and synchronously passes countPrimes(limit) result to finish.'),
        ('active-binding', 'index.tsx', [[6, 6]], 'Local named import binds countPrimes to the current implementation.'),
        ('count-range', '@active', None, 'Counts 2 plus odd primes through the active inclusive bound: 500,000 original; capped at 100,000 edited.'),
        ('completion-status', 'index.tsx', [[32, 32], [41, 41], [46, 46], [51, 51], [54, 54]], 'begin initializes the frame observer. Its completion callback in finish writes the returned count into status.'),
        ('status-render', 'index.tsx', [[150, 151]], 'The status region renders that same component-owned status state.'),
    ]
    tasks = {}
    for variant in ('original', 'edited'):
        tasks[variant] = []
        for identifier, name, spans, expected in definitions:
            if name == '@active':
                name = 'compute.ts' if variant == 'original' else 'main-thread-compute.ts'
                spans = [[7, 8], [18, 18]] if variant == 'original' else [[7, 9], [19, 19]]
            path = PREFIX + name
            raw = (fixture / variant / path).read_bytes()
            lines = raw.splitlines(keepends=True)
            tasks[variant].append(dict(id=identifier, path=path, blob=blob(raw), expected=expected,
                alternatives=[spans], byte_alternatives=[[[sum(map(len, lines[:a-1])),
                    sum(map(len, lines[:b-1])) + len(lines[b-1].rstrip(b'\r\n'))] for a, b in spans]]))
    pins = {v: source_pin(fixture / v) for v in ('original', 'edited')}
    require(pins == {
        'original': dict(files=566, manifest_sha256='be7d1ca31a981177d510e77ed50f427050d28ba2cc398bbda8a13a2ead13128d'),
        'edited': dict(files=567, manifest_sha256='515b66f8fec201ba92f31633fce2bdd5cec74cd5d7a48e2f88b19630415b49af')},
        'independent full-source manifests differ')
    old = read(HERE.parent / 'trace-evidence-handoff/freeze.json')
    client = Path(shutil.which('codex')).resolve()
    require(sha(client) == old['client_executable_sha256'] and sha(binary) == old['binary_sha256']
            and sha(catalog) == old['model_catalog_sha256'], 'client, release or catalogue changed')
    require(GUIDANCE == (ROOT / 'target/replay-review/guidance.txt').read_text().strip(), 'guidance changed')
    artifacts = [HERE / p for p in ('trial.py', 'proxy.py', 'launch.py', 'collect.py', 'replay.py',
                                   'rules.mjs', 'test_trial.py', 'guidance.py')]
    artifacts += [ROOT / p for p in old['artifact_sha256'] if not p.startswith(
        'benchmarks/frontend-lab/trace-evidence-handoff/')]
    artifacts += [HERE.parent / 'trace-evidence-handoff/trial.py',
                  HERE.parent / 'trace-evidence-handoff/freeze.json']
    return dict(version=1, base=BASE, contract=next(c for c in read(ROOT / 'engineering/tasks.json')
        if c['id'] == 'frontend-trace-ordinary-completion'), question=QUESTION, answer_format=FORMAT,
        treatment=dict(surface='initialize.result.instructions', text=GUIDANCE, product_change=False,
            control='Shell only; no MCP server or guidance.',
            delivery='Exact instructions in developer-role source guidance, verified before dispatch.'),
        source_revision='1f7ac856af8054cdc1fedd9a9d54637fb2415771',
        source_tree='48cf57078af22a87803f92059ccc4e4478211380', source_pins=pins, tasks=tasks,
        source_review=dict(path='target/replay-review/held-out-source.md',
            sha256=sha(ROOT / 'target/replay-review/held-out-source.md'), independent=True,
            scope='Independent action, retarget and labels; exact freeze review reserved for controller.'),
        guidance_preflight=visibility,
        source_policy='Local Frontend Lab corpus; publish identities and original labels, no source or private transcripts.',
        retarget='Copy compute.ts to main-thread-compute.ts; cap inclusive bound at 100_000; change only index.tsx local countPrimes import. Old worker target remains.',
        expected_count={'original': 41538, 'edited': 9592}, roster=ROSTER,
        settings=dict(client=old['settings']['client'], model=old['settings']['model'], effort='low',
            context_window=500000, deadline_seconds=100, max_launches_per_slot=1,
            token_limit=None, money_limit=None, isolation=old['settings']['isolation'],
            prompt=QUESTION + FORMAT, tool_hints=False, launcher='Unchanged bin/astrograph-codex.',
            command_templates={arm: command(arm, Path('/SLOT'), '/BINARY', '/CLIENT') for arm in ('shell', 'candidate')}),
        client_executable_sha256=sha(client), binary_sha256=sha(binary), model_catalog_sha256=sha(catalog),
        artifact_sha256={str(p.relative_to(ROOT)): sha(p) for p in artifacts},
        negative_controls=['Inactive compute.ts on edited main-thread path even with correct prose.',
            'Selected 500,000 substituted for actual capped bound.', 'Current rule without import proof.',
            'Control and rule without state ownership, handler/result forwarding or status rendering.',
            'Stale original export or same-length changed bytes.', 'Unrelated claim citation laundering.',
            'Shell/MCP overlap treated as unknown attribution unless independently uniquely verified.'],
        optional_claims='Exact prime count, divisibility algorithm, error handling, frame timing, worker behavior and measurements need additional supporting citations if asserted; not required for the question. Running-status wording needs index.tsx 51–55; selection control behavior needs 99–102 and 109. Button disabling needs 120. Selected limit handoff is already required by state-owner and handler.',
        scoring='Independent answer-digest-bound semantic review maps claims to frozen facts. Coordinates alone never qualify. Preserve failed, mixed and zero-use sessions.',
        attribution=[
            'Join the provider-visible response to the actual Astrograph call ID. Authenticate path, exact source bytes and offsets, including partial line endpoints.',
            'Require a material final binding citation supported by that response. Inspect all shell outputs delivered before the answer, including numbered reads, plain ranges and whole-file reads.',
            'Record attribution as unknown when shell supplied the same cited material or when an unrecognized response prevents ruling out overlap. Preserve observed tool selection and delivery independently.',
        ],
        gate='Exactly four independently audited complete current-source answers, with uniquely attributable cited material Astrograph binding evidence in both prototypes. Otherwise stopped; no cost comparison.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'verify'))
    for name in ('fixture', 'binary', 'catalog'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    frozen = freeze(args.fixture.resolve(), args.binary.resolve(), args.catalog.resolve())
    if args.action == 'freeze':
        with (HERE / 'freeze.json').open('x') as stream:
            json.dump(frozen, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
    else:
        require(read(HERE / 'freeze.json') == frozen, 'frozen inputs changed')
        print('Source, labels, release, client, catalogue and frozen artifacts verified; no model launched.')


if __name__ == '__main__':
    main()
