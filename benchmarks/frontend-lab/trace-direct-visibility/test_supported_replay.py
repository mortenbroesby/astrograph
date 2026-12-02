"""Offline controls; no provider dispatch and no new grades."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import supported_replay as replay


class ReplayControls(unittest.TestCase):
    def test_split_support_union_and_gap(self):
        fact = dict(id='link', path='ui.tsx', alternatives=[[[1, 2], [4, 4]]],
                    byte_alternatives=[[[0, 7], [10, 12]]])
        answer = dict(claims=[dict(citations=[dict(path='ui.tsx', start=a, end=b)])
                              for a, b in [(1, 1), (2, 2), (4, 4)]])
        audit = dict(supporting_claim_indices={'link': [0, 1, 2]})
        spans = [dict(path='ui.tsx', start_byte=0, end_byte=12)]
        self.assertTrue(replay.cited_tool_evidence(answer, audit, [fact], spans))
        self.assertFalse(replay.cited_tool_evidence(answer, audit, [fact], []))
        self.assertFalse(replay.cited_tool_evidence(answer, audit, [fact],
                         [dict(path='ui.tsx', start_byte=0, end_byte=6)]))
        missing_anchor = copy.deepcopy(answer)
        missing_anchor['claims'][2]['citations'] = []
        self.assertFalse(replay.cited_tool_evidence(missing_anchor, audit, [fact], spans))
        answer['claims'][1]['citations'] = []
        self.assertFalse(replay.cited_tool_evidence(answer, audit, [fact], spans))

    def test_completed_shell_missing_final_stops(self):
        report = dict(rows=[dict(slot=1, terminal=dict(state='completed'))],
                      outcome=dict(name='qualified', failures=[]))
        row = ({'slot': 1}, {'state': 'completed'}, None, {})
        replay.require_finals(report, [row])
        self.assertEqual(report['outcome']['name'], 'stopped')
        self.assertEqual(report['outcome']['failures'][0]['slot'], 1)

    def test_staged_labels_use_exact_utf8_crlf_bytes(self):
        import prepare
        trial = prepare.trial
        with tempfile.TemporaryDirectory() as tmp:
            plans = []
            for control in ('a', 'b'):
                for version in ('original', 'edited'):
                    for arm in ('shell', 'candidate'):
                        stage = Path(tmp)/f'{control}-{version}-{arm}'
                        (stage/'corpus').mkdir(parents=True)
                        (stage/'corpus/ui.tsx').write_bytes('é\r\nnext\r\n'.encode())
                        plans.append(dict(stage=str(stage), interaction=control, variant=version, frozen_arm=arm))
            pin = trial.source_pin(Path(plans[0]['stage'])/'corpus')
            fact = dict(id='f', path='ui.tsx', blob=replay.blob('é\r\nnext\r\n'.encode()),
                        expected='link', alternatives=[[[1, 2]]], byte_alternatives=[[[0, 8]]])
            span = dict(fact_id='f', path='ui.tsx', blob=fact['blob'],
                        start_line=1, end_line=2, start_byte=0, end_byte=8)
            case = dict(question='What changes?', tasks={v: [copy.deepcopy(fact)] for v in ('original', 'edited')},
                        connecting_fact_ids={v: ['f'] for v in ('original', 'edited')},
                        connecting_spans={v: [copy.deepcopy(span)] for v in ('original', 'edited')},
                        source_pins={v: pin for v in ('original', 'edited')})
            labels = dict(source_revision='synthetic', source_tree='synthetic',
                          interactions={c: copy.deepcopy(case) for c in ('a', 'b')})
            replay.validate_staged(trial, labels, plans)
            for field, value in [('blob', '0'*40), ('alternatives', [[[True, 2]]]),
                                 ('alternatives', [[[1, 20]]]),
                                 ('byte_alternatives', [[[0, 7]]]),
                                 ('byte_alternatives', [[[False, 8]]]),
                                 ('byte_alternatives', [[[0, 800]]])]:
                bad = copy.deepcopy(labels)
                bad['interactions']['b']['tasks']['edited'][0][field] = value
                with self.subTest(field=field, value=value), self.assertRaises((ValueError, TypeError)):
                    replay.validate_staged(trial, bad, plans)
            for field, value in [('start_byte', True), ('end_byte', 7), ('start_line', 2), ('blob', '0'*40)]:
                bad = copy.deepcopy(labels)
                bad['interactions']['a']['connecting_spans']['original'][0][field] = value
                with self.subTest(connecting_field=field), self.assertRaises(ValueError):
                    replay.validate_staged(trial, bad, plans)
            # Even the last shell export is independently verified.
            (Path(plans[-2]['stage'])/'corpus/ui.tsx').write_bytes(b'stale')
            with self.assertRaisesRegex(ValueError, 'stale or different full export'):
                replay.validate_staged(trial, labels, plans)

    def test_exact_delivery_authentication(self):
        import prepare
        import delivery
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'ui.tsx').write_bytes('é\r\nnext\r\n'.encode())
            row = dict(path='ui.tsx', start_byte=0, end_byte=8, start_line=1, end_line=2,
                       excerpt='é\r\nnext', blob=replay.blob((root/'ui.tsx').read_bytes()))
            def attribute(value):
                events = [('call', ('call-1', dict(tool_namespace='mcp__astrograph', tool_name='search_code'))),
                          ('request', dict(input=[dict(type='function_call_output', call_id='call-1',
                                              output=json.dumps(dict(hits=[value])))]))]
                return delivery.attribute_events(events, root, None, prepare.trial.authenticate)
            self.assertEqual(len(attribute(row)['exact_spans']), 1)
            for field, value in [('start_byte', True), ('end_byte', 7), ('start_line', 2),
                                 ('excerpt', 'wrong'), ('blob', '0'*40)]:
                with self.subTest(field=field), self.assertRaises((ValueError, TypeError)):
                    attribute(row | {field: value})

    def test_shadow_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            shadow = Path(tmp)/'trial.py'
            marker = Path(tmp)/'executed'
            shadow.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
            code = (f"import sys; sys.path.insert(0, {str(replay.HERE)!r}); "
                    f"import supported_replay as r; sys.path.insert(0, {tmp!r}); r.bootstrap()")
            result = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Unapproved helper or shadow', result.stderr)
            self.assertFalse(marker.exists())

    def test_package_shadow_rejected_before_initializer_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)/'trial'
            package.mkdir()
            marker = Path(tmp)/'executed'
            (package/'__init__.py').write_text(
                f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
            code = (f"import sys; sys.path.insert(0, {str(replay.HERE)!r}); "
                    f"import supported_replay as r; sys.path.insert(0, {tmp!r}); r.bootstrap()")
            result = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Unapproved helper or shadow', result.stderr)
            self.assertFalse(marker.exists())

    def test_preloaded_package_rejected_by_module_name(self):
        code = (f"import sys; sys.path.insert(0, {str(replay.HERE)!r}); "
                "import supported_replay as r; from types import ModuleType; "
                "sys.modules['trial'] = ModuleType('trial'); r.bootstrap()")
        result = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Helper imported before authentication: trial', result.stderr)

    def test_stale_compiled_code_cannot_use_approved_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            helper = (Path(tmp)/'trial.py').resolve()
            helper.write_bytes(b'approved = True\n')
            stale = 'raise RuntimeError("stale compiled code executed")'
            code = (f"import sys; sys.path.insert(0, {str(replay.HERE)!r}); "
                    "import supported_replay as r; from pathlib import Path; "
                    f"p = Path({str(helper)!r}); r.execution_guard({{p: p.read_bytes()}}); "
                    f"exec(compile({stale!r}, str(p), 'exec'))")
            result = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Executed code differs from approved source', result.stderr)
            self.assertNotIn('RuntimeError: stale compiled code executed', result.stderr)

    def test_stale_dependency_and_correction_before_import(self):
        # Minimal Git-object provider; neither stale source nor correction is executed.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            here = root/'visibility'
            here.mkdir()
            for name in ['freeze.json', 'continuation_replay.py',
                         *json.loads((replay.HERE/'freeze.json').read_text())['artifacts']]:
                (here/name).write_bytes((replay.HERE/name).read_bytes())
            relative = 'benchmarks/native-cli-trial/audit.py'
            helper = root/relative
            helper.parent.mkdir(parents=True)
            approved = b'raise RuntimeError("never execute")\n'
            helper.write_bytes(approved)
            data_relative = 'benchmarks/zustand-heldout/oracle.json'
            data = root/data_relative
            data.parent.mkdir(parents=True)
            data.write_bytes(b'{"oracle": true}')
            approved_files = {relative: approved, data_relative: data.read_bytes()}
            manifest = dict(approved_main=replay.BASE, sha256={
                path: replay.hashlib.sha256(raw).hexdigest() for path, raw in approved_files.items()
            })
            manifest_path = here/'replay-dependencies.json'
            manifest_path.write_text(json.dumps(manifest))
            manifest_pin = replay.hashlib.sha256(manifest_path.read_bytes()).hexdigest()

            def git(argv):
                return approved_files[argv[-1].split(':', 1)[1]]

            with patch.object(replay, 'ROOT', root), patch.object(replay, 'HERE', here), \
                 patch.object(replay, 'MANIFEST_SHA256', manifest_pin), \
                 patch.object(replay.subprocess, 'check_output', side_effect=git):
                replay.trusted_inputs()
                for path, raw in approved_files.items():
                    target = root/path
                    target.write_bytes(b'changed dependency')
                    with self.assertRaisesRegex(ValueError, 'Stale dependency'):
                        replay.trusted_inputs()
                    target.write_bytes(raw)
                (here/'continuation_replay.py').write_bytes(b'raise RuntimeError("stale correction")')
                with self.assertRaisesRegex(ValueError, 'Continuation correction bytes differ'):
                    replay.trusted_inputs()
                del manifest['sha256'][data_relative]
                manifest_path.write_text(json.dumps(manifest))
                with self.assertRaisesRegex(ValueError, 'Dependency manifest bytes differ'):
                    replay.trusted_inputs()

    def test_bootstrap(self):
        result = subprocess.run([sys.executable, '-B', str(replay.HERE/'supported_replay.py'), 'verify'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('verified', result.stdout)


if __name__ == '__main__':
    unittest.main()
