import copy
import importlib.util
import json
import shutil
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, '-B', str(ROOT / 'benchmarks/study_reports/report.py')]


class StudyReportTest(unittest.TestCase):
    def test_shallow_checkout_determinism(self):
        git = subprocess.run(['git', 'rev-parse', '--is-inside-work-tree'], cwd=ROOT,
                             capture_output=True, text=True)
        if git.returncode != 0 or git.stdout.strip() != 'true':
            self.skipTest('outside a git worktree')
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / 'shallow'
            subprocess.run(['git', 'clone', '--quiet', '--depth', '1', ROOT.as_uri(),
                            str(checkout)], check=True, capture_output=True)
            shallow = subprocess.check_output(
                ['git', 'rev-parse', '--is-shallow-repository'], cwd=checkout, text=True)
            self.assertEqual(shallow.strip(), 'true')
            command = [sys.executable, '-B', 'benchmarks/study_reports/report.py']
            for arguments in ([], ['--format', 'markdown']):
                with self.subTest(arguments=arguments):
                    first = subprocess.check_output(command + arguments, cwd=checkout)
                    self.assertEqual(first, subprocess.check_output(command + arguments, cwd=checkout))
                    self.assertTrue(first)

    def test_offline_joint_report(self):
        result = subprocess.run(COMMAND, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['version'], 1)
        self.assertEqual(len(report['studies']), 2)
        self.assertEqual([s['status'] for s in report['studies']], ['available', 'available'])

    def test_determinism_and_real_rates(self):
        first = subprocess.check_output(COMMAND, cwd=ROOT)
        self.assertEqual(first, subprocess.check_output(COMMAND, cwd=ROOT))
        report = json.loads(first)
        expected = [(165490, 72.72741873469204), (174240, 94.26416889671236),
                    (227267, 71.34721029084176), (186243, 61.25138457491994)]
        arms = [a for study in report['studies'] for a in study['result']['arms'].values()]
        for arm, (tokens, seconds) in zip(arms, expected):
            self.assertEqual((arm['scheduled'], arm['launched'], arm['grounded'], arm['failed'], arm['unobserved']), (4, 4, 4, 0, 0))
            self.assertEqual(arm['tokens']['per_grounded'], tokens / 4)
            self.assertAlmostEqual(arm['seconds']['per_grounded'], seconds / 4)
        self.assertIn(b'Grounded study report', subprocess.check_output(COMMAND + ['--format', 'markdown'], cwd=ROOT))
        for study, directory in zip(report['studies'], ('matched', 'limit-description')):
            rows = json.loads((ROOT / 'benchmarks/zustand-heldout' / directory / 'observations.json').read_text())
            for name, arm in study['result']['arms'].items():
                observed = [row for row in rows if row['arm'] == name]
                self.assertEqual(sum(row['normalized_tokens']['total'] for row in observed) / 4, arm['tokens']['per_grounded'])
                self.assertAlmostEqual(sum(row['seconds'] for row in observed) / 4, arm['seconds']['per_grounded'])

    def test_missing_and_changed_study_preserves_other(self):
        spec = importlib.util.spec_from_file_location('study_report', COMMAND[-1])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        # A full copied benchmarks tree retains the replay's own relative imports.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'benchmarks', root / 'benchmarks')
            evidence = root / 'benchmarks/zustand-heldout/limit-description/observations.json'
            original = evidence.read_bytes()
            evidence.unlink()
            report = module.build(root)
            self.assertEqual([s['status'] for s in report['studies']], ['available', 'unavailable'])
            cli = subprocess.run([sys.executable, '-B', str(root / 'benchmarks/study_reports/report.py')], capture_output=True, text=True)
            self.assertEqual(cli.returncode, 1)
            self.assertIsNone(json.loads(cli.stdout)['studies'][1]['decision'])
            self.assertNotIn('Accept for independent replication', module.markdown(report))
            self.assertEqual([s['status'] for s in json.loads(cli.stdout)['studies']], ['available', 'unavailable'])
            evidence.write_bytes(original + b' ')
            report = module.build(root)
            self.assertEqual([s['status'] for s in report['studies']], ['available', 'unavailable'])
            self.assertIn('changed pinned evidence', report['studies'][1]['reason'])

    def test_rejects_bad_control_and_schema(self):
        spec = importlib.util.spec_from_file_location('study_report', COMMAND[-1])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        study = json.loads(subprocess.check_output(COMMAND, cwd=ROOT))['studies'][1]
        result = copy.deepcopy(study['result'])
        result['negative_controls']['wrong_source']['grounded'] = True
        with self.assertRaisesRegex(ValueError, 'negative control'):
            module.validate_result(study, result)
        result = copy.deepcopy(study['result'])
        del result['arms']['control']
        with self.assertRaisesRegex(ValueError, 'schema'):
            module.validate_result(study, result)
        result = copy.deepcopy(study['result'])
        result['attempts'][0]['quality']['grounded'] = False
        with self.assertRaisesRegex(ValueError, 'quality'):
            module.validate_result(study, result)

    def test_rejects_stale_improvement_and_wrong_missing_reason(self):
        spec = importlib.util.spec_from_file_location('study_report', COMMAND[-1])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        study = json.loads(subprocess.check_output(COMMAND, cwd=ROOT))['studies'][1]
        result = copy.deepcopy(study['result'])
        rows = [r for r in result['attempts'] if r['arm'] == 'candidate']
        metric = result['arms']['candidate']['seconds']
        rows[0]['seconds'] += 100
        metric['components'] = [r['seconds'] for r in rows]
        metric['total'] = sum(metric['components'])
        metric['per_grounded'] = metric['total'] / len(rows)
        with self.assertRaisesRegex(ValueError, 'inconsistent primary delta'):
            module.validate_result(study, result)
        rows[0]['seconds'] = metric['components'][0] = None
        metric.update(total=None, per_grounded=None, reason='zero grounded successes')
        with self.assertRaisesRegex(ValueError, 'rate semantics'):
            module.validate_result(study, result)

    def test_changed_numerator_and_lost_quality_are_rejected(self):
        spec = importlib.util.spec_from_file_location('study_report', COMMAND[-1])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        study = json.loads(subprocess.check_output(COMMAND, cwd=ROOT))['studies'][0]
        for field in ('total', 'per_grounded'):
            with self.subTest(field=field):
                result = copy.deepcopy(study['result'])
                result['arms']['native']['tokens'][field] = 0
                with self.assertRaisesRegex(ValueError, 'numerator'):
                    module.validate_result(study, result)
        result = copy.deepcopy(study['result'])
        result['attempts'][0]['quality']['facts']['cache']['source_complete'] = False
        with self.assertRaisesRegex(ValueError, 'quality'):
            module.validate_result(study, result)

    def test_zero_and_unknown_rates(self):
        sys.path.insert(0, str(ROOT / 'benchmarks/zustand-heldout/matched'))
        import matched_replay
        rows = [dict(quality={'grounded': False}, launched=True, tokens=0, seconds=None, usage=None)]
        arm = matched_replay.arm_report(rows)
        self.assertEqual(arm['tokens']['total'], 0)
        self.assertIsNone(arm['tokens']['per_grounded'])
        self.assertEqual(arm['tokens']['reason'], 'zero grounded successes')
        self.assertIsNone(arm['seconds']['total'])
        self.assertEqual(arm['seconds']['reason'], 'incomplete numerator')
        self.assertEqual(arm['failed'], 1)


if __name__ == '__main__':
    unittest.main()

class PublicationReceiptTest(unittest.TestCase):
    @unittest.skipUnless(__import__('os').environ.get('GITHUB_ACTIONS') == 'true', 'one-time hosted attestation')
    def test_published_report_on_issue_239(self):
        import hashlib
        import urllib.request
        endpoint = 'https://api.github.com/repos/mortenbroesby/astrograph/issues'
        address = endpoint + '/comments/7257097833'
        request = urllib.request.Request(address, headers={'User-Agent': 'Astrograph publication verification'})
        with urllib.request.urlopen(request, timeout=15) as response:
            self.assertEqual((response.status, response.url), (200, address))
            comment = json.loads(response.read(65537))
        self.assertEqual(comment['issue_url'], endpoint + '/239')
        fields = {k: comment[k] for k in ('id','html_url','issue_url','body','updated_at')}
        raw = json.dumps(fields, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
        digest = hashlib.sha256(raw).hexdigest()
        self.assertEqual(digest, 'bba8943ad4ae67c85cfe005287ff38552319f43981be0db94b1bd1441c802ed2')
        print(f"Verified published results {comment['html_url']} SHA256 {digest}", flush=True)
