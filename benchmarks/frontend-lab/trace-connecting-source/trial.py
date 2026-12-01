"""Prospective connecting-source protocol. No provider clients are launched here."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

from proxy import GUIDANCE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '7be2226855a6314c26ff4dd94e34669a6b8ec42d'
INTERACTIONS = ('dependency-map', 'render-detective')
FORMAT = (' Return only JSON with a claims array; each claim has text and citations '
          '[{path,start,end}]. Use checkout-relative paths and one-based inclusive line ranges.')
ROSTER = [dict(slot=i, interaction=task, variant=variant, arm=arm)
    for i, (task, variant, arm) in enumerate([
        (task, variant, arm) for task in INTERACTIONS
        for variant, arms in [('original', ('shell', 'candidate')),
                              ('edited', ('candidate', 'shell'))]
        for arm in arms], 1)]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # Prior benchmark helpers add directories to sys.path. Keep their imports
    # local so a later `collect` or `trial` cannot silently select another study.
    previous = sys.path[:]
    try:
        sys.path.insert(0, str(path.parent))
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = previous
    return module


legacy = load('connecting_legacy', HERE.parent / 'trace-evidence-handoff/trial.py')
sha, read, require, blob = legacy.sha, legacy.read, legacy.require, legacy.blob
source_pin, verify_source, evidence = legacy.source_pin, legacy.verify_source, legacy.evidence


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def command(arm, stage, binary, client, question):
    require(arm in ('shell', 'candidate'), 'unknown arm')
    argv = legacy.command(arm, stage, binary, client)
    argv[-1] = question + FORMAT
    return argv


def safe_path(root, relative):
    path = Path(relative)
    require(isinstance(relative, str) and relative and not path.is_absolute()
            and relative == path.as_posix() and not {'.git', '..'}.intersection(path.parts),
            'invalid source path')
    target = root / path
    require(target.resolve().is_relative_to(root.resolve()) and target.is_file(),
            'source path escapes checkout or is absent')
    return target


def authenticate(row, root, expected=None):
    """Authenticate current bytes and, when pinned, the whole expected endpoint."""
    raw = safe_path(root, row['path']).read_bytes()
    start, end = row['start_byte'], row['end_byte']
    require(all(type(row[k]) is int for k in ('start_byte', 'end_byte', 'start_line', 'end_line'))
            and 0 <= start < end <= len(raw),
            'invalid byte interval')
    require(raw[start:end] == row['excerpt'].encode(), 'excerpt differs from live bytes')
    require(row['start_line'] == raw[:start].count(b'\n') + 1 and
            row['end_line'] == raw[:end-1].count(b'\n') + 1, 'display lines differ from bytes')
    if 'blob' in row:
        require(row['blob'] == blob(raw), 'source blob differs')
    if expected is not None:
        require(expected['blob'] == blob(raw), 'pinned source identity differs')
        require(all(row[k] == expected[k] for k in
            ('path', 'start_byte', 'end_byte', 'start_line', 'end_line')),
            'endpoint differs from complete frozen span')
    return digest(raw[start:end])


def validate_labels(labels):
    """Validate independent labels against disk; do not infer missing semantic labels."""
    require(set(labels['interactions']) == set(INTERACTIONS), 'need two frozen interactions')
    root = Path(labels['fixture_root']).resolve()
    require(labels['source_revision'] and labels['source_tree'], 'missing source identities')
    for interaction, task in labels['interactions'].items():
        require(isinstance(task['question'], str) and task['question'].strip(), 'missing plain question')
        require(set(task['tasks']) == {'original', 'edited'}, 'missing source version labels')
        for variant, facts in task['tasks'].items():
            checkout = root / interaction / variant
            verify_source(checkout, variant, task)
            ids = [f['id'] for f in facts]
            require(facts and len(ids) == len(set(ids)), 'empty or duplicate fact IDs')
            for fact in facts:
                raw = safe_path(checkout, fact['path']).read_bytes()
                require(fact['blob'] == blob(raw) and fact['expected'].strip(), 'invalid fact identity')
                lines = raw.splitlines(keepends=True)
                alternatives = fact['alternatives']
                require(alternatives, 'empty citation alternatives')
                byte_alternatives = []
                for alternative in alternatives:
                    require(alternative, 'empty alternative')
                    spans = []
                    for a, b in alternative:
                        require(type(a) is int and type(b) is int and 1 <= a <= b <= len(lines),
                                'citation alternative outside source')
                        spans.append([sum(map(len, lines[:a-1])),
                            sum(map(len, lines[:b-1])) + len(lines[b-1].rstrip(b'\r\n'))])
                    byte_alternatives.append(spans)
                require(fact['byte_alternatives'] == byte_alternatives,
                        'byte and line citation alternatives differ')
            connections = task['connecting_fact_ids'][variant]
            require(connections and set(connections) <= set(ids), 'missing connecting fact labels')
            spans = task['connecting_spans'][variant]
            require(spans and {span['fact_id'] for span in spans} == set(connections),
                    'material connecting spans do not match connecting facts')
            for span in spans:
                fact = next(f for f in facts if f['id'] == span['fact_id'])
                require(span['path'] == fact['path'] and span['blob'] == fact['blob'],
                        'connecting span source differs from its fact')
                lines = safe_path(checkout, span['path']).read_bytes().splitlines(keepends=True)
                first, last = span['start_line'], span['end_line']
                require(type(first) is int and type(last) is int and 1 <= first <= last <= len(lines),
                        'invalid connecting span display range')
                start = sum(map(len, lines[:first-1]))
                end = sum(map(len, lines[:last-1])) + len(lines[last-1].rstrip(b'\r\n'))
                require(type(span['start_byte']) is int and type(span['end_byte']) is int and
                        (span['start_byte'], span['end_byte']) == (start, end) and
                        any(a <= start < end <= b for alternative in fact['byte_alternatives']
                            for a, b in alternative),
                        'connecting span differs from its frozen fact')
    return root


def roster(rows, arm_key='treatment'):
    expected = {(p['slot'], p['interaction'], p['variant'], p['arm']) for p in ROSTER}
    require(all(type(r['slot']) is int for r in rows), 'slot must be integer')
    actual = [(r['slot'], r['interaction'], r['variant'], r[arm_key]) for r in rows]
    require(len(actual) == 8 and set(actual) == expected, 'frozen roster identity differs')


def outcome(rows):
    if len(rows) != 8:
        return dict(name=None, measured_savings=False, reason='Eight retained sessions required; pending.')
    roster(rows)
    if not all(r.get('independent_review') is True for r in rows):
        return dict(name=None, measured_savings=False, reason='Independent digest-bound grades pending.')
    failed = []
    for row in rows:
        keys = ['launch_audit', 'tool_offer_audit', 'first_request_guidance_audit']
        hashes = ['event_sha256', 'source_manifest_sha256', 'criteria_sha256']
        if row['treatment'] == 'candidate':
            keys += ['source_delivery_audit', 'final_message_audit', 'complete',
                     'factual_correctness', 'active_source', 'citation_support',
                     'natural_connecting_evidence']
            hashes.append('answer_sha256')
        missing = [k for k in keys if row.get(k) is not True]
        for key in hashes:
            value = row.get(key)
            if not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
                missing.append(key)
        if row['treatment'] == 'candidate' and row.get('state') != 'completed':
            missing.append('completed')
        if missing:
            failed.append(dict(slot=row['slot'], checks=missing))
    return dict(name='stopped' if failed else 'qualified', failed=failed, measured_savings=False,
                reason='No comparative quality, unique contribution or cost claim.')


def freeze(labels_path, binary, catalog, preflight):
    labels = read(labels_path)
    validate_labels(labels)
    # Actual receipt verification is repeated at launch; a boolean is not a receipt.
    guidance = load('connecting_visibility', HERE / 'guidance.py')
    visibility = guidance.inspect_pair(preflight)
    client = Path(shutil.which('codex')).resolve()
    require(visibility['pins'] == dict(client=sha(client), binary=sha(binary), catalog=sha(catalog),
            proxy=sha(HERE / 'proxy.py'), wrapper=sha(ROOT / 'bin/astrograph-codex')),
            'preflight/current executable or catalogue mismatch')
    source_note = labels_path.parent / 'held-out-source.md'
    require(source_note.is_file(), 'missing independent source review')
    artifacts = [*sorted(HERE.glob('*.py')), *sorted(HERE.glob('*.mjs'))]
    artifacts += [ROOT / p for p in (
        'bin/astrograph-codex', 'benchmarks/native-cli-trial/preflight.py',
        'benchmarks/native-cli-trial/audit.py',
        'benchmarks/frontend-lab/trace-evidence-handoff/trial.py',
        'benchmarks/frontend-lab/trace-qualification/qualification.py',
        'benchmarks/frontend-lab/trace-qualification/collect.py',
        'benchmarks/frontend-lab/grounded-trace-pairs/study.py',
        'benchmarks/frontend-lab/grounded-trace-pairs/audit_live.py',
        'benchmarks/zustand-heldout/matched/capture.py')]
    return dict(version=1, base=BASE, contract=next(c for c in read(ROOT / 'engineering/tasks.json')
        if c['id'] == 'frontend-trace-connecting-source'), roster=ROSTER,
        labels_sha256=sha(labels_path), source_revision=labels['source_revision'],
        source_tree=labels['source_tree'], source_origin=labels['source_origin'],
        independent_source_review_sha256=sha(source_note),
        interactions={key: {k: v for k, v in task.items() if k != 'fixture_path'}
                      for key, task in labels['interactions'].items()},
        treatment=dict(surface='initialize.result.instructions', text=GUIDANCE,
            product_change=False, control='Shell only; no server or extra guidance.'),
        guidance_preflight=visibility, settings=dict(model=legacy.study.MODEL, effort='low',
            client=legacy.study.VERSION, deadline_seconds=100, max_launches_per_slot=1,
            context_window=500000, token_limit=None, money_limit=None,
            isolation='Fresh source export, ephemeral client profile and empty private per-slot cache.',
            answer_format=FORMAT),
        client_executable_sha256=sha(client), binary_sha256=sha(binary), model_catalog_sha256=sha(catalog),
        artifact_sha256={str(p.relative_to(ROOT)): sha(p) for p in artifacts},
        grading='Blind independent semantics bound to final completed message, source manifest and criteria digest. '
            'Citations must occur in the corresponding supporting claims. Coordinate coverage alone cannot qualify.',
        attribution='Join actual Astrograph call IDs to provider-visible exact current-source spans and '
            'supporting final citations. Record shell overlap separately; overlap means joint delivery, '
            'unique contribution unknown. Unknown provenance never qualifies.',
        gate='All four prototype answers complete with naturally retrieved cited connecting evidence; '
            'shell results reported without requiring shell success. Stop on any missing prototype requirement.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'verify'))
    for name in ('labels', 'binary', 'catalog', 'preflight'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    frozen = freeze(args.labels, args.binary.resolve(), args.catalog.resolve(), args.preflight.resolve())
    if args.action == 'freeze':
        with (HERE / 'freeze.json').open('x') as out:
            out.write(json.dumps(frozen, indent=2, ensure_ascii=False) + '\n')
    else:
        require(read(HERE / 'freeze.json') == frozen, 'frozen inputs changed')
        print('Source, labels, executable pins and both first-request controls verified; no model launched.')


if __name__ == '__main__':
    main()
