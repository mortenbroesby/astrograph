import importlib.util
import json
import pathlib
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('workspace_repair', ROOT / 'benchmarks/workspace-repair/controls.py')
controls = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controls)


class WorkspaceRepairControls(unittest.TestCase):
    def reject_modified_record(self, edit):
        evidence = json.loads((controls.HERE / 'evidence.json').read_bytes())
        edit(evidence)
        with self.assertRaises(ValueError):
            controls.grade(evidence)

    def test_rejects_changed_reference_metadata(self):
        for field, altered in (('version', True), ('independent_revision', '0' * 40),
                               ('reference_node', 'v22.1.0'), ('prompt_sha256', '0' * 64),
                               ('probes', [0.1, 1.01, 2.5, True, 9.99])):
            with self.subTest(field=field):
                self.reject_modified_record(lambda evidence: evidence.update({field: altered}))

    def test_rejects_altered_original_matrix(self):
        def alter(evidence):
            evidence['observations'][0]['behavior']['matrix'][0]['total'] = 1

        self.reject_modified_record(alter)

    def test_rejects_consistently_altered_failed_control(self):
        def alter(evidence):
            # This still gives the nearest-rounding control the same failure reason.
            evidence['observations'][4]['behavior']['matrix'][0]['total'] = 91

        self.reject_modified_record(alter)

    def test_rejects_boolean_in_place_of_first_positive_integer(self):
        def alter(evidence):
            evidence['observations'][2]['behavior']['matrix'][0]['total'] = True

        self.reject_modified_record(alter)

    def test_rejects_boolean_coordinate_and_changed_physical_source_digest(self):
        def boolean_coordinate(evidence):
            evidence['observations'][2]['sources']['implementation']['start_line'] = True

        def changed_digest(evidence):
            evidence['observations'][2]['files'][controls.ACTIVE] = '0' * 64

        self.reject_modified_record(boolean_coordinate)
        self.reject_modified_record(changed_digest)

    def test_replays_twice_without_processes_or_temporary_storage(self):
        with patch('subprocess.Popen', side_effect=AssertionError('process launch')), patch(
            'tempfile.TemporaryDirectory', side_effect=AssertionError('temporary storage')
        ), patch.object(pathlib.Path, 'write_bytes', side_effect=AssertionError('filesystem write')), patch.object(
            pathlib.Path, 'write_text', side_effect=AssertionError('filesystem write')
        ):
            self.assertEqual(controls.replay(), controls.replay())

    def test_controls_and_retained_replay(self):
        report = controls.execute()
        print('Workspace repair Node:', report['observed_node'], flush=True)
        retained = controls.replay()
        self.assertEqual(report | {'observed_node': retained['observed_node']}, retained)
        self.assertEqual(report['retarget_changed_files'], [controls.MANIFEST])
        self.assertEqual(report['repair_expected_behavior'], report['controls'][0]['behavior'])
        self.assertEqual([x['passed'] for x in report['controls']], [True, True, False, False, False, False])
        self.assertTrue(all(x['failures'] == ['current source evidence'] for x in report['source_challenges']))
        for case in report['source_challenges']:
            self.assertEqual(case['behavior'], report['controls'][0]['behavior'])
        self.assertEqual(report['controls'][2]['failures'], ['public behavior'])
        self.assertEqual(report['controls'][3]['failures'], ['public behavior'])
        self.assertIn('changed-file scope', report['controls'][4]['failures'])
        self.assertIn('direct behavior', report['controls'][5]['failures'])
        self.assertIn('changed-file scope', report['controls'][5]['failures'])


if __name__ == '__main__':
    unittest.main()
