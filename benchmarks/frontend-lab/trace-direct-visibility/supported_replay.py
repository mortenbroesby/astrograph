"""Supported offline assessment of the unchanged, independently graded roster.

No packet creation, dispatch, or grading entry point is exposed here.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '6abf7a9641a1c030163de58b768d79994ce63852'
FREEZE_SHA256 = 'd4d1ee6a49f28d44645dcdfe440a8c8e3351ef18b4dce35f0a35330b021391e0'
CONTINUATION_SHA256 = '5ca8662eba5027730e8a9b4fad0586bf79d03f4cb4b2358f03e48a87b45f0b09'

MANIFEST_SHA256 = 'b118b334066fffe19a2a0000e16cd42c06d5c8d435407458b4e9849aff0d1fbe'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def trusted_inputs():
    """Check pins against Git objects, not a mutable local dependency manifest."""
    manifest_bytes = (HERE / 'replay-dependencies.json').read_bytes()
    require(hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST_SHA256,
            'Dependency manifest bytes differ')
    manifest = json.loads(manifest_bytes)
    require(manifest['approved_main'] == BASE, 'Dependency base differs')
    expected = {}
    for relative, digest in manifest['sha256'].items():
        raw = subprocess.check_output(['git', '-C', ROOT, 'show', f'{BASE}:{relative}'])
        require(hashlib.sha256(raw).hexdigest() == digest, f'Unapproved dependency pin: {relative}')
        expected[ROOT / relative] = raw
    frozen = json.loads((HERE / 'freeze.json').read_bytes())
    require(frozen['approved_main'] == BASE, 'Freeze base differs')
    # Freeze identity is pinned independently of its artifact map.
    require(hashlib.sha256((HERE/'freeze.json').read_bytes()).hexdigest() == FREEZE_SHA256,
            'Freeze bytes differ')
    for name, digest in frozen['artifacts'].items():
        path = HERE / name
        raw = path.read_bytes()
        require(path.parent == HERE and hashlib.sha256(raw).hexdigest() == digest,
                f'Frozen artifact differs: {name}')
        expected[path] = raw
    continuation = HERE / 'continuation_replay.py'
    require(hashlib.sha256(continuation.read_bytes()).hexdigest() == CONTINUATION_SHA256,
            'Continuation correction bytes differ')
    expected[continuation] = continuation.read_bytes()
    for path, raw in expected.items():
        require(not path.is_symlink() and path.read_bytes() == raw, f'Stale dependency: {path}')
    return expected


def execution_guard(expected):
    """Verify source before execution, including explicit spec loaders and shadows.

    Compare compiled code too: a stale/tampered pyc cannot bypass source pins.
    This is an integrity check for repository helpers, not a Python sandbox.
    """
    names = {path.stem for path in expected if path.suffix == '.py'}
    compiled = {}

    def check(code):
        filename = code.co_filename
        if filename.startswith('<'):
            return
        path = Path(filename).absolute()
        if path.is_relative_to(ROOT) or path.stem in names:
            require(path in expected and path.resolve() == path, f'Unapproved helper or shadow: {path}')
            raw = expected[path]
            require(path.read_bytes() == raw, f'Helper changed before execution: {path}')
            if path not in compiled:
                compiled[path] = compile(raw, filename, 'exec', dont_inherit=True, optimize=sys.flags.optimize)
            require(code == compiled[path], f'Executed code differs from approved source: {path}')

    # Cached imports must not silently bypass the pre-execution check.
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename and Path(filename).stem in names:
            path = Path(filename).absolute()
            require(path in expected and path.read_bytes() == expected[path],
                    f'Preloaded helper or shadow: {path}')
            # A preloaded helper has already executed outside this bootstrap.
            raise ValueError(f'Helper imported before authentication: {path}')

    def hook(event, args):
        if event == 'exec':
            check(args[0])
    sys.addaudithook(hook)


def bootstrap():
    expected = trusted_inputs()
    execution_guard(expected)
    import continuation_replay
    return continuation_replay


def strict_coordinates(labels):
    for case in labels['interactions'].values():
        for facts in case['tasks'].values():
            for fact in facts:
                for key in ('alternatives', 'byte_alternatives'):
                    require(type(fact[key]) is list and fact[key], 'Invalid alternatives type')
                    for alternative in fact[key]:
                        require(type(alternative) is list and alternative, 'Invalid alternative type')
                        for span in alternative:
                            require(type(span) is list and len(span) == 2
                                    and all(type(v) is int for v in span), 'Invalid coordinate types')


def validate_staged(trial, labels, plans):
    """Run the inherited byte convention against *each* staged arm's source.

    The validator normally expects a control/version directory layout. Map those
    virtual checkouts to the existing slots; do not copy, edit or relabel source.
    """
    strict_coordinates(labels)
    safe_path, verify_source = trial.safe_path, trial.verify_source
    virtual = ROOT / '__offline_staged_sources__'
    for arm in ('shell', 'candidate'):
        mapping = {virtual / p['interaction'] / p['variant']: Path(p['stage'])/'corpus'
                   for p in plans if p['frozen_arm'] == arm}
        require(len(mapping) == 4, 'Four staged versions required per arm')
        with patch.object(trial, 'INTERACTIONS', tuple(labels['interactions'])), \
             patch.object(trial, 'safe_path', lambda checkout, relative: safe_path(mapping[checkout], relative)), \
             patch.object(trial, 'verify_source', lambda checkout, variant, case:
                          verify_source(mapping[checkout], variant, case)):
            trial.validate_labels(labels | {'fixture_root': str(virtual)})


def cited_tool_evidence(answer, audit, facts, exact_spans, shell_lines=()):
    """Union independently supporting links; retain all-of-alternative coverage."""
    matched = []
    shell = {tuple(location) for location in shell_lines}
    for fact in facts:
        indices = audit['supporting_claim_indices'][fact['id']]
        citations = [(index, cite) for index in indices for cite in answer['claims'][index]['citations']
                     if cite['path'] == fact['path']]
        covered = {line for _, cite in citations for line in range(cite['start'], cite['end'] + 1)}
        for lines, bytes_ in zip(fact['alternatives'], fact['byte_alternatives'], strict=True):
            if any(not set(range(first, last+1)) <= covered for first, last in lines):
                continue
            for (first, last), (begin, end) in zip(lines, bytes_, strict=True):
                supporting = sorted({index for index, cite in citations
                                     if cite['start'] <= last and first <= cite['end']})
                delivered = [span for span in exact_spans if span['path'] == fact['path']
                             and span['start_byte'] <= begin < end <= span['end_byte']]
                if delivered:
                    matched.append(dict(fact=fact['id'], claims=supporting, path=fact['path'],
                        lines=[first, last], bytes=[begin, end], spans=delivered,
                        shell_overlap=all((fact['path'], line) in shell for line in range(first, last+1)),
                        unique_contribution='unknown'))
    return matched


def require_finals(report, rows):
    for plan, state, raw, _ in rows:
        if state['state'] == 'completed' and raw is None:
            report['outcome']['failures'].append(dict(slot=plan['slot'],
                requirement='authenticated final answer for completed attempt'))
    if report['outcome']['failures']:
        report['outcome']['name'] = 'stopped'


def run(correction):
    assessor = correction.assess
    original_assess = assessor.assess
    original_check = assessor.qualification.check_prepared

    def check(private, labels, binary, client):
        plans = original_check(private, labels, binary, client)
        validate_staged(assessor.trial, labels, plans)
        return plans

    def assess(private, rows, settings, labels, unpack):
        result = original_assess(private, rows, settings, labels, unpack)
        require_finals(result, rows)
        return result

    with patch.object(assessor.qualification, 'check_prepared', check), \
         patch.object(assessor, 'observe_transport', correction.corrected_transport), \
         patch.object(assessor.citations, 'cited_tool_evidence', cited_tool_evidence), \
         patch.object(assessor, 'assess', assess):
        assessor.main()


if __name__ == '__main__':
    # Authenticate before importing any inherited repository helper.
    correction = bootstrap()
    if sys.argv[1:] == ['verify']:
        print(json.dumps({'dependencies': 'verified', 'frozen_artifacts': 'verified',
                          'continuation_correction': 'verified', 'provider_dispatches': 0}))
    else:
        require(len(sys.argv) > 1 and sys.argv[1] == 'assess', 'Only offline assess or verify is supported')
        run(correction)
