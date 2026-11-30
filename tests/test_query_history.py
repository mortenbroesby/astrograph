import importlib.util
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RUNNER = Path(__file__).resolve().parents[1] / 'benchmarks/local-index/paired_resources.py'
sys.path.insert(0, str(RUNNER.parent))
try:
    spec = importlib.util.spec_from_file_location('paired_query_history', RUNNER)
    paired = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(paired)
finally:
    sys.path.pop(0)


class QueryHistoryTests(unittest.TestCase):
    def test_same_target_keeps_edit_and_uses_matching_oracles(self):
        case = json.loads((paired.HERE / 'protocol.json').read_text())['zustand']
        oracle = json.loads((paired.HERE / 'scan-oracle.json').read_text())['zustand']['declarations']
        for target in (case['first'], case['second']):
            for repeat in (True, False):
                queries, expected = paired.query_history(case, oracle, target, repeat)
                self.assertEqual(queries['different'], target)
                self.assertEqual(queries['restart'], target)
                self.assertEqual(queries['edit'], case['replacement'])
                self.assertEqual(queries['cold'] == target, repeat)
                self.assertEqual(expected['edit'], oracle['edit'])
                self.assertEqual(expected['restart'], oracle['cold' if target == case['first'] else 'different'])
                self.assertEqual(expected['cold'], oracle['cold' if queries['cold'] == case['first'] else 'different'])

    def test_unknown_target_is_rejected(self):
        with self.assertRaises(ValueError):
            paired.query_history({'first': 'a', 'second': 'b', 'replacement': 'z'},
                                 {'cold': 'a', 'different': 'b', 'edit': 'z'}, 'unknown', True)

    def test_journeys_capture_actual_text_and_grade_changed_and_repeated_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo = root / 'repo'
            repo.mkdir()
            (repo / 'file.ts').write_text('first\nother\n')
            for args in (['init', '-q'], ['add', 'file.ts'],
                         ['-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                          '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'fixture']):
                subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True)
            revision = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
            case = dict(revision=revision, first='first', second='other', replacement='after', path='file.ts')

            def fingerprint(word, line, start):
                hit = dict(path='file.ts', start_byte=start, end_byte=start + len(word),
                           start_line=line, end_line=line, excerpt=word)
                return hashlib.sha256(json.dumps(dict(hits=[hit], coverage={}), sort_keys=True).encode()).hexdigest()

            oracle = dict(cold=fingerprint('first', 1, 0), different=fingerprint('other', 2, 6),
                          restart=fingerprint('first', 1, 0), edit=fingerprint('after', 1, 0))
            server = root / 'server'
            server.write_text('#!' + sys.executable + '''
import json,sys
init = json.loads(sys.stdin.readline())
assert init['method'] == 'initialize'
print(json.dumps(dict(id=init['id'], result=dict(protocolVersion=init['params']['protocolVersion']))), flush=True)
assert json.loads(sys.stdin.readline())['method'] == 'notifications/initialized'
for raw in sys.stdin:
    word = json.loads(raw)['params']['arguments']['query']
    line, start = (2, 6) if word == 'other' else (1, 0)
    hit = dict(path='file.ts', start_byte=start, end_byte=start+len(word), start_line=line, end_line=line, excerpt=word)
    print(json.dumps(dict(result=dict(content=[dict(text=json.dumps([hit])), dict(text='Results truncated to fit the byte budget.')], structuredContent=dict(source_coverage={})))), flush=True)
''')
            server.chmod(0o700)
            for target in ('first', 'other'):
                for repeat in (False, True):
                    row = paired.trial(server, repo, case, 'lexical', oracle, 30, True,
                                       target=target, repeat=repeat)
                    self.assertEqual(row['status'], 'passed', row)
                    self.assertEqual(row['queries']['different'], target)
                    for content in row['response_text'].values():
                        self.assertEqual(content['additional_text'], ['Results truncated to fit the byte budget.'])
                        self.assertEqual(content['sha256'], hashlib.sha256(content['text'].encode()).hexdigest())


class QueryHistoryRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = paired.HERE / 'resource-trials/query-history/study.py'
        spec = importlib.util.spec_from_file_location('query_history_study', path)
        cls.study = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.study)

    def test_missing_pair_and_reversed_execution_reject_even_if_both_arms_failed(self):
        record = json.loads((self.study.HERE / 'initial-multipart-failure.json').read_bytes())
        self.assertEqual(len(self.study.replay(record)['primary_outcomes']), 16)
        record['pairs'][0]['observations'].reverse()
        with self.assertRaisesRegex(ValueError, 'reversed slots'):
            self.study.replay(record)
        record['pairs'].pop()
        with self.assertRaisesRegex(ValueError, 'missing or reordered pairs'):
            self.study.replay(record)

    def test_faster_stale_post_edit_response_rejects(self):
        record = json.loads((self.study.HERE / 'observations.json').read_bytes())
        row = record['pairs'][0]['observations'][0]['row']
        row['fingerprints']['edit'] = row['fingerprints']['restart']
        for times in ('seconds','graded_seconds','request_seconds'):
            row[times]['edit'] = 0
        with self.assertRaisesRegex(ValueError, 'oracle'):
            self.study.replay(record)

    def test_hidden_notice_and_changed_foreground_count_reject(self):
        record = json.loads((self.study.HERE / 'observations.json').read_bytes())
        report = self.study.replay(record)
        self.assertEqual(len(report['changed_minus_repeat_seconds']), 8)
        item = next(part for pair in record['pairs'] for obs in pair['observations']
                    for part in obs['row']['response_text'].values() if part.get('additional_refs'))
        notice = item['additional_refs'].pop()
        with self.assertRaisesRegex(ValueError, 'ordered response'):
            self.study.replay(record)
        item['additional_refs'].append(notice)
        event = next(e for p in record['pairs'] for obs in p['observations']
                     for e in obs['row'].get('declaration_diagnostics', {}).values() if e['counts'] is not None)
        event['counts']['parsed'] += 1
        with self.assertRaisesRegex(ValueError,'foreground counts'):
            self.study.replay(record)
