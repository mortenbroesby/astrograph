"""Public relative named imports and a single explicit forwarding hop."""
import json
import subprocess
import unittest

import test_file_outline as outline
from selected_stdio import Stdio
from test_codex_launcher import check_endpoint


FUNCTION = b'function hook() { return 1 }'
CALLERS = ['barrel.ts', 'direct.ts']


class DottedImportTests(unittest.TestCase):
    binary = outline.FileOutlineTests.binary
    setUpClass = classmethod(outline.FileOutlineTests.setUpClass.__func__)
    setUp = outline.FileOutlineTests.setUp

    def fixture(self, spec, name):
        (self.left / name).write_bytes('// café\r\nexport '.encode() + FUNCTION + b'\r\n')
        (self.left / 'index.ts').write_text(f"export {{ hook }} from '{spec}'\n")
        for path, module in [('direct.ts', spec), ('barrel.ts', './index')]:
            (self.left / path).write_text(
                f"import {{ hook }} from '{module}'\n"
                f"export function {path[:-3]}() {{ return hook() }}\n")
        return Stdio(self.binary, self.left)

    def both(self, server, tool, *args, **params):
        raw = subprocess.check_output(
            [self.binary, tool.replace('_', '-'), *args, '--root', self.left], timeout=20)
        result = json.loads(raw)
        self.assertEqual(result, server.call(tool, params))
        return result

    def route(self, row, path):
        check_endpoint(row['import'], self.left, path, (self.left / path).read_bytes().splitlines()[0])
        self.assertEqual('reexport' in row, path == 'barrel.ts')
        if path == 'barrel.ts':
            check_endpoint(row['reexport'], self.left, 'index.ts', (self.left / 'index.ts').read_bytes().rstrip())

    def check_routes(self, server, name, valid=True):
        for path in CALLERS:
            nav = self.both(server, 'follow_import', path, 'hook', path=path, name='hook')
            self.assertEqual(nav['status'], 'resolved' if valid else 'unresolved')
            if valid:
                check_endpoint(nav['destination'], self.left, name, FUNCTION)
                self.route(nav, path)
            else:
                self.assertNotIn('destination', nav)

        symbol = f'{name}::hook#function'
        args = dict(repo=str(self.left), symbol_id=symbol)
        refs = self.both(server, 'find_references', name, 'hook', **args)
        impact = self.both(server, 'find_call_impact', symbol, **args)
        self.assertEqual([r['site']['path'] for r in refs['references']], CALLERS if valid else [])
        self.assertEqual([r['caller_id'] for r in impact['callers']],
                         ['barrel.ts::barrel#function', 'direct.ts::direct#function'] if valid else [])
        if not valid:
            return

        self.assertEqual((refs['status'], refs['coverage']), ('resolved', 'supported_subset'))
        self.assertEqual((impact['status'], impact['coverage']), ('complete', 'supported_subset'))
        check_endpoint(refs['source'], self.left, name, FUNCTION)
        for row in refs['references']:
            path = row['site']['path']
            start = (self.left / path).read_bytes().index(b'hook()')
            self.assertEqual(row['site'], dict(path=path, start_byte=start, end_byte=start + 4,
                                               start_line=2, end_line=2, excerpt='hook'))
            self.route(row, path)
        for row in impact['callers']:
            hop, = row['path']
            path = row['caller_id'].split('::')[0]
            check_endpoint(hop['call_site'], self.left, path, b'hook()')
            check_endpoint(hop['destination'], self.left, name, FUNCTION)
            if path == 'barrel.ts':
                self.route(hop, path)
            else:
                self.assertNotIn('reexport', hop)

    def test_plain_stem(self):
        with self.fixture('./hook', 'hook.ts') as server:
            self.check_routes(server, 'hook.ts')

    def test_dotted_stem_and_live_ambiguity(self):
        name = 'hook.service.ts'
        with self.fixture('./hook.service', name) as server:
            self.check_routes(server, name)
            for filename in ('hook.service.tsx', 'hook.service.d.ts', 'hook.service.js', 'hook.service'):
                with self.subTest(competitor=filename):
                    sibling = self.left / filename
                    sibling.write_text('export declare function hook(): number;\n' if filename.endswith('.d.ts')
                                       else 'export function hook() { return 2 }\n')
                    self.check_routes(server, name, valid=False)
                    sibling.unlink()
                    self.check_routes(server, name)
            # Select the actual declaration, so an invalid selector cannot mask a false edge.
            (self.left / name).rename(self.left / 'real.ts')
            (self.left / name).symlink_to('real.ts')
            self.check_routes(server, 'real.ts', valid=False)

    def test_explicit_typescript_suffix(self):
        with self.fixture('./hook.service.ts', 'hook.service.ts') as server:
            self.check_routes(server, 'hook.service.ts')
            (self.left / 'hook.service.tsx').write_text('export function hook() { return 2 }\n')
            self.check_routes(server, 'hook.service.ts')

    def test_explicit_javascript_suffix_is_not_a_stem(self):
        with self.fixture('./hook.js', 'hook.js.ts') as server:
            self.check_routes(server, 'hook.js.ts', valid=False)
