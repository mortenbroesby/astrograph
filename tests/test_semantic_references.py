"""Original reference labels; optional pinned Express replay uses local MIT source.

Express: expressjs/express 1faf228935aa0a13111f92c28ee795be64ce3f0f,
lib/application.js blob ebb30b51b3d6e84d33288251d11ab92d8462c181.
No upstream source is redistributed by this test.
"""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import test_file_outline as outline
from test_file_outline import encoded
from test_codex_launcher import check_endpoint
from selected_stdio import Stdio


class SemanticReferencesTests(unittest.TestCase):
    binary = outline.FileOutlineTests.binary
    setUpClass = classmethod(outline.FileOutlineTests.setUpClass.__func__)
    setUp = outline.FileOutlineTests.setUp
    # Reuse only linked-checkout setup, not the outline test cases.
    def cli_refs(self, path='target.ts', name='chosen', root=None, **args):
        command = [self.binary, 'find-references', path, name, '--root', root or self.left]
        for key, value in args.items():
            command += ['--' + key.replace('_', '-'), str(value)]
        raw = subprocess.check_output(command, timeout=20)
        if 'max_result_bytes' in args:
            self.assertLessEqual(len(raw.rstrip(b'\n')), args['max_result_bytes'])
        return json.loads(raw)

    def fixture(self):
        # Labels fixed before implementation: chosen at target line 3 is local;
        # local at use lines 3 and 4 is imported; use line 5 is shadowed;
        # other.ts line 2 resolves to the wrong same-name destination.
        prefix = '// café 梨 🍐\r\n'.encode()
        for root in (self.left, self.right):
            (root / 'target.ts').write_bytes(prefix + b'export function chosen() { return 7; }\r\nconst alias = chosen;\r\nalias();\r\n')
            (root / 'peer.ts').write_bytes(prefix + b'export function chosen() { return 9; }\r\n')
            (root / 'use.ts').write_bytes(prefix + b"import { chosen as local } from './target';\r\nqueueMicrotask(local);\r\nconst value = local;\r\nfunction shadow(local: () => void) { local(); }\r\n")
            (root / 'other.ts').write_bytes(b"import { chosen } from './peer';\nqueueMicrotask(chosen);\n")

    def check_refs(self, server, root, imported=True):
        value = server.call('find_references', dict(repo=str(root), symbol_id='target.ts::chosen#function'))
        self.assertEqual(value, self.cli_refs(root=root))
        self.assertEqual(value['status'], 'resolved')
        check_endpoint(value['source'], root, 'target.ts', b'function chosen() { return 7; }')
        labels = [('target.ts', b'chosen', 'local', 3)]
        if imported:
            labels += [('use.ts', b'local', 'imported', 3), ('use.ts', b'local', 'imported', 4)]
        self.assertEqual(value['reference_count'], len(labels))
        for row, (path, token, kind, line) in zip(value['references'], labels, strict=True):
            data = (root / path).read_bytes()
            start = sum(map(len, data.splitlines(keepends=True)[:line - 1])) + data.splitlines()[line - 1].index(token)
            self.assertEqual(row['kind'], kind)
            self.assertEqual(row['site'], dict(path=path, start_byte=start, end_byte=start + len(token),
                             start_line=line, end_line=line, excerpt=token.decode()))
            if kind == 'imported':
                check_endpoint(row['import'], root, path, b"import { chosen as local } from './target';")
            opened = server.call('read_source', dict(path=path, start_line=line, end_line=line))
            cli = json.loads(subprocess.check_output([self.binary, 'read-source', path, str(line), str(line), '--root', root]))
            self.assertEqual(opened, cli)
            self.assertEqual(opened['excerpt'].encode(), data.splitlines(keepends=True)[line - 1])
        return value

    def test_reference_identity_retarget_and_current_worktrees(self):
        self.fixture()
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            value = self.check_refs(left, self.left)
            self.check_refs(right, self.right)
            path = self.left / 'use.ts'
            path.write_bytes(path.read_bytes().replace(b"'./target'", b"'./peer'"))
            self.check_refs(left, self.left, imported=False)
            self.check_refs(right, self.right)
            # Independently reject shifted coordinates and a plausible wrong identity.
            wrong = deepcopy(value)
            wrong['source']['start_byte'] += 1
            with self.assertRaises(AssertionError):
                check_endpoint(wrong['source'], self.right, 'target.ts', b'function chosen() { return 7; }')
            wrong['source'] = dict(value['source'], path='peer.ts')
            with self.assertRaises(AssertionError):
                check_endpoint(wrong['source'], self.right, 'target.ts', b'function chosen() { return 7; }')

    def test_equal_length_call_and_reference_transitions_in_linked_worktrees(self):
        write = b'chosen = replacement;'
        padding = b'/*' + b' ' * (len(write) - 4) + b'*/'
        source = (b"export function chosen() { return 'old'; }\n"
                  b"function replacement() { return 'new'; }\n"
                  + padding + b"\nexport function consumer() { return chosen(); }\n")
        entry = (b"import { chosen as selected } from './target';\n"
                 b"export function imported() { return selected(); }\n")
        for root in (self.left, self.right):
            (root / 'target.ts').write_bytes(source)
            (root / 'second.ts').write_bytes(b"export function chosen() { return 'second'; }\n")
            (root / 'entry.ts').write_bytes(entry)

        def edit(path, old, new):
            original = path.read_bytes()
            updated = original.replace(old, new)
            self.assertNotEqual(updated, original)
            self.assertEqual(len(updated), len(original))
            state = path.stat()
            path.write_bytes(updated)
            os.utime(path, ns=(state.st_atime_ns, state.st_mtime_ns))

        def check(server, root, filename, sites, callers):
            args = dict(repo=str(root), symbol_id=f'{filename}::chosen#function')
            refs = server.call('find_references', args)
            self.assertEqual(self.cli_refs(filename, root=root), refs)
            self.assertEqual([
                (row['site']['path'], row['site']['start_line'], row['site']['excerpt'])
                for row in refs['references']
            ], sites)
            for row in refs['references']:
                site = row['site']
                self.assertEqual((root / site['path']).read_bytes()[site['start_byte']:site['end_byte']],
                                 site['excerpt'].encode())
            self.assertEqual(server.call('get_call_hierarchy', args)['direct_caller_count'], callers)

        original = [('entry.ts', 2, 'selected'), ('target.ts', 4, 'chosen')]
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for server, root in ((left, self.left), (right, self.right)):
                check(server, root, 'target.ts', original, 2)
                check(server, root, 'second.ts', [], 0)
            edit(self.right / 'entry.ts', b'./target', b'./second')
            check(right, self.right, 'target.ts', [original[1]], 1)
            check(right, self.right, 'second.ts', [original[0]], 1)
            check(left, self.left, 'target.ts', original, 2)
            check(left, self.left, 'second.ts', [], 0)

            edit(self.right / 'entry.ts', b'./second', b'./target')
            edit(self.right / 'target.ts', padding, write)
            check(right, self.right, 'target.ts',
                  [original[0], ('target.ts', 3, 'chosen'), original[1]], 0)
            check(left, self.left, 'target.ts', original, 2)

    def test_reference_budget_prefix_and_partial_scan(self):
        self.fixture()
        with Stdio(self.binary, self.left) as server:
            args = dict(repo=str(self.left), symbol_id='target.ts::chosen#function')
            full = server.call('find_references', args)
            for budget in (320, 600, 1200, 2000, 4000):
                result = server.result('find_references', args | dict(max_result_bytes=budget))
                self.assertLessEqual(encoded(result), budget)
                value = json.loads(result['content'][0]['text'])
                self.assertEqual(value['references'], full['references'][:len(value['references'])])
                cli = self.cli_refs(max_result_bytes=budget)
                self.assertEqual(cli['references'], full['references'][:len(cli['references'])])
                if len(value['references']) < len(full['references']):
                    self.assertEqual(value['coverage'], 'partial')
            (self.left / 'broken.ts').write_bytes(b'\xff')
            value = server.call('find_references', args)
            self.assertEqual(value['coverage'], 'partial')
            self.assertEqual(value['references'], full['references'])
            (self.left / 'broken.ts').unlink()
            self.assertEqual(server.call('find_references', args)['coverage'], 'supported_subset')

    def test_reference_validation_and_unsupported_resolution(self):
        self.fixture()
        with Stdio(self.binary, self.left) as server:
            args = dict(repo=str(self.left), symbol_id='target.ts::chosen#function')
            for invalid in (dict(symbol_id='../target.ts::chosen#function'),
                            dict(repo=str(self.right)), dict(symbol_id='target.ts::missing#function'),
                            dict(max_result_bytes=319), dict(max_result_bytes=True), dict(extra=True)):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    server.call('find_references', args | invalid)
            path = self.left / 'target.ts'
            original = path.read_bytes()
            path.write_bytes(original + b'chosen = () => 1;\n')
            written = server.call('find_references', args)
            self.assertEqual(self.cli_refs(), written)
            self.assertEqual(written['reference_count'], 4)
            self.assertEqual([(row['site']['path'], row['site']['start_line'])
                              for row in written['references']],
                             [('target.ts', 3), ('target.ts', 5), ('use.ts', 3), ('use.ts', 4)])
            path.write_bytes(original)
            use = self.left / 'use.ts'
            use.write_bytes(use.read_bytes().replace(b"'./target'", b"'./missing'"))
            value = server.call('find_references', args)
            self.assertEqual(value['coverage'], 'partial')
            self.assertEqual(value['unresolved_import_files'], ['use.ts'])
            self.assertEqual(value['reference_count'], 1)
            path.write_bytes(original + b'function chosen() {}\n')
            with self.assertRaises(ValueError):
                server.call('find_references', args)
        failed = subprocess.run([self.binary, 'find-references', '../target.ts', 'chosen',
                                 '--root', self.left], capture_output=True)
        self.assertEqual(failed.returncode, 2)
        self.assertEqual(failed.stdout, b'')
        self.assertIn(b'invalid', failed.stderr)

    def test_direct_named_import_calls_and_property_names(self):
        self.fixture()
        (self.left / 'direct.ts').write_bytes(b"import { chosen } from './target';\nchosen();\nconst value = { chosen };\nvalue.chosen();\n")
        with Stdio(self.binary, self.left) as server:
            value = server.call('find_references', dict(repo=str(self.left), symbol_id='target.ts::chosen#function'))
            self.assertEqual(value, self.cli_refs())
            self.assertEqual(value['reference_count'], 5)
            rows = value['references'][:2]
            self.assertEqual([(r['site']['path'], r['site']['start_line'], r['kind']) for r in rows],
                             [('direct.ts', 2, 'imported'), ('direct.ts', 3, 'imported')])
            for row in rows:
                self.assertEqual(row['site']['excerpt'], 'chosen')
                check_endpoint(row['import'], self.left, 'direct.ts', b"import { chosen } from './target';")
            self.assertEqual(server.call('get_call_hierarchy', dict(repo=str(self.left),
                             symbol_id='target.ts::chosen#function'))['direct_caller_count'], 0)

    def test_unrelated_bindings_do_not_consume_selected_reference_budget(self):
        (self.left / 'a-unrelated.ts').write_bytes(b'function other() {}\n' + b'void other;\n' * 16500)
        (self.left / 'z-selected.ts').write_bytes(b'export function n\\u0065eded() {}\nconst callback = needed;\n')
        (self.left / 'zz-importer.ts').write_bytes(
            b"import { needed as local } from './z-selected';\nconst callback = local;\n")
        with Stdio(self.binary, self.left) as server:
            for name in ('needed', r'n\u0065eded'):
                value = server.call('find_references', dict(
                    repo=str(self.left), symbol_id=f'z-selected.ts::{name}#function'))
                self.assertEqual(self.cli_refs('z-selected.ts', name), value)
                self.assertEqual(value['coverage'], 'supported_subset')
                self.assertEqual([(row['site']['path'], row['site']['excerpt'])
                                  for row in value['references']],
                                 [('z-selected.ts', 'needed'), ('zz-importer.ts', 'local')])

    def test_reference_large_result_is_a_complete_row_prefix(self):
        (self.left / 'target.ts').write_bytes(b'export function chosen() {}\n' + b'chosen;\n' * 1100)
        with Stdio(self.binary, self.left) as server:
            args = dict(repo=str(self.left), symbol_id='target.ts::chosen#function')
            full = server.call('find_references', args | dict(max_result_bytes=1048576))
            self.assertEqual(full['reference_count'], 1000)
            self.assertEqual(full['coverage'], 'partial')
            self.assertTrue(full['references_omitted'])
            expected = deepcopy(full)
            expected.update(references=full['references'][:10], reference_count=10, budget_truncated=True)
            exact = encoded(dict(content=[dict(type='text', text=json.dumps(expected, ensure_ascii=False, separators=(',', ':')))]))
            for budget, count in ((exact - 1, 9), (exact, 10)):
                result = server.result('find_references', args | dict(max_result_bytes=budget))
                self.assertLessEqual(encoded(result), budget)
                self.assertEqual(json.loads(result['content'][0]['text'])['reference_count'], count)
            for budget in (320, 2400, 4000, 8192, 16384):
                result = server.result('find_references', args | dict(max_result_bytes=budget))
                self.assertLessEqual(encoded(result), budget)
                value = json.loads(result['content'][0]['text'])
                self.assertEqual(value['references'], full['references'][:value['reference_count']])
                self.assertEqual(value['coverage'], 'partial')
                self.assertTrue(value['references_omitted'])
                if budget >= 4000:
                    self.assertGreater(value['reference_count'], 0)

    def check_pinned_express_callback(self):
        root = self.express_root
        data = (root / 'lib/application.js').read_bytes()
        self.assertEqual(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
                         'ebb30b51b3d6e84d33288251d11ab92d8462c181')
        with Stdio(self.binary, root) as server:
            args = dict(repo=str(root), symbol_id='lib/application.js::logerror#function')
            value = server.call('find_references', args)
            self.assertEqual(value, self.cli_refs('lib/application.js', 'logerror', root))
            self.assertEqual(value['source']['start_line'], 645)
            check_endpoint(value['source'], root, 'lib/application.js',
                           b'\n'.join(data.splitlines()[644:648]))
            row, = value['references']
            self.assertEqual((row['kind'], row['site']['start_line'], row['site']['excerpt']), ('local', 171, 'logerror'))
            site = row['site']
            self.assertEqual(data[site['start_byte']:site['end_byte']], b'logerror')
            for adapter in ('mcp', 'cli'):
                opened = (server.call('read_source', dict(path=site['path'], start_line=171, end_line=171))
                          if adapter == 'mcp' else json.loads(subprocess.check_output([
                              self.binary, 'read-source', site['path'], '171', '171', '--root', root])))
                self.assertEqual(opened['excerpt'].encode(), data.splitlines(keepends=True)[170])
            self.assertEqual(server.call('get_call_hierarchy', args)['direct_caller_count'], 0)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--express':
        case = SemanticReferencesTests('check_pinned_express_callback')
        case.express_root = Path(sys.argv[2]).resolve()
        result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([case]))
        sys.exit(not result.wasSuccessful())
    unittest.main()
