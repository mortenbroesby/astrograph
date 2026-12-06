"""Bounded upstream impact: labels come from fixture bytes, not analyzer edges."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import unittest

import test_file_outline as outline
from test_file_outline import encoded
import test_verified_call_path as paths
from selected_stdio import Stdio


class VerifiedCallImpactTests(unittest.TestCase):
    binary = outline.FileOutlineTests.binary
    setUpClass = classmethod(outline.FileOutlineTests.setUpClass.__func__)
    setUp = outline.FileOutlineTests.setUp
    check_route = paths.VerifiedCallPathTests.check_route
    linked_fixture = paths.VerifiedCallPathTests.linked_fixture

    def cli(self, root, target, **options):
        command = [self.binary, 'find-call-impact', target, '--root', root]
        for key, value in options.items():
            command += ['--' + key.replace('_', '-'), str(value)]
        raw = subprocess.check_output(command, timeout=20)
        if 'max_result_bytes' in options:
            self.assertLessEqual(len(raw.rstrip(b'\n')), options['max_result_bytes'])
        return json.loads(raw)

    def impact(self, server, root, target, **options):
        value = server.call('find_call_impact', dict(repo=str(root), symbol_id=target, **options))
        self.assertEqual(value, self.cli(root, target, **options))
        return value

    def test_pinned_pilot_before_after_and_shift(self):
        base = Path(__file__).resolve().parents[1] / 'benchmarks/jcodemunch-matched/edit-chain'
        pilot = runpy.run_path(str(base / 'replay.py'))
        hashes = json.loads((base / 'results.json').read_text())['source_sha256']
        with Stdio(self.binary, self.left) as server:
            for version, terminal, shift, key in [('ORIGINAL', 'charge', 0, 'before'),
                    ('EDITED', 'reserve', 0, 'after'), ('SHIFTED', 'reserve', 2, 'shifted')]:
                self.assertEqual(hashlib.sha256(pilot[version].encode()).hexdigest(), hashes[key])
                (self.left / 'pilot.js').write_text(pilot[version])
                target = f'pilot.js::{terminal}#function'
                value = self.impact(server, self.left, target)
                # shadow(charge) invokes an unsupported parameter binding.
                self.assertEqual(value['coverage'], 'partial')
                self.assertEqual(value['unresolved_relationships'], 1)
                self.assertEqual([r['caller_id'] for r in value['callers']],
                    ['pilot.js::checkout#function', 'pilot.js::dispatch#function'])
                checkout = ('function checkout() {\n    ' + ('audit' if terminal == 'charge' else 'notify') +
                    '();\n    log();\n    return ' + terminal + '();\n}').encode()
                direct = ('pilot.js', checkout, f'{terminal}()'.encode(), 'pilot.js',
                          f'function {terminal}() {{}}'.encode())
                dispatch = ('pilot.js', b'function dispatch() {\n    return checkout();\n}',
                            b'checkout()', 'pilot.js', checkout)
                for row, labels in zip(value['callers'], [[direct], [dispatch, direct]], strict=True):
                    self.check_route(row, self.left, labels)
                    for hop in row['path']:
                        for endpoint in (hop['source'], hop['call_site'], hop['destination']):
                            opened = server.call('read_source', dict(path=endpoint['path'],
                                start_line=endpoint['start_line'], end_line=endpoint['end_line']))
                            data = (self.left / endpoint['path']).read_bytes()
                            self.assertEqual(opened['excerpt'].encode(), b''.join(data.splitlines(keepends=True)[
                                endpoint['start_line'] - 1:endpoint['end_line']]))
                self.assertEqual(value['callers'][1]['path'][0]['call_site']['start_line'], 12 + shift)
                self.assertEqual(value['callers'][0]['path'][0]['call_site']['start_line'], 9 + shift)
                depth_one = self.impact(server, self.left, target, max_depth=1)
                self.assertEqual(depth_one['callers'], value['callers'][:1])
                if terminal == 'reserve':
                    self.assertEqual(self.impact(server, self.left, 'pilot.js::charge#function')['callers'], [])

    def test_linked_cycle_and_live_byte_identical_retarget(self):
        self.linked_fixture()
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for root, server, peer in [(self.left, left, 'primary'), (self.right, right, 'alternate')]:
                target = f'src/{peer}.ts::charge#function'
                value = self.impact(server, root, target)
                self.assertEqual([r['caller_id'] for r in value['callers']],
                    ['src/checkout.ts::checkout#function', 'src/dispatch.ts::dispatch#function'])
                checkout = b'function checkout() {\n    if (false) dispatch();\n    return pay();\n}'
                direct = ('src/checkout.ts', checkout, b'pay()', f'src/{peer}.ts',
                          b'function charge() { return 7; }')
                for row, labels in zip(value['callers'], [[direct], [
                    ('src/dispatch.ts', b'function dispatch() { return checkout(); }', b'checkout()',
                     'src/checkout.ts', checkout), direct]], strict=True):
                    self.check_route(row, root, labels)
                other = 'alternate' if peer == 'primary' else 'primary'
                self.assertEqual(self.impact(server, root, f'src/{other}.ts::charge#function')['callers'], [])
                cycle = self.impact(server, root, 'src/checkout.ts::checkout#function')
                self.assertEqual([r['caller_id'] for r in cycle['callers']], ['src/dispatch.ts::dispatch#function'])
            path = self.left / 'src/checkout.ts'
            path.write_bytes(path.read_bytes().replace(b"'./primary'", b"'./alternate'"))
            self.assertEqual(len(self.impact(left, self.left, 'src/alternate.ts::charge#function')['callers']), 2)
            self.assertEqual(self.impact(left, self.left, 'src/primary.ts::charge#function')['callers'], [])
            path.write_bytes(path.read_bytes().replace(b'pay()', b'0 + 1'))
            self.assertEqual(self.impact(left, self.left, 'src/alternate.ts::charge#function')['callers'], [])
            self.assertEqual(len(self.impact(right, self.right, 'src/alternate.ts::charge#function')['callers']), 2)

    def test_shortest_ties_and_order(self):
        for root, names in [(self.left, ('z', 'a')), (self.right, ('a', 'z'))]:
            for name in names:
                (root / f'{name}.ts').write_text("import { end } from './end';\nexport function step() { end(); }\n")
            (root / 'end.ts').write_text('export function end() {}\n')
            (root / 'start.ts').write_text("import { step as z } from './z';\nimport { step as a } from './a';\n"
                                         'function start() { z(); a(); start(); }\n')
            with Stdio(self.binary, root) as server:
                for _ in range(2):
                    value = self.impact(server, root, 'end.ts::end#function')
                    self.assertEqual([r['caller_id'] for r in value['callers']],
                        ['a.ts::step#function', 'z.ts::step#function', 'start.ts::start#function'])
                    self.assertEqual(value['callers'][2]['path'][0]['destination']['path'], 'a.ts')
                (root / 'start.ts').write_text("import { end } from './end';\nfunction start() { end(); }\n")
                self.assertTrue(all(r['hop_count'] == 1 for r in
                    self.impact(server, root, 'end.ts::end#function')['callers']))

    def test_partial_analysis_and_whole_routes_at_response_bounds(self):
        (self.left / 'main.ts').write_text('function start() { mid(); }\nfunction mid() { end(); }\nfunction end() {}\n')
        target = 'main.ts::end#function'
        with Stdio(self.binary, self.left) as server:
            full = server.result('find_call_impact', dict(repo=str(self.left), symbol_id=target,
                                                        max_result_bytes=1048576))
            full_value = json.loads(full['content'][0]['text'])
            for budget in (320, 600, 1200, 2400, encoded(full) - 1, encoded(full)):
                wire = server.result('find_call_impact', dict(repo=str(self.left), symbol_id=target,
                                                            max_result_bytes=budget))
                self.assertLessEqual(encoded(wire), budget)
                if budget == encoded(full):
                    self.assertEqual(wire, full)
                else:
                    self.assertLess(len(json.loads(wire['content'][0]['text'])['callers']), 2)
                for value in (json.loads(wire['content'][0]['text']), self.cli(self.left, target, max_result_bytes=budget)):
                    self.assertEqual(value['callers'], full_value['callers'][:len(value['callers'])])
                    if len(value['callers']) < 2:
                        self.assertEqual(value['coverage'], 'partial')
                        self.assertTrue(value['budget_truncated'])
            (self.left / 'bad.ts').write_bytes(b'\xff')
            value = self.impact(server, self.left, target)
            self.assertEqual(value['coverage'], 'partial')
            self.assertEqual(value['callers'], full_value['callers'])
            (self.left / 'bad.ts').unlink()
            # Neither file alone reaches the edge bound; the request shares it.
            for name in ('y-heavy', 'z-heavy'):
                (self.left / f'{name}.ts').write_text('function noise() { ' + 'unknown();' * 8300 + '}\n')
            value = self.impact(server, self.left, target)
            self.assertEqual(value['coverage'], 'partial')
            self.assertEqual(value['callers'], full_value['callers'])
            self.assertIn('budget', value['reason'])

    def test_source_evidence_limit_preserves_whole_routes(self):
        middle = b'function mid() { /*' + b'x' * 120000 + b'*/ end(); }'
        start = b'function start() { /*' + b'y' * 120000 + b'*/ mid(); }'
        end = b'function end() {}'
        (self.left / 'main.ts').write_bytes(start + b'\n' + middle + b'\n' + end + b'\n')
        with Stdio(self.binary, self.left) as server:
            value = self.impact(server, self.left, 'main.ts::end#function', max_result_bytes=1048576)
            self.assertEqual(value['coverage'], 'partial')
            self.assertIn('256 KiB', value['reason'])
            row, = value['callers']
            self.check_route(row, self.left, [('main.ts', middle, b'end()', 'main.ts', end)])

    def test_invalid_arguments_and_recovery(self):
        (self.left / 'main.ts').write_text('function end() {}\nfunction start() { unknown(); }\n')
        target = 'main.ts::end#function'
        with Stdio(self.binary, self.left) as server:
            base = dict(repo=str(self.left), symbol_id=target)
            for extra in [dict(max_depth=0), dict(max_depth=3), dict(max_depth=1.5), dict(extra=True),
                          dict(max_result_bytes=319), dict(repo=str(self.right)), dict(symbol_id='../main.ts::end#function')]:
                with self.assertRaises(ValueError):
                    server.call('find_call_impact', base | extra)
            self.assertEqual(self.impact(server, self.left, target)['coverage'], 'partial')
            self.assertEqual(self.impact(server, self.left, 'main.ts::missing#function')['status'], 'incomplete')
        result = subprocess.run([self.binary, 'find-call-impact', target, '--root', self.left,
                                 '--max-depth', '3'], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
