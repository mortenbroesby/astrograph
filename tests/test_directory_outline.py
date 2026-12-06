"""Directory navigation through the real CLI and MCP adapters."""
import json
import subprocess
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_file_outline as fixture
from test_file_outline import endpoint, encoded, Stdio


class DirectoryOutlineTests(unittest.TestCase):
    binary = fixture.FileOutlineTests.binary
    setUpClass = classmethod(fixture.FileOutlineTests.setUpClass.__func__)
    setUp = fixture.FileOutlineTests.setUp
    def cli(self, path, root=None, **args):
        command = [self.binary, 'outline-directory', path, '--root', root or self.left]
        for key, value in args.items():
            command += ['--' + key.replace('_', '-'), str(value)]
        raw = subprocess.check_output(command, timeout=15)
        if 'max_result_bytes' in args:
            self.assertLessEqual(len(raw.rstrip(b'\n')), args['max_result_bytes'])
        return json.loads(raw)

    # Reuse checkout and adapter helpers without rerunning the file-only suite.
    def test_directory_navigation(self):
        fixtures = {
            'browse/a.ts': ('// 梨\r\n'.encode() + b'class Alpha { same() { return 1; } }\r\n',
                            [('Alpha', 'class', None, b'class Alpha { same() { return 1; } }'),
                             ('same', 'method', 'Alpha', b'same() { return 1; }')]),
            'browse/nested/b.py': ('# café\r\n'.encode() + b'class Beta:\r\n    def same(self): return 2\r\n',
                                   [('Beta', 'class', None, b'class Beta:\r\n    def same(self): return 2'),
                                    ('same', 'method', 'Beta', b'def same(self): return 2')]),
        }
        for root, paths in ((self.left, reversed(fixtures)), (self.right, fixtures)):
            for path in paths:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes(fixtures[path][0])
            (root / 'outside.ts').write_bytes(b'function same() { return 99; }')
        with Stdio(self.binary, self.left) as server, Stdio(self.binary, self.right) as peer:
            def check(server, root):
                value = server.call('outline_directory', dict(path='browse'))
                self.assertEqual(value, self.cli('browse', root))
                self.assertEqual(value['status'], 'resolved')
                self.assertEqual((value['status'], value['source_coverage'], value['entry_count']),
                                 ('resolved', 'complete', 4))
                expected = [(path, label) for path, (_, labels) in sorted(fixtures.items()) for label in labels]
                for row, (path, label) in zip(value['entries'], expected, strict=True):
                    data = (root / path).read_bytes()
                    endpoint(row, data, path, *label)
                    opened = server.call('read_source', dict(path=path, start_line=row['start_line'], end_line=row['end_line']))
                    direct = json.loads(subprocess.check_output([self.binary, 'read-source', path,
                        str(row['start_line']), str(row['end_line']), '--root', root], timeout=15))
                    self.assertEqual(direct, opened)
                    lines = data.splitlines(keepends=True)
                    snippet = b''.join(lines[row['start_line']-1:row['end_line']])
                    self.assertEqual(opened['excerpt'].encode(), snippet)
                    self.assertEqual(opened['start_byte'], sum(map(len, lines[:row['start_line']-1])))
                    self.assertEqual(opened['end_byte'], opened['start_byte'] + len(snippet))
                return value
            before = check(server, self.left)
            self.assertEqual(server.call('outline_file', dict(path='browse'))['status'], 'unsupported')
            self.assertEqual(self.cli('browse/a.ts')['status'], 'unavailable')
            self.assertEqual(check(peer, self.right), before)
            for root_path in ('.', './'):
                root = server.call('outline_directory', dict(path=root_path))
                self.assertEqual(root, self.cli(root_path))
                self.assertEqual(root['entry_count'], 5)
            row = before['entries'][1]
            with self.assertRaises(AssertionError):
                endpoint(row, (self.left / 'outside.ts').read_bytes(), 'outside.ts', 'same', 'function', None,
                         b'function same() { return 99; }')
            path = 'browse/a.ts'
            data, labels = fixtures[path]
            fixtures[path] = (b'// shift\r\n' + data, labels)
            (self.left / path).write_bytes(fixtures[path][0])
            self.assertNotEqual(check(server, self.left), before)
            fixtures[path] = (data, labels)
            self.assertEqual(check(peer, self.right), before)

    def test_directory_bounds_and_eligibility(self):
        directory = self.left / 'browse'
        directory.mkdir()
        for i in reversed(range(33)):
            (directory / f'{i:02}.ts').write_text(f'function pear{i}() {{}}\n')
        with Stdio(self.binary, self.left) as server:
            value = self.cli('browse')
            self.assertEqual(value, server.call('outline_directory', dict(path='browse')))
            self.assertEqual([r['name'] for r in value['entries']], [f'pear{i}' for i in range(32)])
            self.assertEqual(value['source_coverage'], 'partial')
            self.assertTrue(value['entries_omitted'])
            self.assertNotIn('entry_count', value)  # Unknown across unparsed files.
            (directory / '32.ts').unlink()
            self.assertEqual(self.cli('browse')['source_coverage'], 'complete')
            for i, data in enumerate((b'\xff', b'function (', b' ' * (512 * 1024 + 1))):
                path = directory / '00.ts'
                path.write_bytes(data)
                self.assertEqual(self.cli('browse')['source_coverage'], 'partial', i)
                self.assertEqual(len(self.cli('browse')['entries']), 31)
                self.assertEqual(self.cli('browse'), server.call('outline_directory', dict(path='browse')))
            (directory / '00.ts').write_text('function pear0() {}\n')
            (directory / 'ignored.ts').write_text('function secret() {}')
            (directory / '.ignore').write_text('ignored.ts\n')
            (self.left / '.rgignore').write_text('hidden/\n')
            (self.left / 'hidden').mkdir()
            (self.left / 'hidden/secret.py').write_text('def secret(): pass')
            (directory / 'escape.ts').symlink_to(self.right / 'outside.ts')
            (self.left / 'linked').symlink_to(self.right, target_is_directory=True)
            for path in ('../right', str(self.right), 'linked', 'browse/../browse', 'hidden'):
                result = self.cli(path)
                self.assertEqual(result['status'], 'unavailable', path)
                self.assertEqual(result['entries'], [])
                self.assertEqual(result, server.call('outline_directory', dict(path=path)))
            self.assertEqual(self.cli('browse')['source_coverage'], 'complete')  # symlinks are ineligible
            (directory / 'escape.ts').unlink()
            full = self.cli('browse')
            self.assertEqual(full['source_coverage'], 'complete')
            for mcp in (False, True):
                def call(**kw):
                    return server.result('outline_directory', dict(path='browse', **kw)) if mcp else self.cli('browse', **kw)
                for budget in (320, encoded(call()), encoded(call()) - 1):
                    wire = call(max_result_bytes=budget, limit=1000)
                    self.assertLessEqual(encoded(wire), budget)
                    result = json.loads(wire['content'][0]['text']) if mcp else wire
                    self.assertEqual(result['entries'], full['entries'][:len(result['entries'])])
                self.assertEqual((json.loads(call(limit=2)['content'][0]['text']) if mcp else call(limit=2))['entries'], full['entries'][:2])

    def test_directory_row_prefix_and_encoded_budget(self):
        directory = self.left / 'browse'
        directory.mkdir()
        for path in ('a "梨".ts', 'a/z.py', 'a.ts'):
            source = directory / path
            source.parent.mkdir(parents=True, exist_ok=True)
            if path.endswith('py'):
                source.write_text(''.join(f'def pear{i}(): pass\n' for i in range(600)))
            else:
                source.write_text(''.join(f'function pear{i}() {{}}\n' for i in range(600)))
        expected = [(path, f'pear{i}') for path in sorted(
            ('browse/a "梨".ts', 'browse/a/z.py', 'browse/a.ts')) for i in range(600)]
        with Stdio(self.binary, self.left) as server:
            for mcp in (False, True):
                for budget in (320, 16384, 65536, 100000):
                    for limit in (1, 100, 1000):
                        args = dict(path='browse', limit=limit, max_result_bytes=budget)
                        wire = server.result('outline_directory', args) if mcp else self.cli(
                            'browse', limit=limit, max_result_bytes=budget)
                        result = json.loads(wire['content'][0]['text']) if mcp else wire
                        rows = result['entries']
                        self.assertLessEqual(encoded(wire), min(budget, 65536))
                        self.assertLessEqual(len(rows), limit)
                        self.assertEqual([(r['path'], r['name']) for r in rows], expected[:len(rows)])
                        self.assertEqual(result['entry_count'], 1800)
                        self.assertEqual(result['source_coverage'], 'partial')
                        self.assertTrue(result['entries_omitted'])
                        if budget > 320:
                            self.assertTrue(rows)  # Keep the prefix even if one file truncates.

    def test_directory_uninspectable_source_and_recovery(self):
        import os
        directory = self.left / 'browse'
        directory.mkdir()
        (directory / 'a.ts').write_text('function visible() {}')
        bad = directory / 'b.py'
        bad.write_text('def hidden(): pass')
        bad.chmod(0)
        try:
            if os.access(bad, os.R_OK):
                self.skipTest('current user can read permission-denied fixture')
            with Stdio(self.binary, self.left) as server:
                value = server.call('outline_directory', dict(path='browse'))
                self.assertEqual(value, self.cli('browse'))
                self.assertEqual([r['name'] for r in value['entries']], ['visible'])
                self.assertEqual(value['source_coverage'], 'partial')
                bad.chmod(0o600)
                self.assertEqual(server.call('outline_directory', dict(path='browse'))['source_coverage'], 'complete')
        finally:
            bad.chmod(0o600)
        # Supported sources with non-UTF-8 paths must report partial, never panic
        # while serializing a row. Some volumes refuse this filename entirely.
        try:
            raw_path = os.fsencode(directory) + b'/bad-\xff.ts'
            with open(raw_path, 'wb') as stream:
                stream.write(b'function undecodable() {}')
        except OSError:
            return
        value = self.cli('browse')
        self.assertEqual(value['source_coverage'], 'partial')
        self.assertEqual([r['name'] for r in value['entries']], ['visible', 'hidden'])

    def test_directory_traversal_bound(self):
        directory = self.left / 'browse'
        directory.mkdir()
        for i in range(4097):
            (directory / f'{i:04}.txt').touch()
        (directory / 'zz.ts').write_text('function unseen() {}')
        value = self.cli('browse')
        self.assertEqual(value['status'], 'resolved')
        self.assertEqual(value['entries'], [])
        self.assertEqual(value['source_coverage'], 'partial')
        self.assertTrue(value['entries_omitted'])


if __name__ == '__main__':
    unittest.main()
