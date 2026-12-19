"""Original Rust fixtures exercise production CLI and persistent MCP adapters."""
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
          'pub fn launch() {}\r\n'
          'pub struct First<T> { value: T }\r\n'
          'impl<T> First<T> {\r\n'
          '    pub fn render(&self) -> u8 { 1 }\r\n'
          '}\r\n'
          'struct Second;\r\n'
          'impl Second {\r\n'
          '    pub fn render(&self) -> u8 { 2 }\r\n'
          '}\r\n'
          'enum Choice { Yes, No }\r\n'
          'fn outer() { fn local() {} }\r\n'
          'trait Trait { fn render(&self) -> u8; }\r\n'
          'impl Trait for Second { fn render(&self) -> u8 { 3 } }\r\n'
          'mod hidden { fn nested() {} struct Hidden; }\r\n'
          'macro_rules! make { () => { fn generated() {} }; }\r\n'
          'make!();\r\n').encode()


class RustDeclarations(unittest.TestCase):
    binary = BINARY
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "checkout"
        self.root.mkdir()
        (self.root / '.git').mkdir()
        (self.root / 'sample.rs').write_bytes(SOURCE)
        self.env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(self.root.parent / 'cache'),
                        ASTROGRAPH_NO_CACHE='0')

    def cli(self, *args):
        run = subprocess.run([self.binary, *args, '--root', self.root], env=self.env,
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_four_scoped_declarations(self):
        lines = [
            '// café 梨 🎛', 'struct Tray;', 'trait Weight { fn mass(&self) -> u8; }',
            'impl Weight for Tray { fn mass(&self) -> u8 { 1 } }',
            'impl Tray {', '    // ast-grep-ignore', '    pub fn mass(&self) -> u8 { 2 }', '}',
            'fn pack() { fn mass() -> u8 { 3 } }',
        ]
        data = '\r\n'.join(lines).encode()
        path = self.root / 'sample.rs'
        path.write_bytes(data)
        expected = [('Weight', 3, b'fn mass(&self) -> u8;'),
                    ('Weight for Tray', 4, b'fn mass(&self) -> u8 { 1 }'),
                    ('Tray', 7, b'pub fn mass(&self) -> u8 { 2 }'),
                    ('pack', 9, b'fn mass() -> u8 { 3 }')]
        self.env['ASTROGRAPH_NO_CACHE'] = '1'
        result = self.cli('find-declaration', 'sample.rs', 'mass')
        self.assertEqual(result['status'], 'ambiguous', result)
        for hit, (parent, line, excerpt) in zip(result['hits'], expected, strict=True):
            start = data.index(excerpt)
            self.assertEqual((hit['parent'], hit['start_line'], hit['end_line'],
                              hit['start_byte'], hit['end_byte'], hit['excerpt'].encode()),
                             (parent, line, line, start, start + len(excerpt), excerpt))
        self.env['ASTROGRAPH_NO_CACHE'] = '0'
        self.assertEqual(self.cli('prepare-index')['written'], 1)
        self.assertEqual(self.cli('prepare-index')['reused'], 1)
        with Stdio(self.binary, self.root, self.env) as server:
            args = dict(path='sample.rs', name='mass')
            self.assertEqual(server.call('find_declaration', args), result)
            selected = server.lookup('mass')
            for row, (_, _, excerpt) in zip(selected, expected, strict=True):
                self.assertEqual(server.read(row.handle).excerpt, excerpt)
            stat = path.stat()
            path.write_bytes('\r\n'.join(lines[:3] + lines[4:8] + [lines[3], lines[8]]).encode())
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            for row in selected:
                stale = server.call('read_selected', dict(handle=row.handle))
                self.assertEqual(stale['status'], 'stale')
                self.assertNotIn('excerpt', stale)
            current = server.call('find_declaration', args)
            self.assertEqual([hit['parent'] for hit in current['hits']],
                             ['Weight', 'Tray', 'Weight for Tray', 'pack'])
            for row, index in zip(server.lookup('mass'), [0, 2, 1, 3], strict=True):
                self.assertEqual(server.read(row.handle).excerpt, expected[index][2])

    def test_exhausted_walk_on_miss(self):
        (self.root / 'sample.rs').write_bytes(b';\n' * 100_001)
        result = self.cli('search', 'missing', '--mode', 'declarations')
        self.assertEqual(result['source_coverage'], 'partial')
        self.assertEqual(self.cli('prepare-index')['unprepared'], 1)

    def test_outline_and_exact_bytes(self):
        outline = self.cli('outline-file', 'sample.rs')
        self.assertEqual(outline['status'], 'resolved', outline)
        rows = outline['entries']
        self.assertEqual([(r['name'], r['kind'], r['parent']) for r in rows], [
            ('launch', 'function', None), ('First', 'struct', None),
            ('render', 'method', 'First'), ('Second', 'struct', None),
            ('render', 'method', 'Second'), ('Choice', 'enum', None),
            ('outer', 'function', None), ('local', 'function', 'outer'),
            ('render', 'method', 'Trait'), ('render', 'method', 'Trait for Second')])
        lines = SOURCE.splitlines(keepends=True)
        labelled_lines = [(1, 2), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (11, 12)]
        for row, (first, last) in zip(rows[:7], labelled_lines, strict=True):
            snippet = b''.join(lines[first:last]).strip()
            start = SOURCE.index(snippet)
            self.assertEqual((row['start_byte'], row['end_byte']), (start, start + len(snippet)))
            self.assertEqual((row['start_line'], row['end_line']), (first + 1, last))
        expected = [b'pub fn render(&self) -> u8 { 1 }', b'pub fn render(&self) -> u8 { 2 }',
                    b'fn render(&self) -> u8;', b'fn render(&self) -> u8 { 3 }']
        lookup = self.cli('find-declaration', 'sample.rs', 'render')
        self.assertEqual(lookup['status'], 'ambiguous')
        for row, snippet in zip(lookup['hits'], expected, strict=True):
            start = SOURCE.index(snippet)
            self.assertEqual((row['start_byte'], row['end_byte']), (start, start + len(snippet)))
            self.assertEqual(row['excerpt'].encode(), snippet)
            self.assertEqual(row['start_line'], 1 + SOURCE[:start].count(b'\n'))
            self.assertEqual(row['end_line'], row['start_line'])
        self.assertEqual([r['parent'] for r in lookup['hits']], ['First', 'Second', 'Trait', 'Trait for Second'])
        self.assertEqual(self.cli('outline-directory', '.')['entries'], rows)
        for mode, query in [('declarations', 'render'), ('symbols', 'rend')]:
            hits = self.cli('search', query, '--mode', mode)['hits']
            self.assertEqual([r['excerpt'].encode() for r in hits], expected)
        self.assertEqual(self.cli('read-source', 'sample.rs', '5', '5')['excerpt'].encode(),
                         SOURCE.splitlines(keepends=True)[4])
        with Stdio(self.binary, self.root, self.env) as server:
            routes = [
                ('outline_directory', dict(path='.'), ['outline-directory', '.']),
                ('find_declaration', dict(path='sample.rs', name='render'),
                 ['find-declaration', 'sample.rs', 'render']),
                ('read_source', dict(path='sample.rs', start_line=5, end_line=5),
                 ['read-source', 'sample.rs', '5', '5']),
            ]
            for tool, args, command in routes:
                self.assertEqual(server.call(tool, args), self.cli(*command))
            for mode, query in [('declarations', 'render'), ('symbols', 'rend')]:
                self.assertEqual(server.result('search_code', dict(query=query, mode=mode))['structuredContent'],
                                 self.cli('search', query, '--mode', mode))


    def test_live_selection_preparation_and_edit(self):
        with Stdio(self.binary, self.root, dict(self.env, ASTROGRAPH_NO_CACHE='1')) as uncached:
            scanned = uncached.result('search_code', dict(query='render', mode='declarations'))['structuredContent']
            ranked = uncached.result('search_code', dict(query='rend', mode='symbols'))['structuredContent']
        cold_env = dict(self.env, ASTROGRAPH_CACHE_DIR=str(self.root.parent / 'cold-cache'))
        with Stdio(self.binary, self.root, cold_env) as server:
            cold = server.result('search_code', dict(query='render', mode='declarations'))['structuredContent']
            self.assertEqual(len(cold['hits']), 4, cold)
            self.assertEqual(cold, scanned)
            self.assertEqual(server.result('search_code', dict(query='rend', mode='symbols'))['structuredContent'], ranked)
        # Cold search warms its cache asynchronously. Prepare an independent
        # cache before opening its persistent MCP server, with no competing writer.
        self.assertFalse(Path(self.env['ASTROGRAPH_CACHE_DIR']).exists())
        prepared = self.cli('prepare-index')
        self.assertEqual(prepared['status'], 'complete', prepared)
        self.assertEqual(prepared['written'] + prepared['reused'], 1)
        self.assertEqual(self.cli('prepare-index')['reused'], 1)
        with Stdio(self.binary, self.root, self.env) as server:
            self.assertEqual(server.result('search_code', dict(query='render', mode='declarations'))['structuredContent'], cold)
            self.assertEqual(server.call('outline_file', dict(path='sample.rs')),
                             self.cli('outline-file', 'sample.rs'))
            self.assertEqual(server.result('search_code', dict(query='rend', mode='symbols'))['structuredContent'], ranked)
            selected = server.lookup('render')
            self.assertEqual(len(selected), 4)
            for row in selected:
                self.assertEqual(server.read(row.handle).excerpt, SOURCE[row.start_byte:row.end_byte])
            edited = SOURCE.replace(b'{ 1 }', b'{ 9 }')
            (self.root / 'sample.rs').write_bytes(edited)
            for selection in selected:
                stale = server.call('read_selected', dict(handle=selection.handle))
                self.assertEqual(stale['status'], 'stale')
                self.assertNotIn('excerpt', stale)
            current = server.lookup('render')
            self.assertEqual(server.read(current[0].handle).excerpt,
                             b'pub fn render(&self) -> u8 { 9 }')

    def test_pinned_astrograph_inherent_method(self):
        # src/declarations/engine.rs:1-33 at 5ec848e1bee73a205ab074765bd9ffbadf8130a5.
        # Keep the original bytes available in shallow checkouts.
        data = b"""//! Request-local, rule-driven traversal. Only explicitly opened scopes are visited.
use std::ops::Range;
use tree_sitter::{Language, Node};

use super::Declaration;

pub(super) struct Symbol {
    pub name: Range<usize>,
    pub span: Range<usize>,
    pub parent: Option<Range<usize>>,
    pub kind: &'static str,
}

impl Symbol {
    pub fn checked(self, source: &str) -> Option<Self> {
        let valid = |range: &Range<usize>| !range.is_empty() && source.get(range.clone()).is_some();
        (valid(&self.name)
            && valid(&self.span)
            && self.span.start <= self.name.start
            && self.name.end <= self.span.end
            && self.parent.as_ref().is_none_or(valid))
        .then_some(self)
    }

    pub fn declaration(self, lines: &[usize]) -> Declaration {
        Declaration {
            first_line: lines.partition_point(|&offset| offset <= self.span.start),
            name: self.name,
            span: self.span,
            parent: self.parent,
        }
    }
}
"""
        (self.root / 'sample.rs').write_bytes(data)
        # Independently labelled Symbol::checked: lines 15..23 of the pinned file.
        expected = b''.join(data.splitlines(keepends=True)[14:23]).strip()
        start = data.index(b'pub fn checked(self, source: &str) -> Option<Self> {')
        found = self.cli('find-declaration', 'sample.rs', 'checked')
        self.assertEqual(found['status'], 'resolved', found)
        hit, = found['hits']
        self.assertEqual((hit['parent'], hit['start_line'], hit['end_line']), ('Symbol', 15, 23))
        self.assertEqual((hit['start_byte'], hit['end_byte']), (start, start + len(expected)))
        self.assertEqual(hit['excerpt'].encode(), expected)
        with Stdio(self.binary, self.root, self.env) as server:
            self.assertEqual(server.call('find_declaration', dict(path='sample.rs', name='checked')), found)
            row, = server.lookup('checked')
            self.assertEqual(server.read(row.handle).excerpt, expected)


    def test_invalid_empty_unsupported_and_bounds(self):
        (self.root / 'sample.rs').write_text('fn broken( {', encoding='utf-8')
        value = self.cli('outline-file', 'sample.rs')
        self.assertEqual((value['status'], value['source_coverage']), ('invalid', 'partial'))
        self.assertEqual(self.cli('find-declaration', 'sample.rs', 'missing')['status'], 'unresolved')
        self.assertEqual(self.cli('search', 'missing', '--mode', 'declarations')['source_coverage'], 'partial')
        with Stdio(self.binary, self.root, self.env) as server:
            self.assertEqual(server.call('outline_file', dict(path='sample.rs')), value)
            missing = server.call('find_declaration', dict(path='sample.rs', name='missing'))
            self.assertEqual((missing['status'], missing['source_coverage']), ('unresolved', 'partial'))
            self.assertNotIn('excerpt', json.dumps(missing))
        prepared = self.cli('prepare-index')
        self.assertEqual((prepared['status'], prepared['unprepared']), ('partial', 1))
        (self.root / 'neighbor.rs').write_bytes(b'fn neighbor() {}')
        directory = self.cli('outline-directory', '.')
        self.assertEqual(directory['source_coverage'], 'partial')
        self.assertEqual([row['name'] for row in directory['entries']], ['neighbor'])
        (self.root / 'neighbor.rs').unlink()

        (self.root / 'sample.rs').write_bytes(b'// empty\n')
        value = self.cli('outline-file', 'sample.rs')
        self.assertEqual((value['status'], value['entry_count']), ('resolved', 0))
        for suffix in ('go', 'swift'):
            (self.root / f'control.{suffix}').write_text('fn control() {}')
            self.assertEqual(self.cli('outline-file', f'control.{suffix}')['status'], 'unsupported')
        (self.root / 'sample.rs').write_bytes(SOURCE)
        bounded = self.cli('outline-file', 'sample.rs', '--limit', '1')
        self.assertTrue(bounded['entries_omitted'])
        self.assertEqual(bounded['source_coverage'], 'partial')
        self.assertEqual(bounded['entries'][0]['name'], 'launch')
        for mode, query in [('declarations', 'render'), ('symbols', 'rend')]:
            value = self.cli('search', query, '--mode', mode, '--limit', '1')
            self.assertEqual(len(value['hits']), 1)
            self.assertEqual(value['hits'][0]['parent'], 'First')
            self.assertEqual(value['match_count'], 4)
            self.assertTrue(value['hits_omitted'])

        with Stdio(self.binary, self.root, self.env) as server:
            bounded = server.call('outline_file', dict(path='sample.rs', limit=1))
            self.assertEqual((bounded['source_coverage'], bounded['entries_omitted']), ('partial', True))
            for mode, query in [('declarations', 'render'), ('symbols', 'rend')]:
                value = server.result('search_code', dict(query=query, mode=mode, limit=1))['structuredContent']
                self.assertEqual((value['match_count'], len(value['hits']), value['hits_omitted']), (4, 1, True))
                self.assertEqual(value['hits'][0]['parent'], 'First')
            bounded = server.call('outline_file', dict(path='sample.rs', max_result_bytes=512))
            self.assertTrue(bounded['entries_omitted'])
            self.assertEqual(bounded['source_coverage'], 'partial')
        bounded = self.cli('outline-file', 'sample.rs', '--max-result-bytes', '512')
        self.assertTrue(bounded['entries_omitted'])
        self.assertEqual(bounded['source_coverage'], 'partial')



if __name__ == '__main__':
    unittest.main()
