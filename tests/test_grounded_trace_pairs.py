"""Synthetic controls for prospective preparation; no provider study or independent votes."""
import copy
from contextlib import nullcontext
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmarks/zustand-heldout/matched'))
SPEC = importlib.util.spec_from_file_location(
    'grounded_trace_study', ROOT / 'benchmarks/frontend-lab/grounded-trace-pairs/study.py')
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


REPLAY_SPEC = importlib.util.spec_from_file_location('grounded_trace_live_replay', study.HERE / 'replay_live.py')
replay_live = importlib.util.module_from_spec(REPLAY_SPEC)
with patch.dict(sys.modules, {'study': study}):
    REPLAY_SPEC.loader.exec_module(replay_live)

PROBE_SPEC = importlib.util.spec_from_file_location('grounded_trace_probe_replay', study.HERE / 'local_probe_replay.py')
probe_replay = importlib.util.module_from_spec(PROBE_SPEC)
with patch.dict(sys.modules, {'study': study}), patch.object(sys, 'path', [str(study.HERE), *sys.path]):
    PROBE_SPEC.loader.exec_module(probe_replay)


def fixture():
    # Original contributor-authored text; never a source-bank excerpt.
    source = ('export function release() {\n  return "reveal"\n}\n\n'
              'export function darkroom() {\n  return "bath"\n}\n')
    facts = [dict(id='hop-1', expected='release returns reveal', path='game.ts',
                  blob=study.blob(source.encode()), lines=[1, 3])]
    label = dict(format='claims', facts=facts)
    answer = json.dumps(dict(claims=[dict(text='Release returns reveal.',
                  citations=[dict(path='game.ts', start=1, end=3)])]))
    row = dict(launched=True, process_status=0, timeout=False, answer=answer,
               sources={'game.ts': source, 'sibling.ts': 'export const darkroom = true\n'},
               protocol_verified=True, seconds=4, usage_observations=[dict(
                   input_tokens=100, cached_input_tokens=80, output_tokens=10, reasoning_output_tokens=3)],
               final_usage_observed=True, event_stream_complete=True,
               calls=[dict(tool='exec_command', outcome='ok')])
    judgment = dict(answer_sha256=study.sha(answer.encode()), unsupported_material_claim=False, abstention='none',
                    facts={'hop-1': dict(correct=True, claims=[0])})
    return row, judgment, label


def full_fixture():
    base, vote, label = fixture()
    rows, judgments = [], {}
    for scheduled in study.roster():
        row = dict(copy.deepcopy(base), **scheduled, blind=f"blind-{scheduled['slot']}")
        rows.append(row)
        judgments[row['blind']] = copy.deepcopy(vote)
    return rows, judgments, {task: copy.deepcopy(label) for task in study.TASKS}


class GroundedTracePairsTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(study.platform, 'platform', return_value='synthetic-host'))
        self.enterContext(patch.object(study, 'client_environment', return_value=nullcontext({})))
        self.enterContext(patch.object(study, 'private_directory', side_effect=lambda path: path.resolve()))

        fixture_executable = Path(__file__).resolve()
        read = study.read

        def synthetic_pins(path):
            data = read(path)
            if path.name == 'input-pins.json':
                data['client_executable_sha256'] = study.sha(fixture_executable.read_bytes())
            return data

        self.enterContext(patch.object(study.shutil, 'which', return_value=str(fixture_executable)))
        self.enterContext(patch.object(study, 'read', side_effect=synthetic_pins))

    def test_missing_roster_cannot_become_blind_empty_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp)
            destination = private / 'review'
            with self.assertRaisesRegex(ValueError, 'unfinished roster'):
                study.blind_export(private, destination)
            self.assertFalse(destination.exists())

    def test_latin_square_and_separate_comparator(self):
        rows = study.roster()
        self.assertEqual(len(rows), 36)
        self.assertEqual(len([r for r in rows if r['cohort'] == 'primary']), 27)
        for task in study.TASKS:
            for arm in study.ARMS:
                selected = [r for r in rows if r['task'] == task and r['arm'] == arm]
                self.assertEqual(sorted(r['position'] for r in selected), [1, 2, 3])
                self.assertEqual(sorted(r['repetition'] for r in selected), [1, 2, 3])
        self.assertTrue(all(r['cohort'] == 'comparator' for r in rows[27:]))

    def test_prompt_parity_and_predeclared_direction(self):
        for task in study.TASKS:
            self.assertEqual(study.prompt(task, 'native'), study.prompt(task, 'available'))
            self.assertEqual(study.prompt(task, 'directed'), study.prompt(task, 'native')+study.DIRECT)
            self.assertNotIn('Astrograph', study.prompt(task, 'native'))

    def test_matched_command_isolation(self):
        for arm in (*study.ARMS, 'jcodemunch'):
            cmd = study.command('birthday-edited', arm, 'CORPUS', 'BINARY', 'CACHE', 'ANSWER')
            self.assertEqual(cmd[cmd.index('-m')+1], study.MODEL)
            for flag in ('--ignore-user-config', '--ignore-rules', '--ephemeral', 'project_doc_max_bytes=0',
                         'model_reasoning_effort="low"', 'permissions.trial.network.enabled=false'):
                self.assertIn(flag, cmd)
            self.assertEqual(any('mcp_servers.astrograph.command' in x for x in cmd), arm in ('available', 'directed'))
            self.assertEqual(any('mcp_servers.jcodemunch.command' in x for x in cmd), arm == 'jcodemunch')

    def test_independent_labels_remain_original_and_retargeted(self):
        labels = study.tasks()
        self.assertEqual([len(labels[t]['facts']) for t in study.TASKS], [9, 17, 17])
        self.assertEqual(labels['birthday-original']['expected_behavior']['target'], [1, 2])
        self.assertEqual(labels['birthday-edited']['expected_behavior']['target'], [2, 2])
        self.assertTrue(any(f['path'].endswith('/projector-game.ts') for f in labels['birthday-edited']['facts']))
        self.assertTrue(any(f['path'].endswith('/inspection.tsx') and f['lines'] == [5, 5] for f in labels['birthday-edited']['facts']))

    def test_probe_adapter_changes_only_exact_active_range_display_name(self):
        original = study.tasks()
        expected = copy.deepcopy(original)
        for task, filename in (('birthday-original', 'game.ts'), ('birthday-edited', 'projector-game.ts')):
            for fact in expected[task]['facts']:
                if fact['path'] == 'demos/birthday-house/' + filename and fact['lines'] == [51, 53]:
                    self.assertNotEqual(fact['expected'], 'Distance')
                    fact['expected'] = 'Distance'
        self.assertEqual(probe_replay.probe_labels(), expected)
        self.assertEqual(study.tasks(), original)

    def test_probe_adapter_rejects_missing_or_ambiguous_active_range(self):
        for copies in (0, 2):
            labels = study.tasks()
            facts = labels['birthday-edited']['facts']
            active = next(f for f in facts if f['path'] == 'demos/birthday-house/projector-game.ts'
                          and f['lines'] == [51, 53])
            facts.remove(active)
            facts.extend(copy.deepcopy(active) for _ in range(copies))
            with patch.object(study, 'tasks', return_value=labels):
                with self.assertRaisesRegex(ValueError, 'expected one pinned active distance label'):
                    probe_replay.probe_labels()

    def test_complete_source_supported_answer(self):
        row, vote, label = fixture()
        quality = study.grade(row, vote, label)
        self.assertTrue(quality['grounded'])
        self.assertEqual(quality['evidence_covered'], 1)

    def test_right_file_wrong_sibling_rejected_with_costs_preserved(self):
        row, vote, label = fixture()
        answer = json.loads(row['answer'])
        answer['claims'][0]['citations'] = [dict(path='game.ts', start=5, end=7)]
        row['answer'] = json.dumps(answer)
        vote['answer_sha256'] = study.sha(row['answer'].encode())
        quality = study.grade(row, vote, label)
        self.assertFalse(quality['grounded'])
        self.assertTrue(quality['strict_format'])
        self.assertEqual(quality['citations_valid'], 1)
        self.assertEqual(quality['facts_correct'], 1)
        self.assertEqual(quality['evidence_covered'], 0)
        self.assertEqual(row['seconds'], 4)

    def test_stale_source_identity_rejected(self):
        row, vote, label = fixture()
        row['sources']['game.ts'] = row['sources']['game.ts'].replace('reveal', 'hidden')
        self.assertFalse(study.grade(row, vote, label)['grounded'])

    def test_right_coordinates_missing_connection_rejected(self):
        row, vote, label = fixture()
        row['answer'] = row['answer'].replace('"start": 1', '"start": 2')
        vote['answer_sha256'] = study.sha(row['answer'].encode())
        self.assertEqual(study.grade(row, vote, label)['evidence_covered'], 0)

    def test_unsupported_claim_and_protocol_unknown_rejected(self):
        for field in ('unsupported', 'protocol', 'failed', 'timeout'):
            row, vote, label = fixture()
            if field == 'unsupported': vote['unsupported_material_claim'] = True
            if field == 'protocol': row['protocol_verified'] = False
            if field == 'failed': row['process_status'] = 1
            if field == 'timeout': row['timeout'] = True
            self.assertFalse(study.grade(row, vote, label)['grounded'], field)

    def test_bad_format_retains_fact_denominator(self):
        row, vote, label = fixture()
        row['answer'] = 'not JSON'
        vote['answer_sha256'] = study.sha(row['answer'].encode())
        vote['facts']['hop-1'] = dict(correct=False, claims=[])
        quality = study.grade(row, vote, label)
        self.assertFalse(quality['strict_format'])
        self.assertEqual(quality['fact_count'], 1)
        self.assertEqual(quality['facts_correct'], 0)

    def test_review_bound_to_answer_and_claim(self):
        row, vote, label = fixture()
        row['answer'] += ' '
        with self.assertRaisesRegex(ValueError, 'differs from blind review'):
            study.grade(row, vote, label)
        vote['answer_sha256'] = study.sha(row['answer'].encode())
        vote['facts']['hop-1']['claims'] = [20]
        with self.assertRaisesRegex(ValueError, 'unknown supporting claim'):
            study.grade(row, vote, label)

    def test_failed_attempt_cost_included_without_cache_double_counting(self):
        rows, votes, labels = full_fixture()
        # A semantically wrong answer still consumes a successfully completed provider turn.
        votes[rows[0]['blind']]['facts']['hop-1']['correct'] = False
        rows[0]['seconds'] = 100
        with patch.object(study, 'tasks', return_value=labels):
            report = study.report(rows, votes)
        arm = next(s for s in report['slices'] if s['task'] == rows[0]['task'] and s['arm'] == rows[0]['arm'])
        self.assertEqual((arm['attempts'], arm['grounded']), (3, 2))
        self.assertEqual(arm['tokens']['total'], 330)  # 100 input + 10 output, cached/reasoning are subsets.
        self.assertEqual(arm['tokens']['per_grounded'], 165)
        self.assertEqual(arm['seconds']['per_grounded'], 54)
        self.assertEqual(report['attempts'][0]['provider_subsets']['cache_read_input'], 80)
        self.assertEqual(report['paired'][0]['jointly_grounded'], 2)

    def test_missing_failed_usage_is_unknown_not_free(self):
        rows, votes, labels = full_fixture()
        rows[0]['process_status'] = 1
        with patch.object(study, 'tasks', return_value=labels):
            report = study.report(rows, votes)
        metric = report['slices'][0]['tokens']
        self.assertIsNone(metric['total'])
        self.assertEqual(metric['observed_sum'], 220)
        self.assertEqual(metric['unknown_attempts'], 1)
        self.assertEqual(metric['reason'], 'incomplete numerator')

    def test_all_failures_zero_denominator_undefined(self):
        rows, votes, labels = full_fixture()
        for vote in votes.values():
            vote['unsupported_material_claim'] = True
        with patch.object(study, 'tasks', return_value=labels):
            report = study.report(rows, votes)
        self.assertEqual(report['slices'][0]['tokens']['total'], 330)
        self.assertIsNone(report['slices'][0]['tokens']['per_grounded'])
        self.assertEqual(report['slices'][0]['tokens']['reason'], 'zero grounded successes')
        self.assertTrue(all(p['jointly_grounded'] == 0 for p in report['paired']))

    def test_omitted_reordered_duplicate_slot_rejected(self):
        rows, votes, labels = full_fixture()
        for changed in (rows[:-1], list(reversed(rows)), [rows[0]]+rows[:-1]):
            with patch.object(study, 'tasks', return_value=labels):
                with self.assertRaisesRegex(ValueError, 'frozen roster'):
                    study.report(changed, votes)

    def test_zero_adoption_fallback_and_failed_call_counts(self):
        rows, votes, labels = full_fixture()
        rows[1]['calls'] = [dict(tool='astrograph.search_code', outcome='failed'),
                           dict(tool='astrograph.follow_import', outcome='ok'),
                           dict(tool='exec_command', outcome='ok')]
        with patch.object(study, 'tasks', return_value=labels):
            report = study.report(rows, votes)
        first, second = report['attempts'][:2]
        self.assertEqual(first['astrograph_calls'], 0)
        self.assertEqual((second['astrograph_calls'], second['failed_calls'], second['fallback_reads']), (2, 1, 1))
        self.assertEqual(second['first_tool'], 'astrograph.search_code')

    def test_nan_negative_and_boolean_costs_rejected(self):
        for bad in (float('nan'), -1, True):
            with self.assertRaisesRegex(ValueError, 'nonnegative cost'):
                study.rate([dict(seconds=bad, quality={'grounded': False})], 'seconds')

    def test_canvas_strict_limit_preserved_and_excerpts_checked(self):
        source = ''.join(f'line {i}\n' for i in range(1, 11))
        label = dict(format='canvas', expected_answer='one two three four', facts=[
            dict(id=f'hop-{i}', path=f'{i}.ts', blob=study.blob(source.encode()), lines=[1, 1]) for i in range(4)])
        citations = [dict(path=f'{i}.ts', start=1, end=1, excerpt='line 1') for i in range(4)]
        row, _, _ = fixture()
        row['sources'] = {f'{i}.ts': source for i in range(4)}
        vote = dict(unsupported_material_claim=False, abstention='none', facts={f'hop-{i}': dict(correct=True, claims=[0]) for i in range(4)})
        for last in (1, 10):
            citations[0].update(end=last, excerpt='\n'.join(source.splitlines()[:last]))
            row['answer'] = json.dumps(dict(answer='one two three four', citations=citations))
            vote['answer_sha256'] = study.sha(row['answer'].encode())
            quality = study.grade(row, vote, label)
            self.assertEqual(quality['grounded'], last == 1)
            self.assertEqual(quality['historical_strict'], last == 1)

    def test_freeze_is_exact_and_unknowns_are_explicit(self):
        # The completed study records the planner from its integration commit.
        # Check that planner and the entire frozen study together from Git.
        revision = "02ee98346ef531862f55a6943f62ea02220d95f3"
        exported = subprocess.check_output(
            ["git", "archive", "--format=zip", revision, "benchmarks", "openspec"], cwd=ROOT
        )
        with tempfile.TemporaryDirectory() as temporary:
            archived = Path(temporary)
            with ZipFile(io.BytesIO(exported)) as tree:
                tree.extractall(archived)
            folder = archived / study.HERE.relative_to(ROOT)
            immutable_manifest = (folder / "manifest.json").read_bytes()
            self.assertEqual((study.HERE / "manifest.json").read_bytes(), immutable_manifest)
            command = [sys.executable, "-B", str(folder / "study.py"), "check-freeze"]
            accepted = subprocess.run(command, cwd=archived, capture_output=True, text=True)
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            archived_replay = archived / "benchmarks/frontend-lab/behavior-trace/replay.py"
            with archived_replay.open("ab") as stream:
                stream.write(b"\n# Mutated archived replay for negative control.\n")
            rejected = subprocess.run(command, cwd=archived, capture_output=True, text=True)
            self.assertEqual(rejected.returncode, 1)
            self.assertIn("freeze differs", rejected.stderr)
        frozen = json.loads(immutable_manifest)
        self.assertIsNone(frozen['token_limit'])
        self.assertIn('peak_memory', frozen['unknown_counters'])
        self.assertIn('jcodemunch-mcp 1.108.501', frozen['comparator']['client'])

    def test_blind_packets_omit_conditions_and_retain_nonlaunches(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp).resolve()
            for row in study.roster():
                directory = private / 'roster' / f"slot-{row['slot']}"
                directory.mkdir(parents=True)
                study.write(directory / 'terminal.json', dict(state='not_launched'))
            destination = private / 'review'
            study.blind_export(private, destination)
            packets = [study.read(p) for p in destination.glob('*.json')]
            mapping = study.read(private / 'blind-map.json')
            self.assertEqual(len(packets), 36)
            self.assertEqual(len(set(mapping.values())), 36)
            for packet in packets:
                self.assertEqual(set(packet), {'id', 'task', 'answer', 'answer_sha256', 'label'})
                self.assertEqual(packet['answer'], '')
                self.assertNotIn('arm', packet)
                self.assertNotIn('slot', packet)
            with self.assertRaisesRegex(ValueError, 'already exists'):
                study.blind_export(private, private / 'replacement')
            self.assertFalse((private / 'replacement').exists())

    def test_one_missing_terminal_blocks_entire_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp).resolve()
            for row in study.roster()[:-1]:
                directory = private / 'roster' / f"slot-{row['slot']}"
                directory.mkdir(parents=True)
                study.write(directory / 'terminal.json', dict(state='failed'))
            with self.assertRaisesRegex(ValueError, 'unfinished roster'):
                study.blind_export(private, private / 'review')
            self.assertFalse((private / 'review').exists())
            self.assertFalse((private / 'blind-map.json').exists())

    def test_malformed_citation_is_a_format_failure(self):
        row, vote, label = fixture()
        answer = json.loads(row['answer'])
        answer['claims'][0]['citations'][0]['path'] = []
        row['answer'] = json.dumps(answer)
        vote['answer_sha256'] = study.sha(row['answer'].encode())
        self.assertFalse(study.grade(row, vote, label)['strict_format'])

    def test_unlaunched_slot_with_invented_cost_is_rejected(self):
        rows, votes, labels = full_fixture()
        rows[0]['launched'] = False
        with patch.object(study, 'tasks', return_value=labels):
            with self.assertRaisesRegex(ValueError, 'unlaunched slot'):
                study.report(rows, votes)

    def test_boolean_process_exit_cannot_pass(self):
        rows, votes, labels = full_fixture()
        rows[0]['process_status'] = False
        with patch.object(study, 'tasks', return_value=labels):
            with self.assertRaisesRegex(ValueError, 'process status'):
                study.report(rows, votes)

    def test_trace_collector_preserves_import_tool_and_observed_sol_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            bundle = directory / 'traces/trace-synthetic'
            bundle.mkdir(parents=True)
            events = [dict(type='inference_started', request_payload='request'),
                dict(type='tool_call_started', tool_call_id='call', invocation_payload='invoke'),
                dict(type='tool_call_ended', tool_call_id='call', result_payload='result')]
            (bundle / 'trace.jsonl').write_text(''.join(json.dumps(dict(payload=e))+'\n' for e in events))
            payloads = dict(request=dict(model=study.MODEL, reasoning=dict(effort='low')),
                            invoke=dict(tool_namespace='mcp__astrograph', tool_name='follow_import'),
                            result=dict(value=dict(content=[], isError=False)))
            with patch.object(study.prior_collect, 'observations', return_value=(None, None, {'omissions': []}, None)), patch.object(
                    study.prior_collect, 'checked_payload', side_effect=lambda bundle, ref, kind: payloads[ref]):
                requests, calls, portable = study.trace_observations(directory, None)
            self.assertEqual(requests, [dict(model=study.MODEL, effort='low')])
            self.assertEqual(calls, [dict(tool='astrograph.follow_import', outcome='ok')])


    def run_slot_fixture(self, private):
        binary = private / 'fake-binary'
        binary.write_bytes(b'synthetic executable; never executed')
        directory = private / 'roster/slot-1'
        corpus = directory / 'corpus'
        corpus.mkdir(parents=True)
        (corpus / 'one.ts').write_bytes(b'export const one = 1\n')
        (directory / 'cache').mkdir()
        files = {'one.ts': study.blob((corpus / 'one.ts').read_bytes())}
        plan = dict(slot=1, argv=study.command('canvas-original', 'native', corpus, binary,
                    directory / 'cache', directory / 'answer'),
                    manifest_sha256=study.sha((study.HERE / 'manifest.json').read_bytes()),
                    source_pin=dict(files=1, manifest_sha256=study.sha(json.dumps(files, sort_keys=True).encode())))
        study.write(directory / 'plan.json', plan)
        return binary, directory

    def test_controller_single_launch_and_no_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp).resolve()
            binary, directory = self.run_slot_fixture(private)
            child = MagicMock(returncode=0)
            with patch.object(study, 'verify_freeze', return_value={'deadline_seconds': 100}), patch.object(
                    study, 'BINARY', study.sha(binary.read_bytes())), patch.object(
                    study.subprocess, 'check_output', return_value=study.VERSION+'\n'), patch.object(
                    study.subprocess, 'Popen', return_value=child) as launch:
                study.run_slot(private, 1, binary)
                with self.assertRaises(FileExistsError):
                    study.run_slot(private, 1, binary)
                self.assertEqual(launch.call_count, 1)
                child.wait.assert_called_once_with(timeout=100)
            self.assertEqual(study.read(directory / 'terminal.json')['state'], 'completed')

    def test_controller_timeout_retained_and_process_group_killed(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp).resolve()
            binary, directory = self.run_slot_fixture(private)
            child = MagicMock(returncode=-9, pid=12345)
            child.wait.side_effect = [study.subprocess.TimeoutExpired('synthetic', 100), None]
            with patch.object(study, 'verify_freeze', return_value={'deadline_seconds': 100}), patch.object(
                    study, 'BINARY', study.sha(binary.read_bytes())), patch.object(
                    study.subprocess, 'check_output', return_value=study.VERSION+'\n'), patch.object(
                    study.subprocess, 'Popen', return_value=child), patch.object(study.os, 'killpg') as kill:
                study.run_slot(private, 1, binary)
                kill.assert_called_once_with(12345, study.signal.SIGKILL)
            self.assertEqual(study.read(directory / 'terminal.json')['state'], 'timeout')
            self.assertTrue(study.read(directory / 'exit.json')['timeout'])

    def test_controller_setup_failure_retained_without_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp).resolve()
            binary, directory = self.run_slot_fixture(private)
            with patch.object(study, 'verify_freeze', return_value={'deadline_seconds': 100}), patch.object(
                    study.subprocess, 'Popen') as launch:
                with self.assertRaisesRegex(ValueError, 'binary differs'):
                    study.run_slot(private, 1, binary)
                launch.assert_not_called()
            self.assertEqual(study.read(directory / 'terminal.json')['state'], 'not_launched')
            self.assertTrue((directory / 'dispatch-reservation.json').exists())

    def test_controller_spawn_failure_retains_attempt_and_elapsed(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp).resolve()
            binary, directory = self.run_slot_fixture(private)
            with patch.object(study, 'verify_freeze', return_value={'deadline_seconds': 100}), patch.object(
                    study, 'BINARY', study.sha(binary.read_bytes())), patch.object(
                    study.subprocess, 'check_output', return_value=study.VERSION+'\n'), patch.object(
                    study.subprocess, 'Popen', side_effect=OSError('synthetic spawn failure')):
                with self.assertRaisesRegex(OSError, 'synthetic spawn failure'):
                    study.run_slot(private, 1, binary)
            self.assertEqual(study.read(directory / 'terminal.json')['state'], 'failed')
            self.assertIsNone(study.read(directory / 'exit.json')['process_status'])
            self.assertGreaterEqual(study.read(directory / 'exit.json')['seconds'], 0)

    def test_discovery_replay_matches_exact_call_and_delivery(self):
        call = dict(type='tool_search_call', call_id='broker-id', execution='client', status='completed',
                    arguments={'query': 'synthetic'},)
        output = dict(type='tool_search_output', call_id='broker-id', execution='client', status='completed',
                      tools=[{'type': 'namespace', 'name': 'synthetic', 'tools': []}])
        evidence = replay_live.broker_evidence([('response', [call]), ('request', [output])], len)
        self.assertEqual((evidence['calls'], evidence['deliveries']), (1, 1))
        self.assertGreater(evidence['argument_tokens'], 0)
        self.assertGreater(evidence['delivered_schema_tokens'], 0)

        for rows, reason in (
                ([('response', [call])], 'missing broker wire evidence'),
                ([('response', [dict(call, type='unsupported_call')])], 'unexpected omitted tool call'),
                ([('response', [call]), ('request', [dict(output, call_id='other')])],
                 'unmatched broker delivery'),
                ([('response', [call]), ('request', [output, output])], 'duplicate broker delivery'),
                ([('response', [call]), ('request', [output, dict(output, type='unknown_search_output')])],
                 'unknown broker request item'),
                ([('response', [call]), ('other', [output])], 'unknown broker frame')):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                replay_live.broker_evidence(rows, len)

    def test_collection_keeps_all_unlaunched_slots_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp).resolve()
            binary = private / 'fake-binary'
            binary.write_bytes(b'synthetic; never executed')
            study.write(private / 'blind-map.json', {str(r['slot']): f"id-{r['slot']}" for r in study.roster()})
            study.write(private / 'source-audit.json', {})
            for row in study.roster():
                (private / 'roster' / f"slot-{row['slot']}" / 'corpus').mkdir(parents=True)
            with patch.object(study, 'verify_freeze'), patch.object(study, 'BINARY', study.sha(binary.read_bytes())):
                rows = study.collect(private, binary, None)
            votes = {r['blind']: dict(answer_sha256=study.sha(b''), unsupported_material_claim=False,
                abstention='unjustified', facts={f['id']: dict(correct=False, claims=[])
                for f in study.tasks()[r['task']]['facts']}) for r in rows}
            result = study.report(rows, votes)
            self.assertEqual(len(result['attempts']), 36)
            self.assertTrue(all(s['grounded'] == 0 and s['unobserved'] == 3 for s in result['slices']))
            self.assertTrue(all(s['tokens']['total'] is None for s in result['slices']))


if __name__ == '__main__':
    unittest.main()
