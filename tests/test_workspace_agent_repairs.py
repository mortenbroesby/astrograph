import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest import mock

PATH = Path(__file__).resolve().parents[1] / 'benchmarks/workspace-repair/pilot/grader.py'
spec = importlib.util.spec_from_file_location('pilot_grader', PATH)
grader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grader)
controls = grader.controls


class CitationTests(unittest.TestCase):
    def test_signature_does_not_cover_multiline_calculation(self):
        source = b'export function quote(quantity) {\n  return Math.ceil(\n    quantity\n  );\n}\n'
        sources = {'active.js': source}
        labels = {'calculation': {'path': 'active.js', 'start_line': 2, 'end_line': 4}}
        citation = {'path': 'active.js', 'start_line': 1, 'end_line': 1,
                    'excerpt': 'export function quote(quantity) {\n'}
        self.assertFalse(grader.grade_citations(sources, labels, [citation])['passed'])
        citation.update(start_line=2, end_line=4, excerpt='  return Math.ceil(\n    quantity\n  );\n')
        self.assertTrue(grader.grade_citations(sources, labels, [citation])['passed'])

    def test_stale_excerpt_and_wrong_target_fail(self):
        sources = {'active.js': b'new\n', 'old.js': b'old\n'}
        labels = {'implementation': {'path': 'active.js', 'start_line': 1, 'end_line': 1}}
        for citation in (
            {'path': 'active.js', 'start_line': 1, 'end_line': 1, 'excerpt': 'old\n'},
            {'path': 'old.js', 'start_line': 1, 'end_line': 1, 'excerpt': 'old\n'},
        ):
            self.assertFalse(grader.grade_citations(sources, labels, [citation])['passed'])

    def test_behavior_is_independent_of_citations(self):
        _, before = controls.fixture()
        after = controls.edit(before, 'Math.round(quantity)', [controls.ACTIVE])
        line = after[controls.ACTIVE].decode()
        labels = {'implementation': {'path': controls.ACTIVE, 'start_line': 1, 'end_line': 1}}
        citations = [dict(labels['implementation'], excerpt=line)]
        result = grader.grade_observation(before, after, controls.behavior('retargeted', [0, 1, 3, 4, 10]), labels, citations)
        self.assertTrue(result['citations']['passed'])
        self.assertFalse(result['public_behavior'])
        self.assertTrue(result['direct_behavior'])
        self.assertTrue(result['scope'])

    def test_strict_grader_rejects_a_signature_label_on_the_actual_multiline_edit(self):
        _, before = controls.fixture()
        after = controls.edit(before, 'Math.ceil(\n    quantity\n  )', [controls.ACTIVE])
        after[controls.ACTIVE] = after[controls.ACTIVE].replace(b'{ return', b'{\n  return')
        labels = {
            name: {key: ordinary[key] for key in ('path', 'start_line', 'end_line')}
            for name, ordinary in controls.labels(after, controls.ACTIVE).items()
        }
        citations = [dict(label, excerpt=b''.join(after[label['path']].splitlines(keepends=True)[
            label['start_line'] - 1:label['end_line']
        ]).decode()) for label in labels.values()]
        with mock.patch.object(subprocess, 'Popen', side_effect=AssertionError('replay executed a process')):
            result = grader.grade_reviewed_observation(
                before, after, controls.REPAIRED, labels, citations, answer_supported=True)
        self.assertTrue(result['public_behavior'])
        self.assertTrue(result['direct_behavior'])
        self.assertFalse(result['citations']['passed'])

    def test_five_precise_supports_and_semantic_answer_are_independent(self):
        _, before = controls.fixture()
        after = controls.edit(before, '-Math.floor(\n    -quantity\n  )', [controls.ACTIVE])
        after[controls.ACTIVE] = (after[controls.ACTIVE].replace(b'total:', b'\n  total:')
                                 .replace(b"'retargeted'", b'"retargeted"'))
        labels, citations = grader._calibration_labels(after, 2, 4)
        outcome = grader.grade_reviewed_observation(
            before, after, controls.REPAIRED, labels, list(citations.values()), answer_supported=False)
        self.assertTrue(outcome['citations']['passed'])
        self.assertFalse(outcome['answer_supported'])
        outcome = grader.grade_reviewed_observation(
            before, after, None, labels, list(citations.values()), answer_supported=True)
        self.assertTrue(outcome['answer_supported'])
        self.assertTrue(outcome['citations']['passed'])
        self.assertFalse(outcome['public_behavior'])
        self.assertFalse(outcome['direct_behavior'])
        incomplete = [citation for name, citation in citations.items() if name != 'sibling']
        outcome = grader.grade_reviewed_observation(
            before, after, controls.REPAIRED, labels, incomplete, answer_supported=True)
        self.assertFalse(outcome['citations']['labels']['sibling'])
        self.assertFalse(outcome['citations']['passed'])


if __name__ == '__main__':
    unittest.main()
