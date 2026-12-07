"""Frozen source labels; upstream source stays in separately pinned checkouts.

LEXICAL_PINNED_ROOT contains the FastAPI and Zustand checkouts described by
cases.json. LEXICAL_ASTROGRAPH_ROOT is the pinned Astrograph source fixture.
Run with LEXICAL_BINARY pointing at the built candidate; no build or fetch occurs.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmarks'))
from selected_stdio import Stdio

MANIFEST = ROOT / 'openspec/changes/archive/2026-12-06-select-complete-search-evidence/cases.json'


def exact_hit(raw, hit):
    start, end = hit['start_byte'], hit['end_byte']
    assert 0 <= start < end <= len(raw)
    assert raw[start:end] == hit['excerpt'].encode()
    assert hit['start_line'] == 1 + raw[:start].count(b'\n')
    assert hit['end_line'] == 1 + raw[:end - 1].count(b'\n')


def covered(raw, hit, case):
    exact_hit(raw, hit)
    return (hit['path'] == case['path'] and
            hit['start_byte'] <= case['first_byte'] < case['last_byte_exclusive'] <= hit['end_byte'] and
            hit['start_line'] <= case['first'] <= case['last'] <= hit['end_line'])



class RegisteredLexicalCases(unittest.TestCase):
    def test_exact_excerpts_and_syntax_fallback(self):
        manifest_path = ROOT / 'openspec/changes/remove-oxc/lexical-cases.json'
        if not manifest_path.is_file():
            manifest_path, = manifest_path.parents[1].joinpath('archive').glob('*-remove-oxc/lexical-cases.json')
        manifest = json.loads(manifest_path.read_bytes())
        binary = Path(os.environ.get('LEXICAL_BINARY', ROOT / 'target/debug/astrograph')).resolve()
        if not binary.is_file():
            subprocess.run(['cargo', 'build', '--locked'], cwd=ROOT, check=True)
        args = {key: manifest[key] for key in ('query', 'limit', 'max_result_bytes')}
        env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
        with tempfile.TemporaryDirectory() as temporary, Stdio(binary, temporary, env) as server:
            root = Path(temporary)
            (root / '.git').mkdir()
            for case in manifest['cases']:
                with self.subTest(case=case['name']):
                    extension = case['extension']
                    path = f'notify.{extension}'
                    source = (manifest['sources'][extension] + manifest['suffix_prefix']
                              + case['suffix'] + manifest['suffix_end']).encode()
                    fixture = root / path
                    fixture.write_bytes(source)
                    try:
                        output = subprocess.check_output(
                            [binary, 'search', args['query'], '--root', root,
                             '--limit', str(args['limit']), '--max-result-bytes',
                             str(args['max_result_bytes'])], env=env, timeout=15)
                        wire = server.result('search_code', args)
                        self.assertLessEqual(len(output.rstrip(b'\n')), args['max_result_bytes'])
                        self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                                           separators=(',', ':')).encode()),
                                             args['max_result_bytes'])
                        for result in (json.loads(output), wire['structuredContent']):
                            self.assertEqual(result['source_coverage'], 'complete')
                            hit, = result['hits']
                            self.assertEqual(hit['path'], path)
                            self.assertEqual([hit['start_byte'], hit['end_byte']], case['bytes'])
                            self.assertEqual([hit['start_line'], hit['end_line']], case['lines'])
                            exact_hit(source, hit)
                    finally:
                        fixture.unlink()


def replay_frozen_labels():
    # The standard suite uses the hermetic linked-worktree regression. This
    # reproduction requires separately pinned source checkouts.
    if not os.environ.get("LEXICAL_PINNED_ROOT") or not os.environ.get("LEXICAL_ASTROGRAPH_ROOT"):
        raise SystemExit("Set LEXICAL_PINNED_ROOT and LEXICAL_ASTROGRAPH_ROOT to run the pinned replay")

    class FrozenExcerptSelection(unittest.TestCase):
        def test_frozen_labels_and_incorrect_source_control(self):
            manifest = json.loads(MANIFEST.read_bytes())
            pinned = Path(os.environ['LEXICAL_PINNED_ROOT'])
            roots = {name: pinned / name for name in ('fastapi', 'zustand')}
            roots['astrograph'] = Path(os.environ['LEXICAL_ASTROGRAPH_ROOT'])
            binary = Path(os.environ.get('LEXICAL_BINARY', ROOT / 'target/debug/astrograph')).resolve()
            for name, root in roots.items():
                revision = subprocess.check_output(['git', '-C', root, 'rev-parse', 'HEAD'], text=True).strip()
                self.assertEqual(revision, manifest['source_revisions'][name])
            outcomes = {}
            env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
            for case in manifest['cases']:
                root = roots[case['repo']]
                raw = (root / case['path']).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), case['source_sha256'])
                label = raw[case['first_byte']:case['last_byte_exclusive']]
                self.assertEqual(hashlib.sha256(label).hexdigest(), case['excerpt_sha256'])
                arguments = dict(query=case['query'], limit=manifest['result_limit'],
                                 max_result_bytes=manifest['response_bytes'])
                with Stdio(binary, root, env) as server:
                    wire = server.result('search_code', arguments)
                wire_bytes = len(json.dumps(wire, ensure_ascii=False, separators=(',', ':')).encode())
                self.assertLessEqual(wire_bytes, manifest['response_bytes'])
                hits = json.loads(wire['content'][0]['text'])
                output = subprocess.check_output(
                    [binary, 'search', case['query'], '--root', root, '--limit',
                     str(manifest['result_limit']), '--max-result-bytes',
                     str(manifest['response_bytes'])], env=env, timeout=15)
                self.assertLessEqual(len(output.rstrip(b'\n')), manifest['response_bytes'])
                cli = json.loads(output)
                self.assertEqual(cli['source_coverage'], 'complete')
                # CLI has a smaller envelope: its unchanged third control file fits.
                cli_paths = case['baseline']['paths'] + (
                    ['rust/tests/worktrees.py'] if case['id'] == 'range-tests-intent' else [])
                self.assertEqual([h['path'] for h in cli['hits']], cli_paths)
                for cli_hit in cli['hits']:
                    exact_hit((root / cli_hit['path']).read_bytes(), cli_hit)
                for field in ('path', 'start_byte', 'end_byte', 'start_line', 'end_line', 'excerpt'):
                    self.assertEqual([h[field] for h in hits], [h[field] for h in cli['hits'][:len(hits)]])
                self.assertEqual([h['path'] for h in hits], case['baseline']['paths'])
                for hit in hits:
                    exact_hit((root / hit['path']).read_bytes(), hit)
                    self.assertLessEqual(len(hit['excerpt'].encode()), 4096)
                hit = next(h for h in hits if h['path'] == case['path'])
                if case['id'] == 'migration-test-intent':
                    self.assertEqual((hit['start_byte'], hit['end_byte'],
                                      hit['start_line'], hit['end_line']),
                                     (case['first_byte'], case['last_byte_exclusive'],
                                      case['first'], case['last']))
                outcomes[case['id']] = covered(raw, hit, case)
                print(json.dumps(dict(id=case['id'], covered=outcomes[case['id']],
                                      lines=[hit['start_line'], hit['end_line']], response_bytes=wire_bytes)))
                wrong = copy.deepcopy(hit)
                wrong['excerpt'] = 'incorrect source'
                with self.assertRaises(AssertionError):
                    covered(raw, wrong, case)
                if case['id'] == 'dictionary-filter-behavior':
                    # The original wrong excerpt has valid coordinates but earns zero.
                    first, last = case['baseline']['returned_spans'][0]
                    lines = raw.splitlines(keepends=True)
                    start, end = sum(map(len, lines[:first - 1])), sum(map(len, lines[:last]))
                    original = dict(path=case['path'], start_byte=start, end_byte=end,
                                    start_line=first, end_line=last, excerpt=raw[start:end].decode())
                    self.assertFalse(covered(raw, original, case))
                    shifted = copy.deepcopy(hit)
                    shifted['start_byte'] += 1
                    with self.assertRaises(AssertionError):
                        covered(raw, shifted, case)
            self.assertTrue(all(outcomes.values()), outcomes)

    tests = unittest.defaultTestLoader.loadTestsFromTestCase(FrozenExcerptSelection)
    return unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful()


if __name__ == '__main__':
    raise SystemExit(0 if replay_frozen_labels() else 1)
