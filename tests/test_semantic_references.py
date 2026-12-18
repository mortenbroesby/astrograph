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
import re
import subprocess
import sys
import tempfile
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
    def test_anonymous_invocation_is_not_a_named_caller(self):
        root = self.left
        (root / 'target.ts').write_text('export function chosen() {}\n')
        (root / 'use.ts').write_text(
            "import { chosen } from './target'\n"
            'export function outer() { chosen(); schedule(() => chosen(1)) }\n')
        with Stdio(self.binary, root) as server:
            result = server.call('get_call_hierarchy', dict(
                repo=str(root), symbol_id='target.ts::chosen#function'))
        self.assertEqual([row['id'] for row in result['callers']],
                         ['use.ts::outer#function'])
        self.assertEqual(len(result['callers'][0]['call_sites']), 1)
        site, = result['anonymous_sites']
        check_endpoint(site['call_site'], root, 'use.ts', b'chosen(1)')
        check_endpoint(site['callback'], root, 'use.ts', b'() => chosen(1)')

    def cli_refs(self, path='target.ts', name='chosen', root=None, **args):
        command = [self.binary, 'find-references', path, name, '--root', root or self.left]
        for key, value in args.items():
            command += ['--' + key.replace('_', '-'), str(value)]
        raw = subprocess.check_output(command, timeout=20)
        if 'max_result_bytes' in args:
            self.assertLessEqual(len(raw.rstrip(b'\n')), args['max_result_bytes'])
        return json.loads(raw)

    def test_shared_relationships(self):
        for root in (self.left, self.right):
            (root / 'target.ts').write_bytes(
                b'export function chosen() { return loop() }\nfunction loop() { return chosen() }\n')
            (root / 'decoy1.ts').write_bytes(b'export function chosen() { return 7 }\n')
            (root / 'other.ts').write_bytes(
                b"import { chosen as run } from './decoy1'\nfunction wrong() { run() }\n")
            (root / 'use.ts').write_bytes(
                "// café 梨\r\nimport { chosen as run } from './target'\r\n"
                "export function direct() { run() }\r\nexport function callback() { schedule(run) }\r\n"
                "const alias = run\r\nexport function via() { alias() }\r\n"
                "export function shadow(run: () => void) { run() }\r\n".encode())

        def check(server, root, module):
            def site(path, start, text):
                data = (root / path).read_bytes()
                end = start + len(text.encode())
                self.assertEqual(data[start:end], text.encode())
                line = 1 + data[:start].count(b'\n')
                return dict(path=path, start_byte=start, end_byte=end, start_line=line,
                            end_line=line, excerpt=text)

            chosen = site('target.ts', 7, 'function chosen() { return loop() }')
            imported = module == 'target'
            dest = chosen if imported else site('decoy1.ts', 7, 'function chosen() { return 7 }')
            args = dict(repo=str(root), symbol_id='target.ts::chosen#function')
            callers = server.call('get_call_hierarchy', args)
            refs = server.call('find_references', args)
            self.assertEqual(refs, self.cli_refs(root=root))
            self.assertEqual(refs['source'], chosen)
            self.assertEqual((callers['coverage'], refs['coverage']), ('supported_subset',) * 2)
            expected = [('target.ts::loop#function', [site('target.ts', 68, 'chosen()')])]
            uses = [dict(kind='local', site=site('target.ts', 68, 'chosen'))]
            if imported:
                expected += [('use.ts::direct#function', [site('use.ts', 83, 'run()')]),
                             ('use.ts::via#function', [site('use.ts', 181, 'alias()')])]
                statement = site('use.ts', 14, "import { chosen as run } from './target'")
                uses += [{'kind': 'imported', 'site': site('use.ts', start, 'run'), 'import': statement}
                         for start in (83, 130, 152)]
            self.assertEqual([(r['id'], r['call_sites']) for r in callers['callers']], expected)
            self.assertEqual(refs['references'], uses)

            for path, name, start, call, destination in (
                    ('use.ts', 'direct', 83, 'run()', dest),
                    ('use.ts', 'via', 181, 'alias()', dest),
                    ('use.ts', 'callback', 121, 'schedule(run)', None),
                    ('use.ts', 'shadow', 234, 'run()', None),
                    ('target.ts', 'chosen', 34, 'loop()', site('target.ts', 43, 'function loop() { return chosen() }')),
                    ('target.ts', 'loop', 68, 'chosen()', chosen)):
                symbol = f'{path}::{name}#function'
                result = server.call('get_call_hierarchy', dict(repo=str(root), symbol_id=symbol, direction='callees'))
                self.assertEqual(result, json.loads(subprocess.check_output(
                    [self.binary, 'direct-callees', symbol, '--root', root], timeout=20)))
                row, = result['callees']
                self.assertEqual(row['call_site'], site(path, start, call))
                self.assertEqual(row['status'], 'resolved' if destination else 'unresolved')
                self.assertEqual(row.get('destination'), destination)

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            check(left, self.left, 'target')
            check(right, self.right, 'target')
            use = self.left / 'use.ts'
            use.write_bytes(use.read_bytes().replace(b'./target', b'./decoy1'))
            check(left, self.left, 'decoy1')
            check(right, self.right, 'target')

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
                for truncated in (value, cli):
                    if truncated.get('budget_truncated'):
                        self.assertIn('--include', truncated['next_step'])
                        self.assertIn('inspect', truncated['next_step'].lower())
                        self.assertIn('max_result_bytes', truncated['next_step'])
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

    def test_unrelated_package_imports_leave_caller_budget_for_local_edges(self):
        root = self.left
        (root / 'package.json').write_text('{"workspaces":["kit"],"dependencies":{"kit":"*"}}')
        (root / 'kit').mkdir()
        (root / 'kit/package.json').write_text(
            '{"name":"kit","exports":{"./hook":"./hook.ts"}}')
        (root / 'kit/hook.ts').write_text('export function hook() {}')
        (root / 'a.ts').write_text(''.join(
            f"import {{x{i}}} from 'external/noise{i}'; function other{i}() {{x{i}()}}\n"
            for i in range(65)))
        (root / 'z.ts').write_text(
            "import {hook as run} from 'kit/hook'; export function real() {run()}\n"
            "import {hook} from './kit/hook'; export function local() {hook()}\n")
        with Stdio(self.binary, root) as server:
            callers = server.call('get_call_hierarchy', dict(
                repo=str(root), symbol_id='kit/hook.ts::hook#function'))
            self.assertEqual([row['name'] for row in callers['callers']], ['real', 'local'])
            self.assertEqual(callers['coverage'], 'supported_subset')

    # The hosted Rust job builds the PR head and already exercises this public
    # corpus. Local runs remain offline and can supply the pinned Git objects.
    if os.environ.get('GITHUB_JOB') == 'rust' or os.environ.get('ASTROGRAPH_FRONTEND_LAB_REPO'):
        def test_frontend_lab_workspace_references_live_and_prepared(self):
            import full_corpus

            questions = Path(full_corpus.__file__).parent / 'frontend-lab/questions.json'
            label = json.loads(questions.read_text())[0]
            self.assertEqual(label['revision'], '1f7ac856af8054cdc1fedd9a9d54637fb2415771')
            kit = 'gallery/demo-kit/'
            tv = 'demos/canvas-tv/'
            gen = 'turbo/generators/'
            labels = [
                (kit + 'focus.ts', 'focusKey', [
                    (tv + 'remote-pad.tsx', 15), (tv + 'use-presentation-handoff.ts', 35),
                    (kit + 'focus.test.ts', 7)]),
                (kit + 'walkthrough.ts', 'createWalkthrough', [
                    (kit + 'use-walkthrough.ts', 17),
                    *((kit + 'walkthrough.test.ts', n) for n in (8, 32, 72, 99, 121))]),
                (tv + 'navigation.ts', 'subtitleNavigation', [(tv + 'navigation.ts', 34)]),
                (gen + 'create-demo.mjs', 'validateName', [
                    (gen + 'config.js', 12), (gen + 'create-demo.mjs', 36)]),
                (tv + 'navigation.ts', 'playbackHint', [
                    (tv + 'index.tsx', 183), (tv + 'phone-remote.tsx', 55)]),
            ]
            with tempfile.TemporaryDirectory() as tmp:
                run = Path(tmp).resolve()
                if local := os.environ.get('ASTROGRAPH_FRONTEND_LAB_REPO'):
                    repo = Path(local).resolve()
                else:
                    repo = run / 'repo'
                    subprocess.run(['git', 'init', '-q', repo], check=True)
                    subprocess.run(['git', '-C', repo, 'fetch', '-q', '--depth=1',
                                    'https://github.com/mortenbroesby/frontend-lab.git',
                                    label['revision']], check=True, timeout=60)
                root = full_corpus.extract_corpus(label, run, repo)
                env = dict(os.environ, HOME=str(run), ASTROGRAPH_CACHE_DIR=str(run / 'cache'),
                           ASTROGRAPH_INDEX_STATS='1', ASTROGRAPH_NO_CACHE='1')
                for mode in ('live', 'prepared'):
                    if mode == 'prepared':
                        env['ASTROGRAPH_NO_CACHE'] = '0'
                        receipt = subprocess.check_output(
                            [self.binary, 'prepare-index', '--root', root], env=env, timeout=90)
                        self.assertGreater(json.loads(receipt)['relationships']['written'], 0)
                    for path, name, expected in labels:
                        with self.subTest(mode=mode, symbol=name):
                            reply = subprocess.run(
                                [self.binary, 'find-references', path, name, '--root', root],
                                check=True, capture_output=True, env=env, timeout=60)
                            if mode == 'prepared':
                                self.assertRegex(reply.stderr, rb'shared_hits=[1-9][0-9]*')
                            sites = [row['site'] for row in json.loads(reply.stdout)['references']]
                            self.assertCountEqual([(s['path'], s['start_line']) for s in sites],
                                                  expected)
                            for site in sites:
                                data = (root / site['path']).read_bytes()
                                lines = data.splitlines(keepends=True)
                                line = site['start_line']
                                matches = list(re.finditer(
                                    rb'\b' + re.escape(name.encode()) + rb'\s*\(', lines[line - 1]))
                                self.assertEqual(len(matches), 1)
                                start = sum(map(len, lines[:line - 1])) + matches[0].start()
                                self.assertEqual(site, dict(path=site['path'], start_byte=start,
                                    end_byte=start + len(name.encode()), start_line=line,
                                    end_line=line, excerpt=name))

                            self.check_lab_invocations(root, env, path, name, sites)

    def check_lab_invocations(self, root, env, path, name, sites):
        target = f'{path}::{name}#function'
        args = dict(repo=str(root), symbol_id=target)
        with Stdio(self.binary, root, env) as server:
            hierarchy = server.call('get_call_hierarchy', args)
            impact = server.call('find_call_impact', args | dict(max_depth=1))
        cli = subprocess.check_output(
            [self.binary, 'find-call-impact', target, '--root', root, '--max-depth', '1'],
            env=env, timeout=60, stderr=subprocess.PIPE)
        self.assertEqual(json.loads(cli), impact)
        self.assertFalse(impact['anonymous_sites_omitted'])
        self.assertFalse(hierarchy['anonymous_sites_omitted'])
        self.assertEqual(hierarchy['anonymous_sites'], impact['anonymous_sites'])
        named = {'subtitleNavigation': ('navigate', 34), 'validateName': ('createDemo', 36),
                 'playbackHint': ('Selection', 183)}
        owner, direct_line = named.get(name, (None, None))
        direct = []
        calls = []
        for ref in sites:
            data = (root / ref['path']).read_bytes()
            start = ref['start_byte']
            if name == 'createWalkthrough':
                terminator = b'    });' if ref['path'].endswith('use-walkthrough.ts') else b'\n  );'
                end = data.index(terminator, start) + len(terminator) - 1
            else:
                end = data.index(b')', start) + 1
            snippet = data[start:end]
            call = ref | dict(end_byte=end, end_line=ref['start_line'] + snippet.count(b'\n'),
                              excerpt=snippet.decode())
            if ref['start_line'] == direct_line:
                direct.append((f"{ref['path']}::{owner}#function", call))
            else:
                calls.append(call)
        self.assertEqual(len(direct), int(owner is not None))
        self.assertEqual([(r['id'], c) for r in hierarchy['callers'] for c in r['call_sites']],
                         direct)
        self.assertEqual([(r['caller_id'], r['path'][0]['call_site']) for r in impact['callers']],
                         direct)
        rows = hierarchy['anonymous_sites']
        self.assertCountEqual([row['call_site'] for row in rows], calls)
        for row in rows:
            boundary, call = row['callback'], row['call_site']
            self.assertEqual(boundary['path'], call['path'])
            self.assertLess(boundary['start_byte'], call['start_byte'])
            self.assertGreaterEqual(boundary['end_byte'], call['end_byte'])
            data = (root / boundary['path']).read_bytes()
            self.assertEqual(data[boundary['start_byte']:boundary['end_byte']].decode(),
                             boundary['excerpt'])
            self.assertIn('=>', boundary['excerpt'])

    def test_literal_typescript_workspace_consumers(self):
        root = self.left
        kit = root / 'packages/kit'
        app = root / 'app'
        kit.mkdir(parents=True)
        app.mkdir()
        (root / 'package.json').write_text('{"workspaces":["app","packages/*"]}')
        owner = app / 'package.json'
        dependency = '{"name":"app","dependencies":{"@lab/kit":"*"}}'
        owner.write_text(dependency)
        manifest = kit / 'package.json'

        def export(target):
            manifest.write_text(json.dumps(dict(name='@lab/kit', version='1.0.0',
                                                exports={'./focus': target})))

        for ext in ('ts', 'tsx'):
            (kit / f'focus.{ext}').write_text('export function focusKey() {}\n')
        (app / 'use.ts').write_bytes(
            "import { focusKey } from '@lab/kit/focus'\r\n"
            "export function use() { /* café */ focusKey() }\r\n"
            "queueMicrotask(() => focusKey())\r\n".encode())
        link = root / 'node_modules/@lab/kit'
        link.parent.mkdir(parents=True)
        export('./focus.ts')
        subprocess.run([self.binary, 'prepare-index', '--root', root],
                       check=True, stdout=subprocess.DEVNULL)

        def verify(server, ext, proof):
            path = f'packages/kit/focus.{ext}'
            args = dict(repo=str(root), symbol_id=path + '::focusKey#function')
            refs = server.call('find_references', args)
            self.assertEqual(refs, self.cli_refs(path, 'focusKey'))
            rows = refs['references']
            self.assertEqual([row['site']['start_line'] for row in rows], [2, 3] if proof else [])
            for row in rows:
                site = row['site']
                self.assertEqual(site['path'], 'app/use.ts')
                source = (root / site['path']).read_bytes()
                self.assertEqual(source[site['start_byte']:site['end_byte']], b'focusKey')
                self.assertEqual(row['package_export']['resolution'], proof)
            callers = server.call('get_call_hierarchy', args)
            self.assertEqual([c['name'] for c in callers['callers']], ['use'] if proof else [])
            impact = server.call('find_call_impact', args)
            self.assertEqual([c['caller_id'] for c in impact['callers']],
                             ['app/use.ts::use#function'] if proof else [])
            outgoing = server.call('get_call_hierarchy', dict(
                repo=str(root), symbol_id='app/use.ts::use#function', direction='callees'))
            if proof:
                self.assertEqual(outgoing['callees'][0]['package_export']['resolution'], proof)
                self.assertEqual(callers['callers'][0]['call_sites'][0]['package_export']['resolution'],
                                 proof)
                self.assertEqual(impact['callers'][0]['path'][0]['package_export']['resolution'],
                                 proof)
                self.assertEqual(outgoing, json.loads(subprocess.check_output(
                    [self.binary, 'direct-callees', 'app/use.ts::use#function', '--root', root])))
                self.assertEqual(impact, json.loads(subprocess.check_output(
                    [self.binary, 'find-call-impact', args['symbol_id'], '--root', root])))
            elif ext == 'tsx':
                self.assertEqual(refs['coverage'], 'partial')
                self.assertIn('app/use.ts', refs['unresolved_import_files'])
                self.assertEqual(outgoing['callees'][0]['status'], 'unresolved')
            else:
                # The import was verified against the new .tsx destination.
                self.assertEqual(refs['coverage'], 'supported_subset')

        with Stdio(self.binary, root) as server:
            verify(server, 'ts', 'source_workspace')
            link.symlink_to(kit, target_is_directory=True)
            verify(server, 'ts', 'installed_workspace')
            export('./focus.tsx')
            verify(server, 'ts', None)
            verify(server, 'tsx', 'installed_workspace')
        with Stdio(self.binary, root) as server:
            verify(server, 'ts', None)
            verify(server, 'tsx', 'installed_workspace')
            (app / 'decoy.ts').write_text('export function focusKey() {}\n')
            config = app / 'tsconfig.json'

            def configure(**options):
                config.write_text(json.dumps(dict(compilerOptions=dict(
                    moduleResolution='bundler', **options))))

            configure(paths={'@lab/kit/focus': ['./decoy.ts']})
            verify(server, 'tsx', None)
            configure(paths={'@lab/other/*': ['./decoy.ts']})
            verify(server, 'tsx', 'installed_workspace')
            link.unlink()
            configure(paths={'@lab/*': ['./decoy.ts']})
            verify(server, 'tsx', None)
            configure(resolvePackageJsonExports=False)
            verify(server, 'tsx', None)
            configure()
            verify(server, 'tsx', 'source_workspace')
            export({'import': './focus.tsx'})
            verify(server, 'tsx', None)
            export('./focus.tsx')
            owner.write_text('{"name":"app"}')
            verify(server, 'tsx', None)
            owner.write_text(json.dumps(dict(json.loads(dependency),
                                             optionalDependencies={'@lab/kit': '2.0.0'})))
            verify(server, 'tsx', None)
            owner.write_text(dependency)
            export('../kit/focus.tsx')
            verify(server, 'tsx', None)
            export('./focus.tsx')
            link.symlink_to(kit, target_is_directory=True)
            closer = app / 'node_modules/@lab/kit'
            closer.mkdir(parents=True)
            verify(server, 'tsx', None)
            closer.rmdir()
            link.unlink()
            link.mkdir()
            verify(server, 'tsx', None)
            link.rmdir()
            link.symlink_to(self.right, target_is_directory=True)
            verify(server, 'tsx', None)
            link.unlink()
            duplicate = kit.with_name('duplicate')
            duplicate.mkdir()
            (duplicate / 'package.json').write_bytes(manifest.read_bytes())
            verify(server, 'tsx', None)

    def test_workspace_imports_without_named_values_keep_reference_coverage(self):
        (self.left / 'target.ts').write_text('export function chosen() {}\n')
        (self.left / 'use.ts').write_text(
            "import value from '@example/project/default';\n"
            "import * as ns from '@example/project/namespace';\n"
            "import { type Foo } from '@example/project/types';\n")
        with Stdio(self.binary, self.left) as server:
            value = server.call('find_references', dict(repo=str(self.left), symbol_id='target.ts::chosen#function'))
            self.assertEqual(value, self.cli_refs())
            self.assertEqual(value['coverage'], 'supported_subset')
            self.assertEqual(value['unresolved_import_files'], [])

    def test_direct_reference_survives_unrelated_importer_directories(self):
        for root in (self.left, self.right):
            (root / 'hook.ts').write_bytes(b'export function hook() { return 1 }\nexport function other() {}\n')
            (root / 'other.ts').write_bytes(b'export function other() { return 2 }\n')
            (root / 'peer.ts').write_bytes(b'export function hook() { return 3 }\nexport function other() {}\n')
            (root / 'peer-use.ts').write_bytes(b"import { hook } from './peer';\nhook();\n")
            (root / 'direct.ts').write_bytes(
                b"import { other, hook as local } from './hook';\n"
                b'export function direct() { return local() }\n'
                b'function shadow(local: () => void) { return local() }\n')
        for count in (0, 15, 16, 17):
            for root in (self.left, self.right):
                for i in range(count):
                    directory = root / f'a{i:02}'
                    directory.mkdir(exist_ok=True)
                    (directory / 'f.ts').write_bytes(
                        b"import { other } from '../other'; export function f() { return other() }\n")
            with Stdio(self.binary, self.left) as server:
                value = server.call('find_references', dict(repo=str(self.left), symbol_id='hook.ts::hook#function'))
                self.assertEqual(value, self.cli_refs('hook.ts', 'hook'))
                self.assertEqual([(r['site']['path'], r['site']['excerpt']) for r in value['references']],
                                 [('direct.ts', 'local')], f'direct reference at {count} directories')
                check_endpoint(value['source'], self.left, 'hook.ts', b'function hook() { return 1 }')
                row, = value['references']
                data = (self.left / 'direct.ts').read_bytes()
                start = data.index(b'local()', data.index(b'\n'))
                self.assertEqual(row['site'], dict(path='direct.ts', start_byte=start, end_byte=start + 5,
                                                   start_line=2, end_line=2, excerpt='local'))
                check_endpoint(row['import'], self.left, 'direct.ts',
                               b"import { other, hook as local } from './hook';")
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            path = self.left / 'direct.ts'
            path.write_bytes(path.read_bytes().replace(b"'./hook'", b"'./peer'"))
            for server, root, expected in ((left, self.left, 0), (right, self.right, 1)):
                value = server.call('find_references', dict(repo=str(root), symbol_id='hook.ts::hook#function'))
                self.assertEqual(value, self.cli_refs('hook.ts', 'hook', root=root))
                self.assertEqual(value['reference_count'], expected)

    def test_relevant_importer_directories_remain_bounded(self):
        (self.left / 'hook.ts').write_bytes(b'export function hook() { return 1 }\n')
        for i in range(17):
            directory = self.left / f'a{i:02}'
            directory.mkdir()
            (directory / 'f.ts').write_bytes(b"import { hook } from '../hook';\nhook();\n")
        with Stdio(self.binary, self.left) as server:
            value = server.call('find_references', dict(repo=str(self.left), symbol_id='hook.ts::hook#function'))
            self.assertEqual(value, self.cli_refs('hook.ts', 'hook'))
            self.assertEqual(value['coverage'], 'partial')
            self.assertEqual(value['coverage_reason'], 'caller analysis exceeds importer configuration budget')
            self.assertEqual(value['reference_count'], 16)
            self.assertIn('--include', value['next_step'])
            for path in self.left.glob('a*/f.ts'):
                path.write_bytes(b"import { hook } from '../hook';\n")
            empty = server.call('find_references', dict(repo=str(self.left), symbol_id='hook.ts::hook#function'))
            self.assertEqual(empty, self.cli_refs('hook.ts', 'hook'))
            self.assertEqual(empty['references'], [])
            self.assertEqual(empty['coverage'], 'partial')
            self.assertIn('configuration budget', empty['coverage_reason'])
            self.assertIn('--include', empty['next_step'])

    def test_design_direct_reference_under_import_pressure(self):
        root = self.left
        (root / 'hook.ts').write_bytes(b'export function hook() { return 1 }\n')
        (root / 'direct.ts').write_bytes(b"import { hook } from './hook';\nexport function direct() { return hook() }\n")
        (root / 'index.ts').write_bytes(b"export { hook } from './hook'\n")
        (root / 'barrel.ts').write_bytes(b"import { hook } from './index';\nexport function barrel() { return hook() }\n")
        with Stdio(self.binary, root) as server:
            for count in (0, 15, 16, 17):
                if count:
                    (root / 'other.ts').write_bytes(b'export function other() {return 2}\n')
                for i in range(count):
                    directory = root / f'a{i:02}'
                    directory.mkdir(exist_ok=True)
                    (directory / 'f.ts').write_bytes(b"import { other } from '../other'; export function f() { return other() }\n")
                for i in range(count):
                    (root / f'a{i:02}' / 'index.ts').write_bytes(b"export { hook } from '../hook'\n")
                value = server.call('find_references', dict(repo=str(root), symbol_id='hook.ts::hook#function'))
                self.assertEqual(value, self.cli_refs('hook.ts', 'hook'))
                check_endpoint(value['source'], root, 'hook.ts', b'function hook() { return 1 }')
                self.assertEqual([r['site']['path'] for r in value['references']], ['barrel.ts', 'direct.ts'])
                forwarded, row = value['references']
                check_endpoint(forwarded['import'], root, 'barrel.ts', b"import { hook } from './index';")
                check_endpoint(forwarded['reexport'], root, 'index.ts', b"export { hook } from './hook'")
                data = (root / 'direct.ts').read_bytes()
                start = data.index(b'hook()', data.index(b'\n'))
                self.assertEqual(row['site'], dict(path='direct.ts', start_byte=start, end_byte=start + 4,
                                                   start_line=2, end_line=2, excerpt='hook'))
                check_endpoint(row['import'], root, 'direct.ts', b"import { hook } from './hook';")

    def test_frozen_design_fixture_on_both_adapters(self):
        files = {
            'hook.ts': b'export function hook() { return 1 }\n',
            'direct.ts': b"import { hook } from './hook'\nexport function direct() { return hook() }\n",
            'index.ts': b"export { hook } from './hook'\n",
            'barrel.ts': b"import { hook } from './index'\nexport function barrel() { return hook() }\n",
        }
        target = 'hook.ts::hook#function'
        for count in (0, 15, 16, 17):
            with self.subTest(count=count), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                subprocess.run(['git', 'init', '-q', str(root)], check=True)
                for path, data in files.items():
                    (root / path).write_bytes(data)
                if count:
                    (root / 'other.ts').write_bytes(b'export function other() {return 2}\n')
                for i in range(1, count + 1):
                    directory = root / f'a{i}'
                    directory.mkdir()
                    (directory / 'f.ts').write_bytes(b"import { other } from '../other'; export function f() { return other() }\n")
                with Stdio(self.binary, root) as server:
                    args = dict(repo=str(root), symbol_id=target)
                    refs = server.call('find_references', args)
                    self.assertEqual(refs, self.cli_refs('hook.ts', 'hook', root))
                    self.assertEqual([r['site']['path'] for r in refs['references']],
                                     ['barrel.ts', 'direct.ts'])
                    impact = server.call('find_call_impact', args)
                    self.assertEqual(impact, json.loads(subprocess.check_output(
                        [self.binary, 'find-call-impact', target, '--root', root], timeout=20)))
                    self.assertEqual([r['caller_id'] for r in impact['callers']],
                                     ['barrel.ts::barrel#function', 'direct.ts::direct#function'])

                    check_endpoint(refs['source'], root, 'hook.ts', b'function hook() { return 1 }')
                    for row in refs['references']:
                        path = row['site']['path']
                        data = files[path]
                        start = data.index(b'hook()', data.index(b'\n'))
                        self.assertEqual(row['site'], dict(path=path, start_byte=start, end_byte=start + 4,
                                                           start_line=2, end_line=2, excerpt='hook'))
                        check_endpoint(row['import'], root, path, data.splitlines()[0])
                        if path == 'barrel.ts':
                            check_endpoint(row['reexport'], root, 'index.ts', files['index.ts'].rstrip())
                    for row in impact['callers']:
                        hop, = row['path']
                        path = row['caller_id'].split('::')[0]
                        check_endpoint(hop['source'], root, path, files[path].splitlines()[1].removeprefix(b'export '))
                        check_endpoint(hop['destination'], root, 'hook.ts', b'function hook() { return 1 }')
                        check_endpoint(hop['call_site'], root, path, b'hook()')
                        if path == 'barrel.ts':
                            check_endpoint(hop['import'], root, path, files[path].splitlines()[0])
                            check_endpoint(hop['reexport'], root, 'index.ts', files['index.ts'].rstrip())

                    def cli(*command):
                        return json.loads(subprocess.check_output(
                            [self.binary, *command, '--root', root], timeout=20))

                    declaration = server.call('find_declaration', dict(path='hook.ts', name='hook'))
                    self.assertEqual(declaration, cli('find-declaration', 'hook.ts', 'hook'))
                    hit, = declaration['hits']
                    check_endpoint(hit, root, 'hook.ts', b'function hook() { return 1 }')
                    for path, name in (('direct.ts', 'direct'), ('barrel.ts', 'barrel')):
                        search = server.result('search_code', dict(query='hook', include=path))['structuredContent']
                        self.assertEqual(search, cli('search', 'hook', '--include', path))
                        hit, = search['hits']
                        check_endpoint(hit, root, path, files[path])
                        opened = server.call('read_source', dict(path=path, start_line=1, end_line=2))
                        self.assertEqual(opened, cli('read-source', path, '1', '2'))
                        check_endpoint(opened, root, path, files[path])
                        forward = server.call('follow_import', dict(path=path, name='hook'))
                        self.assertEqual(forward, cli('follow-import', path, 'hook'))
                        self.assertEqual(forward['status'], 'resolved')
                        check_endpoint(forward['import'], root, path, files[path].splitlines()[0])
                        check_endpoint(forward['destination'], root, 'hook.ts', b'function hook() { return 1 }')
                        if path == 'barrel.ts':
                            check_endpoint(forward['reexport'], root, 'index.ts', files['index.ts'].rstrip())
                        symbol = f'{path}::{name}#function'
                        calls = server.call('get_call_hierarchy', dict(repo=str(root), symbol_id=symbol,
                                                                      direction='callees', depth=1))
                        self.assertEqual(calls, cli('direct-callees', symbol))
                        call, = calls['callees']
                        self.assertEqual(call['status'], 'resolved')
                        check_endpoint(call['call_site'], root, path, b'hook()')
                        check_endpoint(call['destination'], root, 'hook.ts', b'function hook() { return 1 }')
                        if path == 'barrel.ts':
                            check_endpoint(call['reexport'], root, 'index.ts', files['index.ts'].rstrip())

                    (root / 'peer.ts').write_bytes(files['hook.ts'])
                    for export in (b"export { hook } from './peer'\n", b"export { hook } from './index'\n"):
                        (root / 'index.ts').write_bytes(export)
                        refs = server.call('find_references', args)
                        self.assertEqual(refs, self.cli_refs('hook.ts', 'hook', root))
                        self.assertEqual([r['site']['path'] for r in refs['references']], ['direct.ts'])
                        impact = server.call('find_call_impact', args)
                        self.assertEqual(impact, cli('find-call-impact', target))
                        self.assertEqual([r['caller_id'] for r in impact['callers']],
                                         ['direct.ts::direct#function'])

    def test_partial_forwarding_keeps_verified_hops(self):
        root = self.left
        (root / 'hook.ts').write_text('export function hook() {}\n')
        for i in range(17):
            directory = root / f'a{i:02}'
            directory.mkdir()
            (directory / 'index.ts').write_text("export { hook } from '../hook'\n")
            (directory / 'f.ts').write_text("import { hook } from './index'\nexport function f() { hook() }\n")
        with Stdio(self.binary, root) as server:
            value = server.call('find_references', dict(repo=str(root), symbol_id='hook.ts::hook#function'))
            self.assertEqual(value, self.cli_refs('hook.ts', 'hook'))
            self.assertEqual([row['site']['path'] for row in value['references']],
                             [f'a{i:02}/f.ts' for i in range(16)])
            self.assertEqual(value['coverage'], 'partial')
            self.assertIn('configuration budget', value['coverage_reason'])

            (root / 'direct.ts').write_text("import { hook } from './hook'\nfunction direct() { hook() }")
            mixed = server.call('find_references', dict(repo=str(root), symbol_id='hook.ts::hook#function'))
            self.assertEqual(mixed, self.cli_refs('hook.ts', 'hook'))
            self.assertEqual([row['site']['path'] for row in mixed['references']],
                             [f'a{i:02}/f.ts' for i in range(15)] + ['direct.ts'])
            self.assertEqual(mixed['coverage'], 'partial')
            self.assertIn('--include', mixed['next_step'])

    def test_renamed_forwarder_tracks_live_bindings_on_both_adapters(self):
        target = 'hook.ts::hook#function'
        statement = b"export { hook as exposed } from './hook'"
        imported = b"import { exposed as use } from './index'"
        consumer = ('// 🍏\r\n'.encode() + imported + b'\r\n'
                    b'export function render() { return use() }\r\n'
                    b'function pass() { return [use] }\r\n'
                    b'function shadow(use) { return use() }\r\n')
        for root in (self.left, self.right):
            for file in ('hook.ts', 'peer.ts'):
                (root / file).write_bytes(b'export function hook() {}\n')
            (root / 'index.ts').write_bytes(statement)
            (root / 'link.ts').write_bytes(b"export { hook } from './hook'")
            (root / 'consumer.ts').write_bytes(consumer)

        def lookup(server, root):
            args = dict(repo=str(root), symbol_id=target)
            refs = server.call('find_references', args)
            self.assertEqual(refs, self.cli_refs('hook.ts', 'hook', root))
            impact = server.call('find_call_impact', args)
            self.assertEqual(impact, json.loads(subprocess.check_output(
                [self.binary, 'find-call-impact', target, '--root', root], timeout=20)))
            return refs['references'], impact['callers']

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            refs, callers = lookup(left, self.left)
            caller, = callers
            self.assertEqual(caller['caller_id'], 'consumer.ts::render#function')
            hop, = caller['path']
            check_endpoint(hop['call_site'], self.left, 'consumer.ts', b'use()')
            for row in [*refs, hop]:
                check_endpoint(row['reexport'], self.left, 'index.ts', statement)
                check_endpoint(row['import'], self.left, 'consumer.ts', imported)
            for row, line, snippet in zip(refs, (3, 4), (b'use()', b'use]'), strict=True):
                start = consumer.index(snippet)
                self.assertEqual(row['site'], dict(path='consumer.ts', start_byte=start, end_byte=start + 3,
                                                   start_line=line, end_line=line, excerpt='use'))
            for replacement in (b'peer', b'link', b'index'):
                (self.left / 'index.ts').write_bytes(statement.replace(b'./hook', b'./' + replacement))
                self.assertEqual(lookup(left, self.left), ([], []))
            (self.left / 'index.ts').write_bytes(b"export * from './hook'")
            (self.left / 'consumer.ts').write_bytes(consumer.replace(b'exposed', b'hook'))
            self.assertEqual(lookup(left, self.left), ([], []))
            (self.left / 'consumer.ts').write_bytes(consumer)
            (self.left / 'index.ts').write_bytes(statement)
            (self.left / 'hook.tsx').write_bytes(b'export function hook() {}')
            self.assertEqual(lookup(left, self.left), ([], []))
            self.assertEqual(lookup(right, self.right), (refs, callers))

    def test_forwarding_needs_a_unique_noncyclic_binding(self):
        root = self.left
        selected = r'h\u006fok'
        (root / 'hook.ts').write_text(f'export function {selected}() {{}}\nexport function other() {{}}')
        statement = "export { hook as alias } from './hook'\n"
        consumer = "import { alias as use } from './index.server'\nexport function render() { use() }\n"
        barrel = root / 'index.server.ts'
        barrel.write_text(statement)
        user = root / 'consumer.ts'
        user.write_text(consumer)
        symbol = f'hook.ts::{selected}#function'
        for i in range(17):
            directory = root / f'a{i}'
            directory.mkdir()
            (directory / 'index.ts').write_text("export { other as exposed } from '../hook'")
            (directory / 'f.ts').write_text("import { exposed } from './index'\nfunction f() { exposed() }")
        with Stdio(self.binary, root) as server:
            def check(expected):
                args = dict(repo=str(root), symbol_id=symbol)
                refs = server.call('find_references', args)
                self.assertEqual(refs, self.cli_refs('hook.ts', selected))
                impact = server.call('find_call_impact', args)
                self.assertEqual(impact, json.loads(subprocess.check_output(
                    [self.binary, 'find-call-impact', symbol, '--root', root], timeout=20)))
                self.assertEqual([r['site']['path'] for r in refs['references']], expected)
                self.assertEqual([r['path'][0]['call_site']['path'] for r in impact['callers']], expected)

            check(['consumer.ts'])
            for duplicate in ("export * as alias from './hook'",
                              "export { other as 'alias' } from './hook'",
                              r"export { other as \u0061lias } from './hook'",
                              r"export function \u0061lias() {}",
                              r"export const \u0061lias = () => 1"):
                barrel.write_text(statement + duplicate)
                check([])
                if 'function' in duplicate:
                    self.assertEqual(self.cli_refs('index.server.ts', 'alias')['references'], [])
                    peer = server.call('find_call_impact', dict(repo=str(root),
                                       symbol_id='index.server.ts::alias#function'))
                    self.assertEqual(peer['callers'], [])
            user.unlink()
            barrel.write_text(statement + consumer)
            check([])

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
            expected['next_step'] = 'Increase max_result_bytes or use search --include and inspect bindings.'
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
