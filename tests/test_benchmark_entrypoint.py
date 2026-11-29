import json
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from contextlib import redirect_stdout
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / 'benchmarks/harness.py'


def call(*args, cwd=None, env=None):
    return subprocess.run([sys.executable, '-B', str(HARNESS), *map(str, args)], cwd=cwd,
                          env=env, text=True, capture_output=True)


class EntrypointTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('GITHUB_ACTIONS') == 'true', 'requires GitHub Actions')
    def test_hosted_inventory_provenance(self):
        url = 'https://api.github.com/repos/mortenbroesby/astrograph/issues/comments/7256466776'
        request = urllib.request.Request(url, headers={'User-Agent': 'astrograph-benchmark-test'})
        with urllib.request.urlopen(request, timeout=10) as response:
            receipt = json.load(response)
        digest = hashlib.sha256(receipt['body'].encode('utf-8')).hexdigest()
        self.assertEqual(receipt['id'], 7256466776)
        self.assertEqual(receipt['issue_url'], 'https://api.github.com/repos/mortenbroesby/astrograph/issues/237')
        self.assertEqual(digest, '331414993f8893bdc855446c25c2ff4d8c45f29862fe8f2c706066ba1dd57c38')
        print(f'Verified inventory comment {receipt["id"]} sha256 {digest}', flush=True)

    def test_extension_example(self):
        spec = importlib.util.spec_from_file_location('benchmark_harness', HARNESS)
        harness = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(harness)
        harness.SUITES['example'] = {
            'replay': ('example_replay.py', (), 'example record', 'example report', 'Python', False),
        }
        output = io.StringIO()
        with patch.object(sys, 'argv', ['harness.py', 'list']), redirect_stdout(output):
            self.assertEqual(harness.main(), 0)
        self.assertIn('example replay: inputs=example record; output=example report; '
                      'environment=Python; live-client/process=no', output.getvalue())
        with patch.object(sys, 'argv', ['harness.py', 'example', 'replay', 'record with spaces']), \
                patch.object(harness.os, 'execv') as execute:
            harness.main()
        execute.assert_called_once_with(sys.executable, [sys.executable, '-B',
                                       str(harness.HERE / 'example_replay.py'), 'record with spaces'])

    def test_catalogue_and_rejection(self):
        result = call('list')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('historical', result.stdout)
        self.assertIn('live', result.stdout)
        self.assertNotEqual(call('historical', 'run').returncode, 0)
        self.assertNotEqual(call('historical', 'replay', 'extra').returncode, 0)

    def test_every_operation_has_offline_help(self):
        for suite, operation in [
            ('historical', 'replay'), ('historical', 'compare'),
            ('native', 'run'), ('native', 'replay'),
            ('resources', 'run'), ('resources', 'replay'),
        ]:
            with self.subTest(suite=suite, operation=operation):
                result = call(suite, operation, '--help')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.strip())

    def test_historical_matches_direct_and_repeats(self):
        direct = subprocess.run([sys.executable, '-B', str(ROOT / 'benchmarks/measurement_replay.py')],
                                capture_output=True, text=True)
        first, second = call('historical', 'replay'), call('historical', 'replay')
        self.assertEqual((first.returncode, first.stdout, first.stderr),
                         (direct.returncode, direct.stdout, direct.stderr))
        self.assertEqual(first.stdout, second.stdout)

    def test_comparison_controls(self):
        for control, code in [('cheaper-wrong-path', 1), ('omit-failure', 2)]:
            direct = subprocess.run([sys.executable, '-B', str(ROOT / 'benchmarks/compare_journeys.py'),
                                     '--control', control], capture_output=True, text=True)
            result = call('historical', 'compare', '--control', control)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (code, direct.stdout, direct.stderr))

    def test_offline_replays_with_spaces_and_external_cwd(self):
        with tempfile.TemporaryDirectory(prefix='benchmark space ') as directory:
            record = Path(directory) / 'native record.json'
            record.write_bytes((ROOT / 'benchmarks/runs/fresh-native-capture/final.json').read_bytes())
            result = call('native', 'replay', record.name, cwd=directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)['attempts'])
            result = call('resources', 'replay', ROOT / 'benchmarks/local-index/resource-trials/comparison.json', cwd=directory)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_live_route_uses_controlled_client(self):
        with tempfile.TemporaryDirectory(prefix='fake client ') as directory:
            executable = Path(directory) / 'codex'
            answer = json.loads((ROOT / 'benchmarks/runs/targeted-read.json').read_text())[0]
            executable.write_text('#!' + sys.executable + '\nimport json, os, pathlib, sys\n'
                                  'if sys.argv[1:] == ["--version"]:\n print("codex-cli 0.162.1"); sys.exit()\n'
                                  'pathlib.Path(sys.argv[sys.argv.index("-o")+1]).write_text(os.environ["ANSWER"])\n'
                                  'print(json.dumps({"type":"turn.completed","usage":{"input_tokens":20,"output_tokens":4}}))\n')
            executable.chmod(0o700)
            env = dict(os.environ, PATH=directory + os.pathsep + os.environ.get('PATH', ''), ANSWER=json.dumps(answer))
            result = call('native', 'run', 'codex', 'tiny-unit-price', '1', env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'passed')
