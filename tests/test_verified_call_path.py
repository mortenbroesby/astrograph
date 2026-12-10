"""Exact-source public path acceptance, with independently labelled routes."""
from copy import deepcopy
import json
import hashlib
from pathlib import Path
import runpy
import subprocess
import unittest

import test_file_outline as outline
from test_codex_launcher import check_endpoint
from test_file_outline import encoded
from selected_stdio import Stdio


class VerifiedCallPathTests(unittest.TestCase):
    binary = outline.FileOutlineTests.binary
    setUpClass = classmethod(outline.FileOutlineTests.setUpClass.__func__)
    setUp = outline.FileOutlineTests.setUp

    def cli(self, root, source, target, **options):
        command = [self.binary, 'trace-call-path', source, target, '--root', root]
        for key, value in options.items():
            command += ['--' + key.replace('_', '-'), str(value)]
        raw = subprocess.check_output(command, timeout=20)
        if 'max_result_bytes' in options:
            self.assertLessEqual(len(raw.rstrip(b'\n')), options['max_result_bytes'])
        return json.loads(raw)

    def path(self, server, root, source, target, **options):
        args = dict(repo=str(root), source_symbol_id=source, target_symbol_id=target, **options)
        value = server.call('trace_call_path', args)
        self.assertEqual(value, self.cli(root, source, target, **options))
        return value

    def check_route(self, value, root, labels):
        self.assertEqual(value['status'], 'verified')
        self.assertEqual(value['hop_count'], len(labels))
        self.assertEqual(len(value['path']), len(labels))
        for row, (source_path, caller, site, target_path, target) in zip(value['path'], labels, strict=True):
            check_endpoint(row['source'], root, source_path, caller)
            data = (root / source_path).read_bytes()
            start = data.index(caller) + caller.index(site)
            self.assertEqual(row['call_site'], dict(path=source_path, start_byte=start,
                end_byte=start + len(site), start_line=1 + data[:start].count(b'\n'),
                end_line=1 + data[:start + len(site) - 1].count(b'\n'), excerpt=site.decode()))
            check_endpoint(row['destination'], root, target_path, target)

    def test_pilot_original_edited_and_shifted(self):
        pilot = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                    'benchmarks/jcodemunch-matched/edit-chain/replay.py'))
        hashes = json.loads((Path(__file__).resolve().parents[1] / 'benchmarks/jcodemunch-matched/edit-chain/results.json').read_text())['source_sha256']
        with Stdio(self.binary, self.left) as server:
            for version, terminal, shift in [('ORIGINAL', 'charge', 0), ('EDITED', 'reserve', 0),
                                              ('SHIFTED', 'reserve', 2)]:
                self.assertEqual(hashlib.sha256(pilot[version].encode()).hexdigest(), hashes[{'ORIGINAL':'before', 'EDITED':'after', 'SHIFTED':'shifted'}[version]])
                (self.left / 'pilot.js').write_text(pilot[version])
                source, target = 'pilot.js::dispatch#function', f'pilot.js::{terminal}#function'
                value = self.path(server, self.left, source, target)
                checkout = ('function checkout() {\n    ' + ('audit' if terminal == 'charge' else 'notify') +
                            '();\n    log();\n    return ' + terminal + '();\n}').encode()
                labels = [('pilot.js', b'function dispatch() {\n    return checkout();\n}', b'checkout()',
                           'pilot.js', checkout),
                          ('pilot.js', checkout, f'{terminal}()'.encode(), 'pilot.js',
                           f'function {terminal}() {{}}'.encode())]
                self.check_route(value, self.left, labels)
                self.assertEqual([r['call_site']['start_line'] for r in value['path']], [12 + shift, 9 + shift])
                self.assertEqual([(r['source_id'], r['destination_id']) for r in value['path']],
                                 [(source, 'pilot.js::checkout#function'), ('pilot.js::checkout#function', target)])
                for row in value['path']:
                    direct = server.call('get_call_hierarchy', dict(repo=str(self.left),
                                         symbol_id=row['source_id'], direction='callees'))
                    evidence = [dict(status=callee['status'], call_site=callee['call_site'],
                                     destination=callee['destination'])
                                for callee in direct['callees'] if callee['status'] == 'resolved']
                    self.assertIn(dict(status='resolved', call_site=row['call_site'], destination=row['destination']),
                                  evidence)
                    for endpoint in (row['source'], row['call_site'], row['destination']):
                        opened = server.call('read_source', dict(path=endpoint['path'],
                            start_line=endpoint['start_line'], end_line=endpoint['end_line']))
                        data = (self.left / endpoint['path']).read_bytes()
                        self.assertEqual(opened['excerpt'].encode(), b''.join(data.splitlines(keepends=True)[
                            endpoint['start_line'] - 1:endpoint['end_line']]))

    def linked_fixture(self):
        for root, peer in ((self.left, 'primary'), (self.right, 'alternate')):
            (root / 'src').mkdir()
            (root / 'src/dispatch.ts').write_bytes(
                b"import { checkout } from './checkout';\nexport function dispatch() { return checkout(); }\n")
            (root / 'src/checkout.ts').write_bytes(
                (f"import {{ charge as pay }} from './{peer}';\n" +
                 "import { dispatch } from './dispatch';\nexport function checkout() {\n" +
                 "    if (false) dispatch();\n    return pay();\n}\n").encode())
            for name in ('primary', 'alternate'):
                (root / f'src/{name}.ts').write_bytes('// café 梨 🍐\r\nexport function charge() { return 7; }\r\n'.encode())

    def test_linked_cycle_retarget_and_negative_evidence(self):
        self.linked_fixture()
        source = 'src/dispatch.ts::dispatch#function'
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for root, server, peer in ((self.left, left, 'primary'), (self.right, right, 'alternate')):
                target = f'src/{peer}.ts::charge#function'
                value = self.path(server, root, source, target)
                checkout = b'function checkout() {\n    if (false) dispatch();\n    return pay();\n}'
                labels = [('src/dispatch.ts', b'function dispatch() { return checkout(); }', b'checkout()',
                           'src/checkout.ts', checkout),
                          ('src/checkout.ts', checkout, b'pay()', f'src/{peer}.ts', b'function charge() { return 7; }')]
                self.check_route(value, root, labels)
                self.assertEqual([r['call_site']['start_line'] for r in value['path']], [2, 5])
                other = 'alternate' if peer == 'primary' else 'primary'
                absent = self.path(server, root, source, f'src/{other}.ts::charge#function')
                self.assertEqual((absent['status'], absent['path']), ('not_found', []))
                shifted = deepcopy(value)
                shifted['path'][1]['call_site']['start_byte'] += 1
                with self.assertRaises(AssertionError):
                    self.check_route(shifted, root, labels)
                wrong = deepcopy(value)
                wrong['path'][1]['destination']['path'] = f'src/{other}.ts'
                with self.assertRaises(AssertionError):
                    self.check_route(wrong, root, labels)
            path = self.left / 'src/checkout.ts'
            path.write_bytes(path.read_bytes().replace(b"'./primary'", b"'./alternate'"))
            value = self.path(left, self.left, source, 'src/alternate.ts::charge#function')
            self.assertEqual(value['path'][1]['destination']['path'], 'src/alternate.ts')
            self.assertEqual(self.path(left, self.left, source, 'src/primary.ts::charge#function')['status'], 'not_found')
            # Current snapshots also update after an equal-length site edit.
            path.write_bytes(path.read_bytes().replace(b'pay()', b'0 + 1'))
            self.assertEqual(self.path(left, self.left, source, 'src/alternate.ts::charge#function')['status'], 'not_found')
            self.assertEqual(self.path(right, self.right, source, 'src/alternate.ts::charge#function')['status'], 'verified')

    def test_shortest_ties_cycles_and_zero_hops(self):
        for root in (self.left, self.right):
            # Reverse file creation and call order oppose lexical path order.
            names = ('z', 'a') if root == self.left else ('a', 'z')
            for name in names:
                (root / f'{name}.ts').write_text("import { end } from './end';\nexport function step() { end(); }\n")
            (root / 'end.ts').write_text('export function end() {}\n')
            (root / 'start.ts').write_text("import { step as z } from './z';\nimport { step as a } from './a';\n"
                                            'function start() { z(); a(); start(); }\n')
            with Stdio(self.binary, root) as server:
                args = ('start.ts::start#function', 'end.ts::end#function')
                for _ in range(3):
                    value = self.path(server, root, *args)
                    self.assertEqual(value['hop_count'], 2)
                    self.assertEqual(value['path'][0]['destination']['path'], 'a.ts')
                same = self.path(server, root, args[0], args[0])
                self.assertEqual((same['status'], same['hop_count'], same['path']), ('verified', 0, []))
                (root / 'start.ts').write_text("import { step as z } from './z';\nimport { end } from './end';\n"
                                               'function start() { z(); end(); }\n')
                value = self.path(server, root, *args)
                self.assertEqual(value['hop_count'], 1)

    def test_depth_analysis_and_response_limits(self):
        (self.left / 'main.ts').write_text('function start() { mid(); }\nfunction mid() { end(); }\nfunction end() {}\n')
        source, target = 'main.ts::start#function', 'main.ts::end#function'
        with Stdio(self.binary, self.left) as server:
            value = self.path(server, self.left, source, target, max_depth=1)
            self.assertEqual((value['status'], value['path']), ('incomplete', []))
            self.assertIn('depth', value['reason'])
            self.assertEqual(self.path(server, self.left, source, target, max_depth=2)['status'], 'verified')
            for budget in (320, 600, 1200, 2400, 4000, 16384):
                result = server.result('trace_call_path', dict(repo=str(self.left),
                    source_symbol_id=source, target_symbol_id=target, max_result_bytes=budget))
                self.assertLessEqual(encoded(result), budget)
                value = json.loads(result['content'][0]['text'])
                cli = self.cli(self.left, source, target, max_result_bytes=budget)
                for response in (value, cli):
                    if response['status'] != 'verified':
                        self.assertEqual((response['status'], response['path']), ('incomplete', []))
                        self.assertTrue(response['budget_truncated'])
            full = server.result('trace_call_path', dict(repo=str(self.left),
                source_symbol_id=source, target_symbol_id=target, max_result_bytes=1048576))
            exact = encoded(full)
            for budget, status in ((exact - 1, 'incomplete'), (exact, 'verified')):
                result = server.result('trace_call_path', dict(repo=str(self.left),
                    source_symbol_id=source, target_symbol_id=target, max_result_bytes=budget))
                self.assertLessEqual(encoded(result), budget)
                self.assertEqual(json.loads(result['content'][0]['text'])['status'], status)
            exact = encoded(self.cli(self.left, source, target, max_result_bytes=1048576))
            self.assertEqual(self.cli(self.left, source, target, max_result_bytes=exact)['status'], 'verified')
            self.assertEqual(self.cli(self.left, source, target, max_result_bytes=exact - 1)['status'], 'incomplete')
            # More retained calls than the shared analyzer permits.
            # Each file fits independently; their combined candidates exceed
            # the request budget, proving it is not reset for another hop.
            (self.left / 'main.ts').write_text("import { mid } from './mid';\nfunction start() { mid(); }\n" +
                                               'function noise() { ' + 'mid();' * 8300 + '}\n')
            (self.left / 'mid.ts').write_text('export function mid() { end(); }\nfunction noise() { ' +
                                              'end();' * 8300 + '}\nfunction end() {}\n')
            value = self.path(server, self.left, source, 'mid.ts::end#function', max_result_bytes=1048576)
            self.assertEqual((value['status'], value['path']), ('incomplete', []))
            self.assertIn('budget', value['reason'])

    def test_depth_limit_does_not_analyze_deeper_files(self):
        files = {
            'entry.ts': "import { branch } from './a-branch';\nimport { bridge } from './z-bridge';\n"
                        'export function entry() { branch(); return bridge(); }\n',
            'a-branch.ts': "import { leaf } from './a-leaf';\nexport function branch() { return leaf(); }\n",
            'a-leaf.ts': "import { heavy } from './heavy';\nexport function leaf() { return heavy(); }\n",
            'z-bridge.ts': "import { goal } from './goal';\nexport function bridge() { return goal(); }\n",
            'goal.ts': 'export function goal() { return 7; }\nexport function unreachable() {}\n',
            'heavy.ts': 'function other() {}\nexport function heavy() {\n' + 'other();\n' * 16500 + '}\n',
        }
        for name, content in files.items():
            (self.left / name).write_text(content)

        source = 'entry.ts::entry#function'
        with Stdio(self.binary, self.left) as server:
            value = self.path(server, self.left, source, 'goal.ts::goal#function', max_depth=2)
            self.check_route(value, self.left, [
                ('entry.ts', b'function entry() { branch(); return bridge(); }', b'bridge()',
                 'z-bridge.ts', b'function bridge() { return goal(); }'),
                ('z-bridge.ts', b'function bridge() { return goal(); }', b'goal()',
                 'goal.ts', b'function goal() { return 7; }'),
            ])
            absent = self.path(server, self.left, source, 'goal.ts::unreachable#function', max_depth=2)
            self.assertEqual((absent['status'], absent['path'], absent['reason']),
                             ('incomplete', [], 'maximum path depth reached'))

    def test_invalid_arguments_and_unresolved_endpoints(self):
        (self.left / 'main.ts').write_text('function start() { unknown(); }\nfunction end() {}\n')
        source, target = 'main.ts::start#function', 'main.ts::end#function'
        with Stdio(self.binary, self.left) as server:
            base = dict(repo=str(self.left), source_symbol_id=source, target_symbol_id=target)
            for extra in (dict(max_depth=0), dict(max_depth=9), dict(max_depth=1.5),
                          dict(max_result_bytes=319), dict(extra=True), dict(repo=str(self.right)),
                          dict(target_symbol_id='../main.ts::end#function')):
                with self.assertRaises(ValueError):
                    server.call('trace_call_path', base | extra)
            self.assertEqual(self.path(server, self.left, source, target)['status'], 'incomplete')
            self.assertEqual(self.path(server, self.left, source, 'main.ts::missing#function')['status'], 'incomplete')
            # Invalid calls do not break subsequent valid frames.
            self.assertEqual(self.path(server, self.left, target, target)['status'], 'verified')
        result = subprocess.run([self.binary, 'trace-call-path', source, target, '--root', self.left,
                                 '--max-depth', '9'], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
