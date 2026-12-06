from copy import deepcopy
from difflib import unified_diff
from hashlib import sha256
import importlib.util
import json
import pathlib
from subprocess import CompletedProcess, run
from tempfile import TemporaryDirectory
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('store_fix', ROOT / 'benchmarks/store-fix/controls.py')
controls = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controls)
replay_spec = importlib.util.spec_from_file_location('replay', ROOT / 'benchmarks/store-fix/replay.py')
replay = importlib.util.module_from_spec(replay_spec)
replay_spec.loader.exec_module(replay)


class StoreFixControls(unittest.TestCase):
    def test_independent_behavioral_controls(self):
        results = controls.run_controls()
        self.assertEqual({name: result.returncode for name, result in results.items()},
                         {'upstream': 0, 'seed': 1, 'partial': 1, 'alternate': 0})
        self.assertIn('FAIL repeated NaN', results['seed'].stderr)
        self.assertIn('FAIL +0 to -0', results['partial'].stderr)
        self.assertIn('FAIL -0 to +0', results['partial'].stderr)

    def test_loader_failure_and_missing_check_are_not_valid_grades(self):
        loader_failure = CompletedProcess([], 1, '', 'Cannot load node:module')
        missing_check = CompletedProcess([], 0, '\n'.join('PASS ' + label for label in controls.CHECKS[:-1]), '')
        for result in (loader_failure, missing_check):
            with self.assertRaisesRegex(ValueError, 'did not execute all five'):
                controls.grade_checks(result)

    def test_unrecognized_source_is_refused_before_any_grading(self):
        source = (controls.HERE / 'vanilla.ts').read_bytes() + b'\nconsole.log("loaded unrecognized source")\n'
        with TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / 'src').mkdir()
            (root / 'src/vanilla.ts').write_bytes(source)
            result = run(['node', controls.HERE / 'grade-store.mjs', root],
                         text=True, capture_output=True, timeout=30, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, '')
            self.assertEqual(result.stderr, f'REFUSED unrecognized store source (SHA-256 {sha256(source).hexdigest()})\n')
            with self.assertRaisesRegex(ValueError, 'REFUSED unrecognized'):
                controls.grade_checks(result)

    def test_original_assertions_and_driver_are_byte_identical(self):
        source = (controls.HERE / 'grade-store.mjs').read_bytes()
        assertions = source[source.index(b'const checks = ['):]
        self.assertEqual(sha256(assertions).hexdigest(),
                         '4f2cb9403e35f68f2c227a67a97c8158d35815f619f1407a60da160fc41030fe')


class StoreFixReplay(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'benchmarks/store-fix/collection.json').read_text())

    def test_collected_roster_and_adversarial_records(self):
        rows = replay.validate(self.data)
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(not row['success'] for row in rows))
        self.assertTrue(all('model_not_found' in row['events'][0]['message'] for row in rows))
        self.assertTrue(all(len(row['checks']) == 5 for row in rows))
        for mutate in (
            lambda d: d['slots'].pop(),
            lambda d: d.update(revision='wrong'),
            lambda d: d['slots'][0].update(success=True),
            lambda d: d['slots'][0].update(usage={'input_tokens': 1}),
            lambda d: d['slots'][0].update(wall_seconds=float('nan')),
            lambda d: d['slots'][0].update(setup_seconds=-1),
        ):
            bad = deepcopy(self.data)
            mutate(bad)
            with self.assertRaises(ValueError):
                replay.validate(bad)

    def test_supplemental_patch_audits_but_does_not_execute_focused_test(self):
        self.data.update(freeze=replay.SUPPLEMENTAL_FREEZE, model='gpt-6.1-sol')
        for row in self.data['slots']:
            row['path_proofs'] = {}
        source = (replay.HERE / 'vanilla.ts').read_text()
        seed = source.replace(controls.GUARD, controls.SEED)
        patch = ''.join(unified_diff(seed.splitlines(True), source.splitlines(True),
                                     'a/src/vanilla.ts', 'b/src/vanilla.ts'))
        test = 'tests/focused.test.ts'
        test_source = 'throw new Error("never execute")\n'
        test_patch = f'--- /dev/null\n+++ b/{test}\n@@ -0,0 +1 @@\n+{test_source}'
        observed = {'input_tokens': 20, 'cached_input_tokens': 5, 'cache_write_input_tokens': 0,
                    'output_tokens': 10, 'reasoning_output_tokens': 3}
        row = self.data['slots'][0]
        row.update(patch=patch + test_patch, changed=['src/vanilla.ts', test], success=True,
                   process_status=0, events=[{'type': 'turn.completed', 'usage': observed}],
                   usage_observations=[observed], usage=observed,
                   path_proofs={'src/vanilla.ts': sha256(source.encode()).hexdigest(),
                                test: sha256(test_source.encode()).hexdigest()})
        results = replay.validate(self.data, 'supplemental')
        self.assertTrue(results[0]['success'])
        self.assertEqual(results[0]['test_sha256'].keys(), {test})
        self.assertTrue(all(results[0]['checks'].values()))
        with self.assertRaisesRegex(ValueError, 'incorrect frozen identity'):
            replay.validate(self.data)
        for key, value in (
            ('patch', patch),
            ('changed', ['src/vanilla.ts', 'package.json']),
            ('path_proofs', {**row['path_proofs'], test: '0' * 64}),
            ('path_proofs', {'src/vanilla.ts': row['path_proofs']['src/vanilla.ts']}),
            ('success', False),
        ):
            bad = deepcopy(self.data)
            bad['slots'][0][key] = value
            with self.assertRaises(ValueError):
                replay.validate(bad, 'supplemental')

    def test_usage_must_be_supported_even_if_recorded_in_an_event(self):
        row = self.data['slots'][0]
        unsupported = {'input_tokens': 12, 'output_tokens': 6, 'guessed_tokens': 40}
        row.update(events=[{'type': 'turn.completed', 'usage': unsupported}],
                   usage=unsupported, usage_observations=[unsupported])
        with self.assertRaisesRegex(ValueError, 'unsupported or invalid usage'):
            replay.validate(self.data)

    def test_six_observed_agent_patches_against_the_external_grader(self):
        data = json.loads((replay.HERE / 'supplemental.json').read_text())
        results = replay.validate(data, 'supplemental')
        for result in results:
            with self.subTest(slot=result['slot']):
                self.assertTrue(result['success'])
                self.assertTrue(all(result['checks'].values()))
                self.assertEqual(len(result['checks']), 5)
