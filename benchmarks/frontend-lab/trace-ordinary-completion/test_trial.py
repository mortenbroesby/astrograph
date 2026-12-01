"""Controls for the one-field prototype and prospective evidence gate."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import proxy
import trial


class Protocol(unittest.TestCase):
    def test_only_initialize_instructions_changes(self):
        reply = b'{"jsonrpc":"2.0","id":1,"result":{"capabilities":{}}}\n'
        self.assertEqual(proxy.transform(reply, 'tools/list', 'candidate'), reply)
        self.assertEqual(proxy.transform(reply, 'initialize', 'released'), reply)
        changed = json.loads(proxy.transform(reply, 'initialize', 'candidate'))
        self.assertEqual(changed['result'].pop('instructions'), proxy.GUIDANCE)
        self.assertEqual(changed, json.loads(reply))

    def test_refuses_to_replace_upstream_instructions(self):
        reply = b'{"result":{"instructions":"new upstream guidance"}}'
        with self.assertRaises(ValueError):
            proxy.transform(reply, 'initialize', 'candidate')


class Grounding(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        # Distinct active/inactive identity even with identical source bytes.
        for name in ('ui.tsx', 'old.ts', 'new.ts'):
            (self.root / name).write_text('α\nline two\nline three\n')
        self.frozen = {'source_pins': {'edited': trial.source_pin(self.root)},
            'tasks': {'edited': [dict(id='binding', path='ui.tsx', alternatives=[[[1, 1], [3, 3]]]),
                                 dict(id='rule', path='new.ts', alternatives=[[[2, 3]]])]}}
        self.answer = {'claims': [
            {'text': 'The UI imports the active rule.', 'citations': [
                {'path': 'ui.tsx', 'start': 1, 'end': 3}]},
            {'text': 'The rule changes state once.', 'citations': [
                {'path': 'new.ts', 'start': 2, 'end': 3}]}]}
        self.support = {'binding': [0], 'rule': [1]}

    def score(self, answer=None, support=None):
        return trial.evidence(answer or self.answer, 'edited', self.root, self.frozen,
                              self.support if support is None else support)

    def test_complete_coordinates_still_need_independent_semantics(self):
        result = self.score()
        self.assertTrue(result['citation_coverage'])
        self.assertIsNone(result['factual_correctness'])
        self.assertFalse(result['qualified'])

    def test_inactive_sibling_is_rejected(self):
        answer = copy.deepcopy(self.answer)
        answer['claims'][1]['citations'][0]['path'] = 'old.ts'
        self.assertEqual(self.score(answer)['missing'], ['rule'])

    def test_endpoints_without_binding_fail(self):
        answer = copy.deepcopy(self.answer)
        answer['claims'][0]['citations'][0]['end'] = 1
        self.assertEqual(self.score(answer)['missing'], ['binding'])

    def test_unrelated_claim_cannot_launder_citations(self):
        self.assertEqual(self.score(support={'binding': [1], 'rule': [0]})['missing'],
                         ['binding', 'rule'])

    def test_same_length_stale_source_fails(self):
        (self.root / 'new.ts').write_text('β\nline two\nline three\n')
        with self.assertRaises(ValueError):
            self.score()

    def test_format_separate_from_source_support(self):
        # No historical eight-line cap: exact support determines the verdict.
        result = self.score()
        self.assertEqual(result['citation_format']['longest_range'], 3)
        self.assertFalse(trial.evidence(self.answer, 'edited', self.root,
                                       self.frozen)['citation_coverage'])

    def test_no_result_without_four_independently_reviewed_sessions(self):
        self.assertIsNone(trial.outcome([])['name'])
        self.assertEqual(trial.outcome([{'slot': i, 'complete': True,
            'independent_review': True} for i in range(1, 5)])['name'], 'stopped')

    def test_all_answers_and_unique_prototype_attribution_required(self):
        rows = [dict(slot=i, independent_review=True, complete=True, factual_correctness=True,
            active_source=True, citation_support=True, tool_offer_audit=True,
            source_delivery_audit=True, launch_audit=True, natural_active_binding_evidence=True,
            unique_cited_binding_attribution=True) for i in range(1, 5)]
        self.assertEqual(trial.outcome(rows)['name'], 'qualified')
        rows[0]['complete'] = False
        self.assertEqual(trial.outcome(rows)['name'], 'stopped')
        rows[0]['complete'] = True
        rows[1]['unique_cited_binding_attribution'] = None
        self.assertEqual(trial.outcome(rows)['name'], 'stopped')
        self.assertEqual(trial.outcome(rows)['failed'],
                         [{'slot': 2, 'checks': ['unique_cited_binding_attribution']}])

    def test_long_ranges_are_reported_without_changing_support(self):
        for path in self.root.iterdir():
            path.write_text('line\n' * 12)
        self.frozen['source_pins']['edited'] = trial.source_pin(self.root)
        self.answer['claims'][0]['citations'][0]['end'] = 12
        result = self.score()
        self.assertTrue(result['citation_coverage'])
        self.assertFalse(result['citation_format']['historical_eight_line_cap_pass'])

    def test_split_support_preserves_connection(self):
        self.answer['claims'][0]['citations'] = [dict(path='ui.tsx', start=1, end=1)]
        self.answer['claims'].append(dict(text='The matching module specifier.',
            citations=[dict(path='ui.tsx', start=3, end=3)]))
        self.support['binding'] = [0, 2]
        self.assertTrue(self.score()['citation_coverage'])


class LaunchSettings(unittest.TestCase):
    def test_identical_plain_prompt_and_available_commands(self):
        commands = {arm: trial.command(arm, Path('/SLOT'), '/BINARY', '/CLIENT')
                    for arm in ('shell', 'candidate')}
        self.assertEqual({cmd[-1] for cmd in commands.values()}, {trial.QUESTION + trial.FORMAT})
        self.assertFalse(any('mcp_servers' in arg for arg in commands['shell']))
        for cmd in commands.values():
            self.assertIn('--ephemeral', cmd)
            self.assertIn('model_reasoning_effort="low"', cmd)


class RetentionTest(unittest.TestCase):
    def test_terminal_failure_without_trace_retains_the_slot(self):
        collect = trial.load('handoff_retention_collect', trial.HERE / 'collect.py')
        with tempfile.TemporaryDirectory() as work:
            private = Path(work)
            slot = private / 'slot-3'
            slot.mkdir()
            (slot / 'terminal.json').write_text(
                '{"state":"launch-failed","exit_code":null,"seconds":0.1}')
            plan = dict(slot=3, stage=str(slot), variant='original', frozen_arm='candidate')
            frozen = dict(settings=dict(model='model', effort='low'))
            observed = collect.inspect_slot(private, slot, plan, frozen)
            self.assertEqual(observed['slot'], 3)
            self.assertEqual(observed['state'], 'launch-failed')
            self.assertEqual(observed['transport_audit'], 'invalid or incomplete')
            self.assertFalse(observed['qualified'])


class FrozenAction(unittest.TestCase):
    def test_exact_fresh_action_rejects_inactive_rule_and_omitted_ownership(self):
        frozen = trial.read(trial.HERE / 'freeze.json')
        root = trial.ROOT / 'target/replay-review/held-out-fixture/edited'
        facts = frozen['tasks']['edited']
        answer = dict(claims=[dict(text=fact['expected'], citations=[
            dict(path=fact['path'], start=a, end=b) for a, b in fact['alternatives'][0]])
            for fact in facts])
        support = {fact['id']: [i] for i, fact in enumerate(facts)}
        check = lambda: trial.evidence(answer, 'edited', root, frozen, support)
        self.assertTrue(check()['citation_coverage'])
        self.assertFalse(check()['qualified'])
        support['state-owner'] = []
        self.assertEqual(check()['missing'], ['state-owner'])
        support['state-owner'] = [1]
        index = next(i for i, fact in enumerate(facts) if fact['id'] == 'count-range')
        answer['claims'][index]['citations'][0]['path'] = trial.PREFIX + 'compute.ts'
        self.assertEqual(check()['missing'], ['count-range'])

    def test_duplicate_roster_cannot_qualify(self):
        self.assertIsNone(trial.outcome([dict(slot=1, independent_review=True)] * 4)['name'])

if __name__ == '__main__':
    unittest.main()
