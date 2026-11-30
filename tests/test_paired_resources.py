import importlib.util
from pathlib import Path
import subprocess
import tempfile
import json
import sys
import unittest

SPEC = importlib.util.spec_from_file_location('paired_resources', Path(__file__).resolve().parents[1] / 'benchmarks/local-index/paired_resources.py')
paired = importlib.util.module_from_spec(SPEC)
sys.path.insert(0, str(Path(SPEC.origin).parent))
try:
    SPEC.loader.exec_module(paired)
finally:
    sys.path.pop(0)

class PairedResourceTests(unittest.TestCase):
    def test_balanced_order(self):
        self.assertEqual([paired.order(i) for i in range(4)], [('baseline', 'candidate'), ('candidate', 'baseline')] * 2)

    def test_hung_response_is_bounded(self):
        p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], stdout=subprocess.PIPE, start_new_session=True)
        try:
            with self.assertRaises(TimeoutError):
                paired.read_line(p, 0.1)
        finally:
            paired.stop(p, 0.1)
            p.stdout.close()
        self.assertIsNotNone(p.poll())

    def test_oracle_rejects_stale_faster_result(self):
        expected = {'cold': 'a', 'different': 'b', 'restart': 'a', 'edit': 'c'}
        with self.assertRaisesRegex(ValueError, 'oracle'):
            paired.grade_fingerprints(dict(expected, edit='a'), expected)


    def test_wrong_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'file.ts').write_text('actual source\n')
            hit = dict(path='file.ts', start_byte=0, end_byte=5, start_line=1, end_line=1, excerpt='wrong')
            reply = {'result': {'content': [{'text': json.dumps([hit])}], 'structuredContent': {'source_coverage': {}}}}
            code = 'import sys; sys.stdin.readline(); print(' + repr(json.dumps(reply)) + ', flush=True)'
            p = subprocess.Popen([sys.executable, '-c', code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
            try:
                with self.assertRaisesRegex(ValueError, 'wrong citation'):
                    paired.response(p, root, 'query', 'lexical', 2)
            finally:
                paired.stop(p, 1)
                p.stdin.close()
                p.stdout.close()

    def test_unsupported_counter_is_explicit(self):
        row = paired.missing_resources('disabled')
        self.assertIsNone(row['peak_rss_bytes'])
        self.assertEqual(row['reason'], 'disabled')

    @unittest.skipUnless(hasattr(paired.os, "wait4") and paired.platform.system() in ("Linux", "Darwin"), "requires wait4")
    def test_wait4_retains_process_counters(self):
        p = subprocess.Popen([sys.executable, '-c', 'pass'])
        resources = paired.reap(p, 5, True)
        for name in ('voluntary_switches', 'involuntary_switches', 'minor_faults', 'major_faults'):
            self.assertIsInstance(resources[name], int)
            self.assertGreaterEqual(resources[name], 0)

    def test_version_two_counter_validation_and_unknowns(self):
        import copy
        report = json.loads((paired.HERE / 'resource-trials/comparison.json').read_text())
        report['schema_version'] = 2
        for pair in report['pairs']:
            for row in pair['observations'].values():
                for proc in row['processes']:
                    proc.update(dict.fromkeys(paired.COUNTERS, 0))
        result = paired.summaries(report)
        self.assertEqual(result['paired_counter_deltas']['cold']['major_faults']['samples'], [0] * 4)
        proc = report['pairs'][0]['observations']['candidate']['processes'][0]
        proc['major_faults'] = None
        self.assertEqual(paired.summaries(report)['paired_counter_deltas']['cold']['major_faults']['excluded_pair_ids'], [1])
        for bad in (-1, 1.5, True, '1'):
            changed = copy.deepcopy(report)
            changed['pairs'][0]['observations']['candidate']['processes'][0]['major_faults'] = bad
            with self.assertRaises(ValueError):
                paired.summaries(changed)
        disabled = copy.deepcopy(report)
        proc = disabled['pairs'][0]['observations']['candidate']['processes'][0]
        proc.update(paired.missing_resources('collector disabled'))
        proc['major_faults'] = 0
        with self.assertRaises(ValueError):
            paired.summaries(disabled)

    def test_frozen_scheduler_comparison(self):
        scheduler = paired.HERE / "resource-trials/scheduler"
        spec = importlib.util.spec_from_file_location("scheduler_compare", scheduler / "compare.py")
        compare = importlib.util.module_from_spec(spec)
        before = sys.path[:]
        try:
            spec.loader.exec_module(compare)
        finally:
            sys.path[:] = before
        report = json.loads((scheduler / "study.json").read_bytes())
        result = compare.compare(report)
        self.assertEqual((result["cold"]["eligible"], result["cold"]["conclusion"]), (5, "mixed_or_absent"))
        self.assertEqual((result["restart"]["eligible"], result["restart"]["conclusion"]), (2, "consistent_positive"))
        pair = report["pairs"][0]
        rows = pair["observations"]
        rows["candidate"]["graded_seconds"]["cold"] = rows["baseline"]["graded_seconds"]["cold"]
        self.assertEqual(compare.classify(pair, "cold", 0)["outcome"], "time_tie")
        rows["candidate"]["processes"][0]["involuntary_switches"] = None
        self.assertEqual(compare.classify(pair, "cold", 0)["outcome"], "missing")
        rows["candidate"]["status"] = "failed"
        self.assertEqual(compare.classify(pair, "cold", 0)["outcome"], "failed")
        report = json.loads((scheduler / "study.json").read_bytes())
        report["executable_sha256"]["baseline"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "identity"):
            compare.compare(report)
        for version in (True, 1):
            report["schema_version"] = version
            with self.assertRaises(ValueError):
                paired.validate_report(report)

    def test_scheduler_rejects_disabled_collection_but_keeps_unknown_counter(self):
        scheduler = paired.HERE / 'resource-trials/scheduler'
        report = json.loads((scheduler / 'study.json').read_bytes())
        proc = report['pairs'][0]['observations']['candidate']['processes'][0]
        proc.update(paired.missing_resources('collector disabled'))
        report.update(paired.summaries(report))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'study.json'
            path.write_text(json.dumps(report))
            result = subprocess.run([sys.executable, '-B', str(scheduler / 'compare.py'), str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn('disabled', result.stderr)

            report = json.loads((scheduler / 'study.json').read_bytes())
            report['pairs'][0]['observations']['candidate']['processes'][0]['involuntary_switches'] = None
            report.update(paired.summaries(report))
            path.write_text(json.dumps(report))
            result = subprocess.run([sys.executable, '-B', str(scheduler / 'compare.py'), str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['cold']['pairs'][0]['outcome'], 'missing')

    def test_cleanup_when_exited_leader_leaves_pipe_open(self):
        import os
        import time
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / 'child-survived'
            child = "import pathlib,time;time.sleep(.8);pathlib.Path(" + repr(str(marker)) + ").touch()"
            parent = "import subprocess,sys;subprocess.Popen([sys.executable,'-c'," + repr(child) + "])"
            process = subprocess.Popen([sys.executable, '-c', parent], stdout=subprocess.PIPE,
                                       start_new_session=True)
            try:
                process.wait(timeout=5)
                with self.assertRaises(TimeoutError):
                    paired.read_line(process, .05)
                paired.stop(process, .1)
                # EOF proves every writer has closed the inherited descriptor.
                os.set_blocking(process.stdout.fileno(), False)
                for _ in range(100):
                    if process.stdout.read() == b'':
                        break
                    time.sleep(.01)
                else:
                    self.fail('descendant retained stdout after group cleanup')
                self.assertFalse(marker.exists())
            finally:
                paired.stop(process, .1)
                process.stdout.close()

    def test_fresh_warm_restart_and_stale_edit_are_graded_through_public_stdio(self):
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            repo = tmp / 'repo'
            repo.mkdir()
            (repo / 'file.ts').write_text('first\nother\n')
            for cmd in (['init', '-q'], ['add', 'file.ts'], ['-c', 'user.name=Fixture', '-c',
                     'user.email=fixture@example.invalid', '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'fixture']):
                subprocess.run(['git', '-C', str(repo), *cmd], check=True, capture_output=True)
            revision = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
            case = dict(revision=revision, first='first', second='other', replacement='after', path='file.ts')

            def fingerprint(word, line, start):
                hit = dict(path='file.ts', start_byte=start, end_byte=start + len(word),
                           start_line=line, end_line=line, excerpt=word)
                data = json.dumps(dict(hits=[hit], coverage={}), sort_keys=True).encode()
                return hashlib.sha256(data).hexdigest()

            oracle = dict(cold=fingerprint('first', 1, 0), different=fingerprint('other', 2, 6),
                          restart=fingerprint('first', 1, 0), edit=fingerprint('after', 1, 0))
            server = tmp / 'server'
            script = '''
import json,sys
init = json.loads(sys.stdin.readline())
assert init['method'] == 'initialize'
print(json.dumps(dict(id=init['id'], result=dict(protocolVersion=init['params']['protocolVersion']))), flush=True)
assert json.loads(sys.stdin.readline())['method'] == 'notifications/initialized'
for raw in sys.stdin:
    query = json.loads(raw)['params']['arguments']['query']
    word = query
    line, start = (2, 6) if query == 'other' else (1, 0)
    hit = dict(path='file.ts', start_byte=start, end_byte=start+len(word),
               start_line=line, end_line=line, excerpt=word)
    reply = dict(result=dict(content=[dict(text=json.dumps([hit]))], structuredContent=dict(source_coverage={})))
    print(json.dumps(reply), flush=True)
'''
            server.write_text('#!' + sys.executable + '\n' + script)
            server.chmod(0o700)
            good = paired.trial(server, repo, case, 'lexical', oracle, 30, True)
            self.assertEqual(good['status'], 'passed', good)
            self.assertEqual(good['fingerprints'], oracle)
            self.assertGreaterEqual(good['graded_seconds']['cold'], good['seconds']['cold'])
            if sys.platform in ('darwin', 'linux'):
                for proc in good['processes']:
                    self.assertEqual(proc['collector'], 'wait4')
                    self.assertGreater(proc['peak_rss_bytes'], 0)
                    self.assertEqual(proc['rss_byte_multiplier'], 1 if sys.platform == 'darwin' else 1024)
            server.write_text('#!' + sys.executable + '\n' + script.replace('word = query', "word = 'first' if query == 'after' else query"))
            stale = paired.trial(server, repo, case, 'lexical', oracle, 30, False)
            self.assertEqual(stale['status'], 'failed')
            self.assertEqual(stale['failure']['stage'], 'edit')
            self.assertEqual(stale['error'], 'wrong citation')
            self.assertGreaterEqual(stale['failure']['seconds_through_cleanup'], stale['failure']['receipt_seconds'])
            self.assertGreater(stale['failure']['receipt_seconds'], 0)
            self.assertNotIn('edit', stale['graded_seconds'])
            self.assertEqual(set(stale['fingerprints']), {'cold', 'different', 'restart'})
            self.assertEqual((repo / 'file.ts').read_text(), 'first\nother\n')

            server.write_text('#!' + sys.executable + '\n' + script.replace('json.dumps(reply)', '"[]"'))
            malformed = paired.trial(server, repo, case, 'lexical', oracle, 30, False)
            self.assertEqual(malformed['failure']['stage'], 'cold')
            self.assertIn('malformed response', malformed['error'])
            self.assertGreater(malformed['failure']['seconds_through_cleanup'], 0)

    def test_summary_keeps_pair_ids_and_excludes_missing_values_and_failed_trials(self):
        rows = []
        for i, values in enumerate(((4, 6), (5, None), (4, 5), (1, 1))):
            rows.append(dict(number=i+1, observations={k: dict(status='failed' if i == 3 else 'passed', x=v)
                                                       for k, v in zip(('baseline', 'candidate'), values)}))
        self.assertEqual(paired.paired_metric(rows, lambda row: row['x']),
                         dict(pair_ids=[1, 3], excluded_pair_ids=[2, 4], samples=[2, 1], median=1.5, range=[1, 2]))

    def test_replay_checks_locked_oracle_roster_resource_units_and_derived_deltas(self):
        import copy
        case = json.loads((paired.HERE / 'protocol.json').read_bytes())['zustand']
        oracle = json.loads((paired.HERE / 'scan-oracle.json').read_bytes())['zustand']['lexical']
        row = dict(status='passed', error=None, failure=None, seconds=dict.fromkeys(paired.WALL, 2.0),
                   graded_seconds=dict.fromkeys(paired.SEARCH, 3.0), fingerprints=oracle,
                   processes=[dict(invocation=p, reason=None, collector='wait4', raw_peak_rss=123,
                                   peak_rss_bytes=123, rss_byte_multiplier=1, user_seconds=.01, system_seconds=.03,
                                   original_units=dict(cpu='seconds', maximum_resident_set_size='bytes'))
                              for p in ('cold', 'restart')])
        report = dict(schema_version=1, kind='equal-mode', corpus_revision=case['revision'], mode='lexical',
                      platform='macOS-13', repeat=4, oracle_sha256=paired.digest(paired.HERE / 'scan-oracle.json'),
                      protocol_sha256=paired.digest(paired.HERE / 'protocol.json'),
                      executable_sha256=dict(baseline='a'*64, candidate='b'*64),
                      revisions=dict(baseline='1'*40, candidate='2'*40),
                      pairs=[dict(number=i+1, order=paired.order(i),
                                  observations={c: copy.deepcopy(row) for c in paired.order(i)}) for i in range(4)])
        report.update(paired.summaries(report))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            for mutate in ('none', 'fingerprint', 'summary', 'roster', 'rss-unit', 'revision'):
                changed = copy.deepcopy(report)
                candidate = changed['pairs'][0]['observations']['candidate']
                if mutate == 'fingerprint':
                    candidate['fingerprints']['edit'] = 'stale'
                if mutate == 'summary':
                    changed['paired_resource_deltas']['cold']['peak_rss_bytes']['median'] = 42
                if mutate == 'roster':
                    changed['pairs'].pop()
                if mutate == 'rss-unit':
                    candidate['processes'][0].update(rss_byte_multiplier=1024, peak_rss_bytes=123*1024)
                if mutate == 'revision':
                    changed['revisions']['baseline'] = ''
                path.write_text(json.dumps(changed))
                run = subprocess.run([sys.executable, '-B', str(SPEC.origin), '--replay', str(path)],
                                     text=True, capture_output=True, timeout=30)
                self.assertEqual(run.returncode, 0 if mutate == 'none' else 2, mutate)

    def test_failed_replay_rejects_tampered_partial_evidence(self):
        import copy
        original = json.loads((paired.HERE / 'resource-trials/stale-response.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            for mutation in ('none', 'prior-fingerprint', 'missing-stage', 'negative-receipt',
                             'late-receipt', 'unknown-stage', 'extra-stage', 'resource-unit', 'malformed-fingerprint', 'rejected-fingerprint'):
                report = copy.deepcopy(original)
                row = next(r for pair in report['pairs'] for r in pair['observations'].values()
                           if r['status'] == 'failed')
                if mutation == 'prior-fingerprint': row['fingerprints']['cold'] = 'corrupt'
                if mutation == 'missing-stage': del row['seconds']['different']
                if mutation == 'negative-receipt': row['failure']['receipt_seconds'] = -999
                if mutation == 'late-receipt': row['failure']['receipt_seconds'] = row['failure']['seconds_through_cleanup'] + 1
                if mutation == 'unknown-stage': row['failure']['stage'] = 'unknown'
                if mutation == 'extra-stage': row['seconds']['restart_shutdown'] = 1
                if mutation == 'resource-unit': row['processes'][0]['original_units']['cpu'] = 'minutes'
                if mutation == 'malformed-fingerprint': row['fingerprints']['edit'] = 'invalid digest'
                if mutation == 'rejected-fingerprint': row['fingerprints']['edit'] = '0' * 64
                path.write_text(json.dumps(report))
                run = subprocess.run([sys.executable, '-B', str(SPEC.origin), '--replay', str(path)],
                                     capture_output=True, timeout=30)
                self.assertEqual(run.returncode, 1 if mutation in ('none', 'rejected-fingerprint') else 2, mutation)
