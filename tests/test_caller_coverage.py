"""Public TypeScript workspace replay across CLI and one live MCP session."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import test_call_hierarchy as hierarchy

TARGET = 'packages/core/price.service.ts'
SYMBOL = TARGET + '::price#function'
DIRECT = 'packages/web/direct.ts'
VIEW = 'packages/web/view.ts'
BARREL = 'packages/core/index.ts'
CAP = 512 * 1024


class CallerCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        hierarchy.CallerTests.setUpClass()
        cls.binary = hierarchy.BINARY

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / '.git').mkdir()
        (self.root / 'package.json').write_text('{"workspaces":["packages/*"]}')
        for folder in ('core', 'web'):
            (self.root / 'packages' / folder).mkdir(parents=True)
        (self.root / TARGET).write_text(
            'export function price(n: number): number;\n'
            'export function price(n: string): number;\n'
            'export function price(n: number | string) { return +n; }\n')
        self.client = hierarchy.Client([self.binary, 'serve', '--root', self.root], self.root)
        self.addCleanup(self.client.close)

    def query(self, method, *cli, **args):
        reply = self.client.call(method, repo=str(self.root), **args)
        self.assertIn('result', reply)
        if 'max_result_bytes' in args:
            size = len(json.dumps(reply['result'], separators=(',', ':'), ensure_ascii=False).encode())
            self.assertLessEqual(size, args['max_result_bytes'])
        value = json.loads(reply['result']['content'][0]['text'])
        if cli:
            command = [self.binary, method.replace('_', '-'), *cli, '--root', self.root]
            self.assertEqual(value, json.loads(subprocess.check_output(command)))
        return value

    def results(self):
        return (self.query('get_call_hierarchy', symbol_id=SYMBOL),
                self.query('find_references', TARGET, 'price', symbol_id=SYMBOL),
                self.query('find_call_impact', SYMBOL, symbol_id=SYMBOL))

    def partial(self, results, reason=None):
        for result in results:
            self.assertEqual(result['coverage'], 'partial')
            self.assertTrue(result['next_step'])
            message = result.get('reason') or result['coverage_reason']
            self.assertTrue(message)
            if reason:
                self.assertIn(reason, message)

    def test_scope_limits_return_partial(self):
        for index in range(2000):
            (self.root / f'noise{index:04}.ts').write_text('export {}\n')
        self.partial(self.results(), '2000')
        compact = self.query('find_references', TARGET, 'price', '--max-result-bytes', '320',
                             symbol_id=SYMBOL, max_result_bytes=320)
        self.partial([compact], '2000')
        self.assertTrue(compact['budget_truncated'])
        for path in self.root.glob('noise*.ts'):
            path.unlink()
        for index in range(33):
            (self.root / f'noise{index:04}.ts').write_bytes(b'//'.ljust(CAP, b'x'))
        self.partial(self.results(), '16 MiB')

    def test_live_workspace_caller_recovery(self):
        (self.root / BARREL).write_text('export { price } from "./price.service";\n')
        (self.root / DIRECT).write_text('import {price} from "../core/price.service";\n'
                                        'export function pay() {return price(1)}\n')
        source = b'import {price} from "../core/index";\nexport function preview() {return price("1")}\n//'
        caller = self.root / VIEW
        for data, gap in ((source.ljust(CAP + 1), 'skipped_files'), (source.ljust(CAP), None),
                          (source.replace(b'/index', b'/wrong'), 'unresolved_import_files'),
                          (source, None)):
            caller.write_bytes(data)
            results = self.results()
            if gap:
                self.partial(results)
                for result in results:
                    self.assertEqual(result[gap], [VIEW])
            else:
                for result in results:
                    self.assertEqual(result['coverage'], 'supported_subset')
            callers, refs, impact = results
            self.assertEqual([row['name'] for row in callers['callers']], ['pay'])
            expected = [DIRECT] if gap else [DIRECT, VIEW]
            self.assertEqual([row['site']['path'] for row in refs['references']], expected)
            for row in refs['references']:
                hierarchy.exact(row['site'], self.root)
            hops = [row['path'][0] for row in impact['callers']]
            self.assertEqual([hop['call_site']['path'] for hop in hops], expected)
            for hop in hops:
                self.assertEqual(hop['destination_id'], SYMBOL)
                for key in ('source', 'call_site', 'destination'):
                    hierarchy.exact(hop[key], self.root)
            if not gap:
                self.assertEqual(hops[1]['reexport']['path'], BARREL)
                for key in ('import', 'reexport'):
                    hierarchy.exact(hops[1][key], self.root)
        start = DIRECT + '::pay#function'
        route = self.query('trace_call_path', start, SYMBOL, source_symbol_id=start, target_symbol_id=SYMBOL)
        self.assertEqual(route['status'], 'verified')
        self.assertEqual(route['path'], hops[:1])

    def test_empty_vs_incomplete(self):
        path = self.root / DIRECT
        path.write_text('import {price} from "./absent";\nexport function pay() {return price(1)}')
        for missing in (True, False):
            results = self.results()
            if missing:
                self.partial(results)
                path.unlink()
            for value in results:
                self.assertEqual(value.get('callers', value.get('references')), [])
                if missing:
                    self.assertEqual(value['unresolved_import_files'], [DIRECT])
                else:
                    self.assertEqual(value['coverage'], 'supported_subset')

    def test_examples_are_bounded_before_verified_rows(self):
        (self.root / DIRECT).write_text('import {price} from "../core/price.service";\n'
                                        'export function pay() {return price(1)}\n')
        names = [f'{i:02}-' + 'x' * 140 + '.ts' for i in range(40)]
        for name in reversed(names):
            (self.root / name).write_bytes(b'\xff')
        results = self.results()
        self.partial(results)
        for value in results:
            self.assertTrue(value['diagnostic_paths_omitted'])
            self.assertEqual(value['skipped_files'], names[:4096 // len(names[0])])
        for method, key in [('find_references', 'references'), ('find_call_impact', 'callers')]:
            value = self.query(method, symbol_id=SYMBOL, max_result_bytes=3200)
            self.assertTrue(value['diagnostic_paths_omitted'])
            self.assertEqual(len(value[key]), 1)
            self.assertEqual(value['skipped_files'], [])
            compact = self.query(method, symbol_id=SYMBOL, max_result_bytes=320)
            self.assertTrue(compact['budget_truncated'])
            self.assertTrue(compact['diagnostic_paths_omitted'])
