"""One TypeScript implementation can own several adjacent signatures."""
import json
import subprocess
import unittest

import test_file_outline as outline
from selected_stdio import Stdio


SIGNATURES = ("function adapt(x: string): string;", "function adapt(x: number): number;")
BODY = "function adapt(x: string | number) { return x; }"
GROUP = "// café\r\n" + "".join(f"export {part}\r\n" for part in (*SIGNATURES, BODY))
CALLER = "export function caller() { return adapt(42); }\r\n"
SYMBOL = "target.ts::adapt#function"


class OverloadTests(unittest.TestCase):
    binary = outline.FileOutlineTests.binary
    setUpClass = classmethod(outline.FileOutlineTests.setUpClass.__func__)
    setUp = outline.FileOutlineTests.setUp

    def both(self, server, tool, *args, **params):
        raw = subprocess.check_output(
            [self.binary, tool.replace('_', '-'), *args, '--root', self.left], timeout=15)
        value = json.loads(raw)
        self.assertEqual(value, server.call(tool, dict(repo=str(self.left), **params)))
        return value

    def evidence(self, path, text):
        data = (self.left / path).read_bytes()
        start = data.index(text.encode())
        line = 1 + data[:start].count(b'\n')
        return dict(path=path, start_byte=start, end_byte=start + len(text.encode()),
                    start_line=line, end_line=line, excerpt=text)

    def declaration(self, server):
        return self.both(server, 'find_declaration', 'target.ts', 'adapt',
                         path='target.ts', name='adapt')

    def check_call(self, path, kind):
        with Stdio(self.binary, self.left) as server:
            implementation = self.evidence('target.ts', BODY)
            result = self.declaration(server)
            self.assertEqual((result['status'], result['match_count'], result['hits']),
                             ('resolved', 1, [implementation]))
            rows = self.both(server, 'outline_file', 'target.ts', path='target.ts')['entries']
            data = (self.left / 'target.ts').read_bytes()
            self.assertEqual([data[r['start_byte']:r['end_byte']].decode()
                              for r in rows if r['name'] == 'adapt'], [*SIGNATURES, BODY])
            refs = self.both(server, 'find_references', 'target.ts', 'adapt', symbol_id=SYMBOL)
            self.assertEqual(refs['source'], implementation)
            self.assertEqual(refs['coverage'], 'supported_subset')
            ref, = refs['references']
            self.assertEqual(ref['kind'], kind)
            call = self.evidence(path, 'adapt(42)')
            self.assertEqual(ref['site'], dict(call, excerpt='adapt', end_byte=call['start_byte'] + 5))
            impact = self.both(server, 'find_call_impact', SYMBOL, symbol_id=SYMBOL)
            self.assertEqual(impact['status'], 'complete')
            caller, = impact['callers']
            self.assertEqual(caller['caller_id'], path + '::caller#function')
            edge, = caller['path']
            self.assertEqual(edge['call_site'], call)
            self.assertEqual(edge['destination'], implementation)

    def test_local(self):
        (self.left / 'target.ts').write_bytes((GROUP + CALLER).encode())
        self.check_call('target.ts', 'local')

    def test_import(self):
        (self.left / 'target.ts').write_bytes(GROUP.encode())
        (self.left / 'use.ts').write_bytes(("import { adapt } from './target';\r\n" + CALLER).encode())
        self.check_call('use.ts', 'imported')

    def test_shadow_and_reassignment_after_live_edit(self):
        target = self.left / 'target.ts'
        shadow = "function shadow(adapt: () => void) { adapt(); }\n"
        target.write_bytes((GROUP + CALLER + shadow).encode())
        with Stdio(self.binary, self.left) as server:
            refs = self.both(server, 'find_references', 'target.ts', 'adapt', symbol_id=SYMBOL)
            ref, = refs['references']
            self.assertEqual(ref['site']['start_byte'], target.read_bytes().index(b'adapt(42)'))
            impact = self.both(server, 'find_call_impact', SYMBOL, symbol_id=SYMBOL)
            self.assertEqual([c['caller_id'] for c in impact['callers']], ['target.ts::caller#function'])
            target.write_bytes((GROUP + 'adapt = other;\n' + CALLER).encode())
            impact = self.both(server, 'find_call_impact', SYMBOL, symbol_id=SYMBOL)
            self.assertEqual((impact['coverage'], impact['callers']), ('partial', []))

    def test_no_unique_owner(self):
        scopes = ''.join(f'function {name}() {{ {BODY} return adapt(42); }}\n'
                         for name in ('left', 'right'))
        with Stdio(self.binary, self.left) as server:
            for source in (scopes, GROUP + 'export ' + BODY, GROUP.replace(BODY, SIGNATURES[0]),
                           GROUP.replace('export ' + BODY, BODY),
                           GROUP.replace('export ' + BODY, 'export default ' + BODY),
                           GROUP.replace('export ' + BODY, 'const gap = 1; export ' + BODY)):
                with self.subTest(source=source):
                    (self.left / 'target.ts').write_bytes(source.encode())
                    self.assertEqual(self.declaration(server)['status'], 'ambiguous')
                    failed = subprocess.run(
                        [self.binary, 'find-references', 'target.ts', 'adapt', '--root', self.left],
                        capture_output=True, timeout=15)
                    self.assertEqual(failed.returncode, 2)
                    self.assertIn(b'selected function', failed.stderr)
                    with self.assertRaisesRegex(ValueError, 'selected function'):
                        server.call('find_references', dict(repo=str(self.left), symbol_id=SYMBOL))
                    impact = self.both(server, 'find_call_impact', SYMBOL, symbol_id=SYMBOL)
                    self.assertEqual((impact['coverage'], impact['callers']), ('partial', []))
