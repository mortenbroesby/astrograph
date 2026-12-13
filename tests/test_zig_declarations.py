"""Original Zig fixtures exercise production CLI and persistent MCP adapters."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
from selected_stdio import Stdio

BINARY = Path(os.environ.get('ASTROGRAPH_BINARY', 'target/debug/astrograph')).resolve()
SOURCE = ('// café 梨 🎛\r\n'
          'pub fn launch() void {}\r\n'
          'pub const First = struct {\r\n'
          '    pub fn render() u8 { return 1; }\r\n'
          '    const Hidden = struct { fn hidden() void {} };\r\n'
          '};\r\n'
          'const Second = union(enum) {\r\n'
          '    item: u8,\r\n'
          '    pub fn render() u8 { return 2; }\r\n'
          '};\r\n'
          'const Choice = enum { yes, no, fn choose() void {} };\r\n'
          'const unrelated = 4;\r\n'
          'fn outer() void { const Local = struct { fn local() void {} }; }\r\n'
          'test "excluded" { const Test = struct { fn testing() void {} }; }\r\n').encode()


class ZigDeclarations(unittest.TestCase):
    binary = BINARY
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "checkout"
        self.root.mkdir()
        (self.root / '.git').mkdir()
        (self.root / 'sample.zig').write_bytes(SOURCE)
        self.env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(self.root.parent / 'cache'),
                        ASTROGRAPH_NO_CACHE='0')

    def cli(self, *args):
        run = subprocess.run([self.binary, *args, '--root', self.root], env=self.env,
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_outline_and_exact_bytes(self):
        outline = self.cli('outline-file', 'sample.zig')
        self.assertEqual(outline['status'], 'resolved', outline)
        rows = outline['entries']
        self.assertEqual([(r['name'], r['kind'], r['parent']) for r in rows], [
            ('launch', 'function', None), ('First', 'struct', None),
            ('render', 'method', 'First'), ('Second', 'union', None),
            ('render', 'method', 'Second'), ('Choice', 'enum', None),
            ('choose', 'method', 'Choice'), ('outer', 'function', None)])
        lines = SOURCE.splitlines(keepends=True)
        labelled_lines = [(1, 2), (2, 6), (3, 4), (6, 10), (8, 9), (10, 11), (10, 11), (12, 13)]
        for row, (first, last) in zip(rows, labelled_lines, strict=True):
            if row['name'] == 'choose':
                snippet = b'fn choose() void {}'
            else:
                snippet = b''.join(lines[first:last]).strip()
            start = SOURCE.index(snippet)
            self.assertEqual((row['start_byte'], row['end_byte']), (start, start + len(snippet)))
            self.assertEqual((row['start_line'], row['end_line']), (first + 1, last))
        expected = [b'pub fn render() u8 { return 1; }', b'pub fn render() u8 { return 2; }']
        lookup = self.cli('find-declaration', 'sample.zig', 'render')
        self.assertEqual(lookup['status'], 'ambiguous')
        for row, snippet in zip(lookup['hits'], expected, strict=True):
            start = SOURCE.index(snippet)
            self.assertEqual((row['start_byte'], row['end_byte']), (start, start + len(snippet)))
            self.assertEqual(row['excerpt'].encode(), snippet)
            self.assertEqual(row['start_line'], 1 + SOURCE[:start].count(b'\n'))
            self.assertEqual(row['end_line'], row['start_line'])
        self.assertEqual([r['parent'] for r in lookup['hits']], ['First', 'Second'])
        self.assertEqual(self.cli('outline-directory', '.')['entries'], rows)
        for mode, query in [('declarations', 'render'), ('symbols', 'rend')]:
            hits = self.cli('search', query, '--mode', mode)['hits']
            self.assertEqual([r['excerpt'].encode() for r in hits], expected)
        self.assertEqual(self.cli('read-source', 'sample.zig', '4', '4')['excerpt'].encode(),
                         SOURCE.splitlines(keepends=True)[3])
        with Stdio(self.binary, self.root, self.env) as server:
            routes = [
                ('outline_directory', dict(path='.'), ['outline-directory', '.']),
                ('find_declaration', dict(path='sample.zig', name='render'),
                 ['find-declaration', 'sample.zig', 'render']),
                ('read_source', dict(path='sample.zig', start_line=4, end_line=4),
                 ['read-source', 'sample.zig', '4', '4']),
            ]
            for tool, args, command in routes:
                self.assertEqual(server.call(tool, args), self.cli(*command))
            for mode, query in [('declarations', 'render'), ('symbols', 'rend')]:
                self.assertEqual(server.result('search_code', dict(query=query, mode=mode))['structuredContent'],
                                 self.cli('search', query, '--mode', mode))


    def test_live_selection_preparation_and_edit(self):
        with Stdio(self.binary, self.root, dict(self.env, ASTROGRAPH_NO_CACHE='1')) as uncached:
            scanned = uncached.result('search_code', dict(query='render', mode='declarations'))['structuredContent']
        cold_env = dict(self.env, ASTROGRAPH_CACHE_DIR=str(self.root.parent / 'cold-cache'))
        with Stdio(self.binary, self.root, cold_env) as server:
            cold = server.result('search_code', dict(query='render', mode='declarations'))['structuredContent']
            self.assertEqual(len(cold['hits']), 2, cold)
            self.assertEqual(cold, scanned)
        # Cold search warms its cache asynchronously. Prepare an independent
        # cache before opening its persistent MCP server, with no competing writer.
        self.assertFalse(Path(self.env['ASTROGRAPH_CACHE_DIR']).exists())
        prepared = self.cli('prepare-index')
        self.assertEqual(prepared['status'], 'complete', prepared)
        self.assertEqual(prepared['written'] + prepared['reused'], 1)
        with Stdio(self.binary, self.root, self.env) as server:
            self.assertEqual(server.result('search_code', dict(query='render', mode='declarations'))['structuredContent'], cold)
            self.assertEqual(server.call('outline_file', dict(path='sample.zig')),
                             self.cli('outline-file', 'sample.zig'))
            selected = server.lookup('render')
            self.assertEqual(len(selected), 2)
            for row in selected:
                self.assertEqual(server.read(row.handle).excerpt, SOURCE[row.start_byte:row.end_byte])
            edited = SOURCE.replace(b'return 1', b'return 9')
            (self.root / 'sample.zig').write_bytes(edited)
            for selection in selected:
                stale = server.call('read_selected', dict(handle=selection.handle))
                self.assertEqual(stale['status'], 'stale')
                self.assertNotIn('excerpt', stale)
            current = server.lookup('render')
            self.assertEqual(server.read(current[0].handle).excerpt,
                             b'pub fn render() u8 { return 9; }')

    def test_invalid_empty_unsupported_and_bounds(self):
        (self.root / 'sample.zig').write_text('fn broken( {', encoding='utf-8')
        value = self.cli('outline-file', 'sample.zig')
        self.assertEqual((value['status'], value['source_coverage']), ('invalid', 'partial'))
        self.assertEqual(self.cli('find-declaration', 'sample.zig', 'missing')['status'], 'unresolved')
        self.assertEqual(self.cli('search', 'missing', '--mode', 'declarations')['source_coverage'], 'partial')
        self.assertEqual(self.cli('search', 'missing', '--mode', 'declarations')['source_coverage'], 'partial')
        prepared = self.cli('prepare-index')
        self.assertEqual((prepared['status'], prepared['unprepared']), ('partial', 1))
        (self.root / 'neighbor.zig').write_bytes(b'fn neighbor() void {}')
        directory = self.cli('outline-directory', '.')
        self.assertEqual(directory['source_coverage'], 'partial')
        self.assertEqual([row['name'] for row in directory['entries']], ['neighbor'])
        (self.root / 'neighbor.zig').unlink()

        (self.root / 'sample.zig').write_bytes(b'// empty\n')
        value = self.cli('outline-file', 'sample.zig')
        self.assertEqual((value['status'], value['entry_count']), ('resolved', 0))
        for suffix in ('go', 'swift'):
            (self.root / f'control.{suffix}').write_text('fn control() {}')
            self.assertEqual(self.cli('outline-file', f'control.{suffix}')['status'], 'unsupported')
        (self.root / 'sample.zig').write_bytes(SOURCE)
        bounded = self.cli('outline-file', 'sample.zig', '--limit', '1')
        self.assertTrue(bounded['entries_omitted'])
        self.assertEqual(bounded['source_coverage'], 'partial')
        self.assertEqual(bounded['entries'][0]['name'], 'launch')
        for mode, query in [('declarations', 'render'), ('symbols', 'rend')]:
            value = self.cli('search', query, '--mode', mode, '--limit', '1')
            self.assertEqual(len(value['hits']), 1)
            self.assertEqual(value['hits'][0]['parent'], 'First')
            self.assertEqual(value['match_count'], 2)
            self.assertTrue(value['hits_omitted'])



if __name__ == '__main__':
    unittest.main()
