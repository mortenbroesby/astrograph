"""Public outline acceptance. Fixtures below are original, not copied upstream.

Pinned external source evidence is kept outside these original fixture tests.
"""
from copy import deepcopy
from contextlib import ExitStack
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
from selected_stdio import Stdio


def encoded(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode())


def endpoint(row, data, path, name, kind, parent, snippet):
    start = data.index(snippet)
    expected = dict(path=path, name=name, kind=kind, parent=parent,
                    start_byte=start, end_byte=start + len(snippet),
                    start_line=1 + data[:start].count(b'\n'),
                    end_line=1 + data[:start + len(snippet) - 1].count(b'\n'))
    if row != expected:
        raise AssertionError((row, expected))


def without_filtered_retry(value, tool, arguments):
    """Remove only the newly permitted action, leaving all source evidence intact."""
    if 'continuations' not in value:
        return value
    assert tool == 'search_code' and arguments.get('mode') == 'declarations' and 'include' in arguments, arguments
    assert value.get('source_coverage') == 'complete' and value.get('hits') == [] and value.get('match_count') == 0, value
    retry = dict(reason='No matches within the strict include glob; retry without that filter',
                 call=dict(name='search_code', arguments=dict(query=arguments['query'], mode='declarations')))
    assert value['continuations'] == [retry], value
    evidence = dict(value)
    del evidence['continuations']
    return evidence


def compare_declaration_predecessor(predecessor, value, tool, arguments):
    assert predecessor == without_filtered_retry(value, tool, arguments), (predecessor, value)


def replay_registered_declaration_modes(producer, candidate, root):
    """Compare native predecessor and candidate through the public adapters."""
    root = root.resolve()
    root.mkdir()
    (root / '.git').mkdir()
    anchor = b'function known() {}'
    prefix = '// café 梨 🎛\r\n'.encode()
    extensions = (
        '.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.mts', '.cts',
        '.d.ts', '.d.mts', '.d.cts', '.d.css.ts', '.TS', '.TsX', '.D.CSS.TS',
        '.JS', '.JSX', '.MJS', '.CJS', '.MTS', '.CTS',
        '.txt', '.json', '.pyi', '',
    )
    cases = [('baseline', stem, prefix + anchor + b'\r\n') for stem in extensions]
    cases.extend(('python', stem, '# café 梨 🎛\r\ndef known(): pass\r\n'.encode())
                 for stem in ('.py', '.PY'))
    cases.extend(('jsx', stem, prefix + b'function known() { return <div/>; }\r\n')
                 for stem in ('.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.mts', '.cts'))
    cases.extend(('type-assertion', stem, prefix + b'function known() { return <number>1; }\r\n')
                 for stem in ('.js', '.ts', '.tsx'))
    cases.extend(('commonjs-return', stem, prefix + anchor + b'\r\nreturn 1;\r\n')
                 for stem in ('.mjs', '.cjs', '.mts', '.cts'))
    cases.extend(('commonjs-import', stem,
                  prefix + b'import thing from "./other";\r\nexport ' + anchor + b'\r\n')
                 for stem in ('.cjs', '.cts'))
    cases.extend(('await-label', stem, prefix + anchor + b'\r\nawait: ;\r\n')
                 for stem in ('.ts', '.mts'))
    cases.extend(('ambient', stem, prefix + b'export declare function known(): void;\r\n')
                 for stem in ('.d.ts', '.d.mts', '.d.cts', '.d.css.ts', '.D.CSS.TS'))
    negatives = {
        'error': b'const broken = ;',
        'missing': b'const broken = [4, 5;',
        'contextual': b'throw /*\r\n*/ new Error();',
    }
    for mode, malformed in negatives.items():
        for stem in ('.js', '.jsx', '.ts', '.tsx'):
            cases.append((mode + '-after', stem, prefix + anchor + b'\r\n' + malformed + b'\r\n'))
            cases.append((mode + '-before', stem, prefix + malformed + b'\r\n' + anchor + b'\r\n'))
    cases.extend([
        ('python-error', '.py', b'def known(): pass\r\ndef broken(:\r\n'),
        ('empty', '.ts', prefix),
        ('using-repair', '.ts', prefix + b'using known: Resource = open();\r\n'),
        ('scope', '.ts', prefix + b'function outer() { ' + anchor + b' }\r\n'
         b'class Container { known() { return 7; } }\r\n'),
        ('scope', '.py', '# café 梨 🎛\r\ndef outer():\r\n    def known(): pass\r\n'
         'class Container:\r\n    def known(self): pass\r\n'.encode()),
    ])
    env = dict(os.environ, ASTROGRAPH_NO_CACHE='1', ASTROGRAPH_INDEX_STATS='0')
    binaries = (producer.resolve(strict=True), candidate.resolve(strict=True))
    with ExitStack() as stack:
        servers = [stack.enter_context(Stdio(binary, root, env)) for binary in binaries]
        for index, (mode, stem, source) in enumerate(cases):
            folder = f'{index:02d}-{mode}'
            path = f'{folder}/source{stem}'
            (root / folder).mkdir()
            (root / path).write_bytes(source)
            if mode.split('-')[0] in negatives or mode == 'python-error':
                neighbor = ('def neighbor(): pass' if stem == '.py' else 'function neighbor() {}')
                (root / folder / f'neighbor{stem}').write_bytes(neighbor.encode() + b'\r\n')
            routes = (
                ('outline_file', dict(path=path), ['outline-file', path]),
                ('outline_directory', dict(path=folder), ['outline-directory', folder]),
                ('find_declaration', dict(path=path, name='known'), ['find-declaration', path, 'known']),
                ('search_code', dict(query='known', mode='declarations', include=path),
                 ['search', 'known', '--mode', 'declarations', '--include', path]),
            )
            outcomes = {}
            for tool, arguments, command in routes:
                results = []
                for binary, server in zip(binaries, servers, strict=True):
                    cli = json.loads(subprocess.check_output(
                        [binary, *command, '--root', root], cwd=root, env=env, timeout=15))
                    mcp = (server.result(tool, arguments)['structuredContent'] if tool == 'search_code'
                           else server.call(tool, arguments))
                    assert cli == mcp, (path, tool, binary, cli, mcp)
                    results.append(cli)
                predecessor, value = results
                new_js_discovery = stem.lower() in ('.js', '.jsx', '.mjs', '.cjs') and tool in (
                    'find_declaration', 'search_code',
                )
                if new_js_discovery:
                    # The predecessor exposed JS outlines but did not search JS declarations.
                    assert not predecessor['hits'], (path, tool, predecessor)
                    outline = outcomes['outline_file']
                    fields = ('path', 'start_byte', 'end_byte', 'start_line', 'end_line')
                    expected = [tuple(row[key] for key in fields)
                                for row in outline['entries'] if row['name'] == 'known']
                    actual = [tuple(row[key] for key in fields) for row in value['hits']]
                    assert actual == expected, (path, tool, expected, actual)
                    assert value['source_coverage'] == outline['source_coverage'], (path, tool, value)
                    without_filtered_retry(value, tool, arguments)
                else:
                    compare_declaration_predecessor(predecessor, value, tool, arguments)
                for row in value.get('hits', []):
                    start, end = row['start_byte'], row['end_byte']
                    assert row['path'] == path and source[start:end] == row['excerpt'].encode(), row
                    assert row['start_line'] == source[:start].count(b'\n') + 1, row
                    assert row['end_line'] == source[:end - 1].count(b'\n') + 1, row
                outcomes[tool] = value
            outline = outcomes['outline_file']
            if stem.lower() in ('.txt', '.json', '.pyi', ''):
                assert not outcomes['find_declaration']['hits'], path
                assert not outcomes['search_code']['hits'], path
            if mode.split('-')[0] in negatives or mode == 'python-error':
                assert (outline['status'], outline['source_coverage'], outline['entries']) == (
                    'invalid', 'partial', []), (path, outline)
                assert not outcomes['find_declaration']['hits'], path
                directory = outcomes['outline_directory']
                assert directory['source_coverage'] == 'partial', (path, directory)
                row, = directory['entries']
                endpoint(row, neighbor.encode() + b'\r\n', f'{folder}/neighbor{stem}',
                         'neighbor', 'function', None, neighbor.encode())
                assert not outcomes['search_code']['hits'], path
            elif mode == 'scope':
                snippet = b'known() { return 7; }' if stem == '.ts' else b'def known(self): pass'
                methods = [row for row in outline['entries'] if row['name'] == 'known']
                assert len(methods) == 1, (path, outline)
                endpoint(methods[0], source, path, 'known', 'method', 'Container', snippet)
                expected_excerpts = [anchor, snippet] if stem == '.ts' else [snippet]
                for tool in ('find_declaration', 'search_code'):
                    assert [row['excerpt'].encode() for row in outcomes[tool]['hits']] == (
                        expected_excerpts), (path, tool, outcomes[tool])
            elif mode == 'empty':
                assert (outline['status'], outline['source_coverage'], outline['entries']) == (
                    'resolved', 'complete', []), (path, outline)
            elif anchor in source and outline['entries']:
                row, = outline['entries']
                endpoint(row, source, path, 'known', 'function', None, anchor)
            elif mode in ('jsx', 'type-assertion', 'python') and outline['entries']:
                row, = outline['entries']
                endpoint(row, source, path, 'known', 'function', None, source.splitlines()[1])
            if mode == 'using-repair':
                hit, = outcomes['find_declaration']['hits']
                assert hit['excerpt'] == 'known: Resource = open()', (path, hit)
            evidence = {tool: {
                'coverage': value.get('source_coverage'),
                'status': value.get('status'),
                'sha256': sha256(json.dumps(value, sort_keys=True).encode()).hexdigest(),
            } for tool, value in outcomes.items()}
            print('file-mode ' + json.dumps(dict(
                path=path, source_sha256=sha256(source).hexdigest(), routes=evidence)), flush=True)


class FileOutlineTests(unittest.TestCase):
    binary = Path(__file__).resolve().parents[1] / 'target/debug/astrograph'

    @classmethod
    def setUpClass(cls):
        if not cls.binary.is_file():
            subprocess.run(['cargo', 'build', '--locked'],
                           cwd=Path(__file__).resolve().parents[1], check=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='outline ')
        self.addCleanup(tmp.cleanup)
        self.left = Path(tmp.name).resolve() / 'left'
        self.right = self.left.with_name('right')
        self.left.mkdir()
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        def git(*args):
            subprocess.run(['git', '-c', 'core.hooksPath=' + os.devnull, '-C', self.left, *args],
                           check=True, capture_output=True, env=env)
        git('init', '--template=', '-q')
        git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '--allow-empty', '-qm', 'fixture')
        git('worktree', 'add', '--detach', str(self.right), 'HEAD')

    def cli(self, path, root=None, **args):
        cmd = [self.binary, 'outline-file', path, '--root', root or self.left]
        for key, value in args.items():
            cmd += ['--' + key.replace('_', '-'), str(value)]
        raw = subprocess.check_output(cmd, timeout=15)
        if 'max_result_bytes' in args:
            self.assertLessEqual(len(raw.rstrip(b'\n')), args['max_result_bytes'])
        return json.loads(raw)

    def assert_labelled_projections(self, path, source, labels):
        data = source.replace('\n', '\r\n').encode()
        (self.left / path).write_bytes(data)
        expected = []
        for name, kind, owner, snippet in labels:
            snippet = snippet.replace('\n', '\r\n').encode()
            start = data.index(snippet, expected[-1]['start_byte'] + 1 if expected else 0)
            row = dict(path=path, name=name, kind=kind, parent=owner,
                       start_byte=start, end_byte=start + len(snippet),
                       start_line=1 + data[:start].count(b'\n'),
                       end_line=1 + data[:start + len(snippet) - 1].count(b'\n'))
            endpoint(row, data, path, name, kind, owner, snippet)
            expected.append(row)
        with Stdio(self.binary, self.left) as server:
            for outline in (self.cli(path), server.call('outline_file', dict(path=path))):
                self.assertEqual(outline['entries'], expected)
                self.assertEqual(outline['source_coverage'], 'complete')
            for name in sorted({label[0] for label in labels} | {'hidden', 'field', 'local'}):
                lookup = json.loads(subprocess.check_output(
                    [self.binary, 'find-declaration', path, name, '--root', self.left], timeout=15))
                self.assertEqual(lookup, server.call('find_declaration', dict(path=path, name=name)))
                rows = [row for row in expected if row['name'] == name]
                self.assertEqual(lookup['match_count'], len(rows))
                for hit, row in zip(lookup['hits'], rows, strict=True):
                    for key in ('path', 'start_byte', 'end_byte', 'start_line', 'end_line'):
                        self.assertEqual(hit[key], row[key])
                    self.assertEqual(hit.get('parent'), row['parent'])
                    self.assertEqual(hit['excerpt'].encode(), data[row['start_byte']:row['end_byte']])
                if rows:
                    wrong = dict(rows[0], parent='wrong owner')
                    with self.assertRaises(AssertionError):
                        endpoint(wrong, data, path, name, rows[0]['kind'], rows[0]['parent'],
                                 data[rows[0]['start_byte']:rows[0]['end_byte']])

    def test_filtered_retry_predecessor_parity(self):
        arguments = dict(query='known', mode='declarations', include='empty.ts')
        legacy = dict(hits=[], source_coverage='complete', match_count=0)
        retry = dict(reason='No matches within the strict include glob; retry without that filter',
                     call=dict(name='search_code', arguments=dict(query='known', mode='declarations')))
        new = legacy | dict(continuations=[retry])
        compare_declaration_predecessor(legacy, legacy, 'search_code', arguments)
        compare_declaration_predecessor(legacy, new, 'search_code', arguments)
        bad = [legacy | dict(source_coverage='partial', continuations=[retry]),
               legacy | dict(hits=[dict(path='empty.ts')], continuations=[retry]),
               legacy | dict(continuations=[retry, retry]),
               legacy | dict(continuations=[retry | dict(reason='wrong')]),
               legacy | dict(continuations=[retry | dict(call=dict(name='search_code', arguments=dict(query='other', mode='declarations')))]),
               legacy | dict(continuations=[retry | dict(call=dict(name='search_code', arguments=dict(query='known', mode='occurrences')))]),
               legacy | dict(continuations=[retry | dict(call=dict(name='search_code', arguments=arguments))]),
               new | dict(match_count=1)]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(AssertionError):
                compare_declaration_predecessor(legacy, value, 'search_code', arguments)
        for control in (dict(source_coverage='partial'), dict(hits=[dict(path='empty.ts')])):
            with self.assertRaises(AssertionError):
                compare_declaration_predecessor(legacy | control, new | control, 'search_code', arguments)
        hit = dict(path='empty.ts', start_byte=4, end_byte=9, start_line=2,
                   end_line=2, excerpt='known')
        found = legacy | dict(hits=[hit], match_count=1)
        compare_declaration_predecessor(found, found, 'search_code', arguments)
        with self.assertRaises(AssertionError):
            compare_declaration_predecessor(found, found | dict(hits=[hit | dict(start_byte=5)]),
                                            'search_code', arguments)
        with self.assertRaises(AssertionError):
            compare_declaration_predecessor(legacy, new, 'find_declaration', arguments)
        with self.assertRaises(AssertionError):
            compare_declaration_predecessor(legacy, new, 'search_code', dict(query='known', mode='declarations'))

    def test_python_checked_projections_with_decorators_and_duplicate_owners(self):
        first = ('class Same:\n    field = 1\n    @decorate\n'
                 '    async def read(self): return "梨"\n'
                 '    class Nested:\n        def hidden(self): pass')
        second = 'class Same:\n    def read(self): return 2'
        top = 'async def top():\n    def local(): pass\n    return 1'
        overload = 'def top(value: int): ...'
        self.assert_labelled_projections('labels.py', '# 梨\n@overload\n' + overload + '\n@decorate\n' + top +
                                        '\n@decorate\n' + first + '\n' + second + '\n', [
            ('top', 'function', None, overload),
            ('top', 'function', None, top),
            ('Same', 'class', None, first),
            ('read', 'method', 'Same', 'async def read(self): return "梨"'),
            ('Same', 'class', None, second),
            ('read', 'method', 'Same', 'def read(self): return 2'),
        ])

    def test_csharp_checked_projections_with_nested_classes_and_overloads(self):
        nested = 'class Nested { public void read() {} }'
        first = ('class Same { int field; [Mark] public async Task read() {} '
                 'public void read(int value) {} ' + nested + ' }')
        second = 'class Same { public void read() { return; } }'
        self.assert_labelled_projections('labels.cs', '// 梨\n' + first + '\n' + second + '\n', [
            ('Same', 'class', None, first),
            ('read', 'method', 'Same', '[Mark] public async Task read() {}'),
            ('read', 'method', 'Same', 'public void read(int value) {}'),
            ('Nested', 'class', None, nested),
            ('read', 'method', 'Nested', 'public void read() {}'),
            ('Same', 'class', None, second),
            ('read', 'method', 'Same', 'public void read() { return; }'),
        ])

    def test_update_targets_preserve_outline_coverage(self):
        prefix = '// café 梨 🎛\r\n'.encode()
        anchor = b'function known() {}'
        common = {
            'name': True, 'undefined': True,
            'object.property': True, 'object[key]': True,
            '((object.property))': True, '(object?.property).nested': True,
            'object[key?.nested]': True, 'call().property': True,
            '42': False, 'call()': False, '(call())': False, '[name]': False,
            '({name})': False, '(left, right)': False, '(name = 1)': False,
            'object?.property': False, '(object?.property)': False,
            'object?.property.nested': False, 'object.method?.().property': False,
        }
        typed = {
            'name!': True, 'name!!': True, '(name as number)': True, '(name satisfies number)': True,
            '(object?.property as Value).nested': True,
            'call()!.property': True, 'call()!.property!': True,
            '(object?.property)!.nested': True,
            'call()!().property': True, 'name!.property().nested': True,
            '(call() as number)': False, '(object?.property!)': False,
            'object?.property!.nested': False, 'object.method?.()!.property': False,
            'name!?.property': False, 'name!.property()': False,
        }
        with Stdio(self.binary, self.left) as server:
            for suffix in ('js', 'jsx', 'ts', 'tsx'):
                targets = common | (typed if suffix in ('ts', 'tsx') else {})
                if suffix == 'ts':
                    targets |= {'<number>name': True, '(<number>name)': True,
                                '(<number>call())': False}
                path = f'update.{suffix}'
                for (target, valid), operator, prefix_operator in product(
                        targets.items(), ('++', '--'), (True, False)):
                    update = operator + target if prefix_operator else target + operator
                    with self.subTest(path=path, update=update):
                        source = prefix + anchor + b'\r\n' + f'{update};\r\n'.encode()
                        (self.left / path).write_bytes(source)
                        outline = self.cli(path)
                        self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                        self.assertEqual((outline['status'], outline['source_coverage']),
                                         ('resolved', 'complete') if valid else ('invalid', 'partial'))
                        if valid:
                            row, = outline['entries']
                            endpoint(row, source, path, 'known', 'function', None, anchor)
                        else:
                            self.assertEqual(outline['entries'], [])
                for generator, valid in (('', True), ('*', False)):
                    snippet = f'function{generator} known() {{ ++yield; }}'.encode()
                    source = prefix + snippet + b'\r\n'
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    self.assertEqual((outline['status'], outline['source_coverage']),
                                     ('resolved', 'complete') if valid else ('invalid', 'partial'))
                    if valid:
                        row, = outline['entries']
                        endpoint(row, source, path, 'known', 'function', None, snippet)

    def test_invalid_typescript_does_not_report_complete_coverage(self):
        # A recovered Tree-sitter tree can lack ERROR nodes for invalid JS/TS.
        # Preserve the public parser's distinction between these files and a
        # valid empty result, even when a clean declaration precedes the error.
        cases = {
            'return.ts': b'export function known() {}\r\nreturn 1;\r\n',
            'getter.ts': b'export function known() {}\r\nclass C { get value(x) { return x } }\r\n',
            'broken.ts': b'export function known() {}\r\nconst broken = ;\r\n',
            'missing.ts': b'export function known() {}\r\nconst broken = [4, 5;\r\n',
            'ambient.d.ts': b'export declare function known() {}\r\n',
            'flags-uv.ts': b'export function known() {}\r\nconst broken = /a/uv;\r\n',
            'flags-vu.ts': b'export function known() {}\r\nconst broken = /a/vu;\r\n',
            'rest.ts': b'export function known(...rest: unknown[], b: number) {}\r\n',
            'rest-comma.ts': b'export function known(...rest: unknown[],) {}\r\n',
            'throw.ts': b'export function known() {}\r\nthrow\r\nnew Error();\r\n',
            'throw-comment.ts': b'export function known() {}\r\nthrow /*\r\n*/ new Error();\r\n',
            'throw-unicode.ts': 'export function known() {}\r\nthrow\u2028new Error();\r\n'.encode(),
            'await-using-asi.ts': b'function known() {}\r\nawait using\r\nresource = getResource();\r\n',
            'using-conditional.ts': b'function known() {}\r\nif (ready) using resource = getResource();\r\n',
            'using-parentheses.ts': b'function known() {}\r\nconst x = (using resource = getResource());\r\n',
            'split-typed-await.ts': b'await\r\nusing a: Resource = getResource();\r\nexport function known() {}\r\n',
            'split-await-label.ts': b'await using\r\na: Resource = getResource();\r\nfunction known() {}\r\n',
        }
        with Stdio(self.binary, self.left) as server:
            for path, source in cases.items():
                with self.subTest(path=path):
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    self.assertEqual((outline['status'], outline['source_coverage'], outline['entries']),
                                     ('invalid', 'partial', []))
                    lookup = json.loads(subprocess.check_output(
                        [self.binary, 'find-declaration', path, 'known', '--root', self.left], timeout=15))
                    self.assertEqual(lookup, server.call('find_declaration', dict(path=path, name='known')))
                    self.assertEqual((lookup['status'], lookup['source_coverage'], lookup['hits']),
                                     ('unresolved', 'partial', []))

            (self.left / 'empty.ts').write_bytes(b'// no declarations\r\n')
            empty = self.cli('empty.ts')
            self.assertEqual(empty, server.call('outline_file', dict(path='empty.ts')))
            self.assertEqual((empty['status'], empty['source_coverage'], empty['entries']),
                             ('resolved', 'complete', []))

    def test_attributed_reexports_preserve_navigation_coverage(self):
        declaration = b'function known() {}'
        cases = {
            'named': (b'export { value } from "./data.json" with { type: "json" };', True),
            'star': (b'export * from "./data.json" with { type: "json" };', True),
            'namespace': (b'export * as data from "./data.json" with { type: "json" };', True),
            'duplicate': (b'export { value } from "./data.json" with { type: "json", type: "json" };', False),
            'numeric': (b'export { value } from "./data.json" with { type: 1 };', False),
        }
        with Stdio(self.binary, self.left) as server:
            for suffix in ('js', 'jsx', 'ts', 'tsx'):
                for case, (statement, valid) in cases.items():
                    with self.subTest(suffix=suffix, case=case):
                        path = f'{case}.{suffix}'
                        source = '// café 🎛\r\n'.encode() + statement + b'\r\nexport ' + declaration + b'\r\n'
                        (self.left / path).write_bytes(source)
                        outline = self.cli(path)
                        self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                        self.assertEqual(outline['source_coverage'], 'complete' if valid else 'partial')
                        if valid:
                            row, = outline['entries']
                            endpoint(row, source, path, 'known', 'function', None, declaration)
                        else:
                            self.assertEqual(outline['entries'], [])
                        if suffix in ('ts', 'tsx'):
                            lookup = json.loads(subprocess.check_output(
                                [self.binary, 'find-declaration', path, 'known', '--root', self.left], timeout=15))
                            self.assertEqual(lookup, server.call('find_declaration', dict(path=path, name='known')))
                            self.assertEqual(lookup['source_coverage'], 'complete' if valid else 'partial')
                            self.assertEqual(len(lookup['hits']), 1 if valid else 0)
                            if valid:
                                hit, = lookup['hits']
                                self.assertIn(declaration.decode(), hit['excerpt'])

    def test_multiline_comment_can_end_statement_before_block(self):
        declaration = b'function keep() {}'
        prefix = '// café 🎛\r\n'.encode() + declaration + b'\r\n'
        cases = [
            (b'{[a, b](argument) /* line\r\n break */ {}}', True),
            ('{[a, b](argument) /* line\u2028 break */ {}}'.encode(), True),
            (b'{[a, b](argument) /* same line */ {}}', False),
            (b'{[a, b](argument) /* line\n break */ (next)}', True),
            ('(class Local {})/* line\n break */as\u2029Type;'.encode(), True),
            (b'{throw /* line\n break */ (value)}', False),
        ]
        with Stdio(self.binary, self.left) as server:
            for suffix in ('js', 'jsx', 'ts', 'tsx'):
                for fragment, valid in cases:
                    with self.subTest(suffix=suffix, fragment=fragment):
                        path = f'comment.{suffix}'
                        source = prefix + fragment + b'\r\n'
                        (self.left / path).write_bytes(source)
                        outline = self.cli(path)
                        self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                        if valid:
                            self.assertEqual((outline['status'], outline['source_coverage']),
                                             ('resolved', 'complete'))
                            row, = outline['entries']
                            endpoint(row, source, path, 'keep', 'function', None, declaration)
                        else:
                            self.assertEqual((outline['status'], outline['source_coverage'], outline['entries']),
                                             ('invalid', 'partial', []))

    def test_contextual_label_names_follow_scope(self):
        cases = [
            (b'{yield: value;}', True),
            (b'async function outer() {yield: while(value) break yield;}', True),
            (b'export {}; function outer() {await: value;}', True),
            (b'await: value; export {};', False),
            (br'async function outer() {\u0061wait: value;}', False),
            (br'function* outer() {\u0079ield: value;}', False),
            (b'function* outer() {({ yield: value });}', True),
            (b'{yield: class C {}}', False),
            (b'let: ;', False),
            (br'l\u0065t: ;', True),
            (b'ordinary: for (;;) break let;', True),
            (b'interface: if (condition) {}', True),
            (b'const example = { let: 1, interface: 2 };', True),
            (b'label: (async /* line\n break */function named(){})', False),
            (b'if (ok) {label: async /* line\n break */function named(){}}', True),
        ]
        namespace = br'export {}; namespace N { \u0061wait: if (value) {} }'
        prefix = '// café 🎛\r\nfunction anchor() {}\r\n'.encode()
        with Stdio(self.binary, self.left) as server:
            for suffix in ('js', 'jsx', 'ts', 'tsx'):
                suffix_cases = [*cases, (namespace, True)] if suffix in ('ts', 'tsx') else cases
                for fragment, valid in suffix_cases:
                    with self.subTest(suffix=suffix, fragment=fragment):
                        path = f'label.{suffix}'
                        source = prefix + fragment + b'\r\n'
                        (self.left / path).write_bytes(source)
                        outline = self.cli(path)
                        self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                        if valid:
                            self.assertEqual((outline['status'], outline['source_coverage']),
                                             ('resolved', 'complete'))
                            anchor = next(row for row in outline['entries'] if row['name'] == 'anchor')
                            endpoint(anchor, source, path, 'anchor', 'function', None, b'function anchor() {}')
                        else:
                            self.assertEqual((outline['status'], outline['source_coverage'], outline['entries']),
                                             ('invalid', 'partial', []))

    def test_split_type_operator_preserves_class_declaration(self):
        class_source = b'class Named { run() {} }'
        prefix = '// café 🎛\r\n'.encode()
        with Stdio(self.binary, self.left) as server:
            for suffix in ('ts', 'tsx'):
                for export in (b'', b'export default '):
                    for operator, rhs in product((b'as', b'satisfies'),
                                                 (b'Next', b'(Next)', b'[Next]', b'new Next')):
                        with self.subTest(suffix=suffix, export=export, operator=operator, rhs=rhs):
                            path = f'continued.{suffix}'
                            source = prefix + export + class_source + b' ' + operator + b'\r\n' + rhs + b';\r\n'
                            (self.left / path).write_bytes(source)
                            outline = self.cli(path)
                            self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                            cls, method = outline['entries']
                            endpoint(cls, source, path, 'Named', 'class', None, class_source)
                            endpoint(method, source, path, 'run', 'method', 'Named', b'run() {}')
                            lookup = server.call('find_declaration', dict(path=path, name='Named'))
                            hit, = lookup['hits']
                            self.assertEqual(source[hit['start_byte']:hit['end_byte']], class_source)
                malformed = [
                    b'if (ok) ' + class_source + b' as\r\nNext;',
                    b'if (ok) {} else ' + class_source + b' as\r\nNext;',
                    b'while (ok) ' + class_source + b' as\r\nNext;',
                    b'export default ' + class_source + b' as\r\nreadonly Next[];',
                ]
                for fragment in malformed:
                    with self.subTest(suffix=suffix, fragment=fragment):
                        path = f'invalid.{suffix}'
                        (self.left / path).write_bytes(prefix + fragment + b'\r\n')
                        outline = self.cli(path)
                        self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                        self.assertEqual((outline['status'], outline['source_coverage'], outline['entries']),
                                         ('invalid', 'partial', []))
                        lookup = server.call('find_declaration', dict(path=path, name='Named'))
                        self.assertEqual((lookup['status'], lookup['source_coverage'], lookup['hits']),
                                         ('unresolved', 'partial', []))

    def test_parenthesized_assignment_and_bare_carriage_return_coverage(self):
        declaration = b'function keep() {}'
        cases = [
            ('invalid.ts', b'\r\n(1) = 2;', False),
            ('invalid.js', b'\r\n(factory()) = 2;', False),
            ('compound.ts', b'\r\n(1) += 2;', False),
            ('valid.ts', b'\r\n(((value))) = 2;', True),
            ('cast.ts', b'\r\n(value as number) = 2;', True),
            ('grouped.js', b'\r\n((value?.item).property) = 2;', True),
            ('bare-cr.js', b'\rconst first = 1\rconst second = 2;', True),
        ]
        with Stdio(self.binary, self.left) as server:
            for path, tail, valid in cases:
                with self.subTest(path=path):
                    source = declaration + tail
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    if valid:
                        self.assertEqual((outline['status'], outline['source_coverage']),
                                         ('resolved', 'complete'))
                        row, = outline['entries']
                        endpoint(row, source, path, 'keep', 'function', None, declaration)
                    else:
                        self.assertEqual((outline['status'], outline['source_coverage'], outline['entries']),
                                         ('invalid', 'partial', []))

    def test_optional_assignment_and_using_initializer_coverage(self):
        declaration = b'function keep() {}'
        cases = [
            (b'object?.property = 1;', False),
            (b'object?.[key] += 1;', False),
            (b'object?.property.next = 1;', False),
            (b'(object?.property).next = 1;', True),
            (b'using resource;', False),
            (b'using first = create(), second;', False),
            (b'using first = create(), second = create();', True),
            (b'using\r\nresource;', True),
        ]
        prefix = '// café 🎛\r\n'.encode() + declaration + b'\r\n'
        with Stdio(self.binary, self.left) as server:
            for suffix in ('js', 'jsx', 'ts', 'tsx'):
                for fragment, valid in cases:
                    with self.subTest(suffix=suffix, fragment=fragment):
                        path = f'coverage.{suffix}'
                        source = prefix + fragment + b'\r\n'
                        (self.left / path).write_bytes(source)
                        outline = self.cli(path)
                        self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                        if valid:
                            self.assertEqual((outline['status'], outline['source_coverage']),
                                             ('resolved', 'complete'))
                            row, = outline['entries']
                            endpoint(row, source, path, 'keep', 'function', None, declaration)
                        else:
                            self.assertEqual((outline['status'], outline['source_coverage'], outline['entries']),
                                             ('invalid', 'partial', []))

    def test_plain_javascript_rejects_jsx_syntax(self):
        source = b'function Panel() { return <div/>; }\r\n'
        with Stdio(self.binary, self.left) as server:
            for path, coverage in [('panel.mjs', 'partial'), ('panel.jsx', 'complete')]:
                with self.subTest(path=path):
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    self.assertEqual(outline['source_coverage'], coverage)
                    self.assertEqual([row['name'] for row in outline['entries']],
                                     ['Panel'] if coverage == 'complete' else [])

    def test_commonjs_modes_keep_existing_module_syntax_coverage(self):
        source = b'import thing from "./other";\r\nexport function known() { return thing; }\r\n'
        with Stdio(self.binary, self.left) as server:
            for path in ('module.cjs', 'module.cts'):
                with self.subTest(path=path):
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    self.assertEqual(outline['source_coverage'], 'complete')
                    row, = outline['entries']
                    endpoint(row, source, path, 'known', 'function', None, b'function known() { return thing; }')

    def test_javascript_outline_keeps_invalid_and_valid_trivia_distinct(self):
        invalid = {
            'duplicate-attributes': 'import value from "local" with { type: "json", type: "text" };',
            'escaped-attributes': r'import value from "local" with { type: "json", "ty\u0070e": "text" };',
            'duplicate-surrogate': r'import value from "local" with { "\uD800": "x", "\ud800": "y" };',
            'numeric-import-attribute': 'import value from "local" with { "type": 1 };',
            'computed-import-attribute': 'import value from "local" with { ["type"]: "json" };',
            'unbraced-using': 'if (ready) using value = open();',
            'case-using': 'switch (mode) { case 1: using value = open(); break; }',
            'label-using': 'label: using value = open();',
            'loop-using': 'while (ready) using value = open();',
            'with-using': 'with (object) using value = open();',
            'word-joiner-before': '\u2060const value = 1;',
            'word-joiner-between': 'const\u2060value = 1;',
        }
        valid = {
            'distinct-attributes': 'import value from "local" with { type: "json", mode: "text" };',
            'distinct-surrogates': r'import value from "local" with { "\uD800": "x", "\uD801": "y" };',
            'block-using': 'if (ready) { using value = open(); }',
            'for-of-using': 'for (using value of values) {}',
            'using-identifier': 'if (ready) using\r\nvalue = open();',
            'word-joiner-inside-token': '/* \u2060 */ const value = "\u2060";',
            'next-line-trivia': '\u0085const value = 1;',
        }
        snippet = b'function known() {}'
        start = '// café 梨 🎛\r\nexport '.encode() + snippet + b'\r\n'
        with Stdio(self.binary, self.left) as server:
            for case, tail in (invalid | valid).items():
                with self.subTest(case=case):
                    folder = self.left / case
                    folder.mkdir()
                    path = f'{case}/item.js'
                    source = start + tail.encode() + b'\r\n'
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    directory = json.loads(subprocess.check_output(
                        [self.binary, 'outline-directory', case, '--root', self.left], timeout=15))
                    self.assertEqual(directory, server.call('outline_directory', dict(path=case)))
                    self.assertEqual(directory['source_coverage'], outline['source_coverage'])
                    self.assertEqual(directory['entries'], outline['entries'])
                    if case in invalid:
                        self.assertEqual((outline['status'], outline['source_coverage'], outline['entries']),
                                         ('invalid', 'partial', []))
                    else:
                        self.assertEqual((outline['status'], outline['source_coverage']), ('resolved', 'complete'))
                        row, = outline['entries']
                        endpoint(row, source, path, 'known', 'function', None, snippet)

    def test_callable_class_fields(self):
        source = ('// café 梨 🎛\r\n'
                  'class Cart { total = () => 42; data = 1; factory = make(() => 1); '
                  'object = { cb: () => 1 }; choice = yes ? () => 1 : () => 2; '
                  '[dynamic] = () => 1; method() {} }\r\n'
                  'class Other { total = (function* () { yield 7; }); regular = function () { return 1; }; }\r\n'
                  'function outer() { class Nested { hidden = () => 1; } }\r\n').encode()
        env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(self.left.parent / 'field-cache'), ASTROGRAPH_NO_CACHE='0')
        with Stdio(self.binary, self.left, env) as server:
            for mode in ('js', 'jsx', 'ts', 'tsx'):
                with self.subTest(mode=mode):
                    path = f'cart.{mode}'
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    self.assertEqual([row['name'] for row in outline['entries']],
                                     ['Cart', 'total', 'method', 'Other', 'total', 'regular', 'outer'])
                    rows = [row for row in outline['entries'] if row['name'] == 'total']
                    self.assertEqual(len(rows), 2)
                    endpoint(rows[0], source, path, 'total', 'method', 'Cart', b'total = () => 42')
                    endpoint(rows[1], source, path, 'total', 'method', 'Other', b'total = (function* () { yield 7; })')
                    regular, = [row for row in outline['entries'] if row['name'] == 'regular']
                    endpoint(regular, source, path, 'regular', 'method', 'Other', b'regular = function () { return 1; }')
                    result = server.call('find_declaration', dict(path=path, name='total'))
                    cli = json.loads(subprocess.check_output([self.binary, 'find-declaration', path, 'total', '--root', self.left], env=env))
                    self.assertEqual(result, cli)
                    self.assertEqual(result['match_count'], 2)
                    self.assertEqual([hit['excerpt'] for hit in result['hits']],
                                     ['total = () => 42', 'total = (function* () { yield 7; })'])
                    for name in ('data', 'factory', 'object', 'choice', 'dynamic', 'hidden'):
                        self.assertEqual(server.call('find_declaration', dict(path=path, name=name))['match_count'], 0)
                    for search_mode, query in (('declarations', 'total'), ('symbols', 'tota')):
                        args = dict(query=query, mode=search_mode, include=path)
                        self.check_field_search(server, env, args)
                    selections = server.call('search_code', dict(query='total', mode='selections', include=path))
                    self.assertEqual(len(selections), 2)
                    for selection, row in zip(selections, rows, strict=True):
                        self.assertEqual(server.read(selection['handle']).excerpt,
                                         source[row['start_byte']:row['end_byte']])
                    (self.left / path).write_bytes(source.replace(b'42', b'43'))
                    for selection in selections:
                        stale = server.call('read_selected', dict(handle=selection['handle']))
                        self.assertEqual(stale['status'], 'stale')
                        self.assertNotIn('excerpt', stale)

    def check_field_search(self, server, env, args):
        path, mode = args['include'], args['mode']
        command = [self.binary, 'search', args['query'], '--mode', mode,
                   '--include', path, '--root', self.left]
        scanned = json.loads(subprocess.check_output(command, env=dict(env, ASTROGRAPH_NO_CACHE='1')))
        self.assertEqual(scanned['match_count'], 2)
        # Isolate the filtered cold read from both MCP and explicit preparation.
        for stage, stats in [('cold', b'parsed=1 reused=0'), ('prepared', b'parsed=0 reused=1')]:
            cache = self.left.parent / f'{path}-{mode}-{stage}'
            run_env = dict(env, ASTROGRAPH_CACHE_DIR=str(cache), ASTROGRAPH_INDEX_STATS='1')
            self.assertFalse(cache.exists())
            if stage == 'prepared':
                subprocess.run([self.binary, 'prepare-index', '--root', self.left],
                               env=run_env, check=True, capture_output=True, timeout=30)
            result = subprocess.run(command, env=run_env, check=True, capture_output=True, timeout=15)
            self.assertIn(stats, result.stderr)
            self.assertEqual(json.loads(result.stdout), scanned)
        self.assertEqual(scanned, server.result('search_code', args)['structuredContent'])

    def test_typed_callable_field_wrappers(self):
        for mode in ('jsx', 'tsx'):
            path = f'view.{mode}'
            data = (b'class View { renderRow = () => <button onClick={() => 1} />; '
                    b'element = <button onClick={() => 2} />; }')
            (self.left / path).write_bytes(data)
            owner, handler = self.cli(path)['entries']
            self.assertEqual(owner['name'], 'View')
            endpoint(handler, data, path, 'renderRow', 'method', 'View',
                     b'renderRow = () => <button onClick={() => 1} />')
        for mode in ('ts', 'tsx'):
            with self.subTest(mode=mode):
                path = f'wrapped.{mode}'
                source = ('// café 🎛\r\nclass Wrapped {\r\n'
                          '  total = ((() => 1) as () => number) satisfies () => number;\r\n'
                          '  build = (function<T>(value: T) { return value; })<number>;\r\n'
                          '}\r\n').encode()
                (self.left / path).write_bytes(source)
                rows = self.cli(path)['entries']
                fields = [row for row in rows if row['kind'] == 'method']
                self.assertEqual(len(fields), 2)
                endpoint(fields[0], source, path, 'total', 'method', 'Wrapped',
                         b'total = ((() => 1) as () => number) satisfies () => number')
                endpoint(fields[1], source, path, 'build', 'method', 'Wrapped',
                         b'build = (function<T>(value: T) { return value; })<number>')

    def test_instantiated_callable_bindings_keep_outline_spans(self):
        callable_bindings = (
            ('identity', b'identity = (function<T>(value: T) { return value; })<number>'),
            ('arrow', b'arrow = (<T,>(input: T) => input)<string>'),
        )
        source = ('// café 梨 🎛\r\n'.encode() + b'export const ' + callable_bindings[0][1] +
                  b';\r\nexport const existing = factory<number>;\r\nexport const ' +
                  callable_bindings[1][1] + b';\r\n')
        with Stdio(self.binary, self.left) as server:
            for mode in ('ts', 'tsx'):
                with self.subTest(mode=mode):
                    path = f'{mode}/callables.{mode}'
                    (self.left / mode).mkdir()
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    self.assertEqual(outline['source_coverage'], 'complete')
                    self.assertEqual(outline['entry_count'], len(callable_bindings))
                    for row, (name, snippet) in zip(outline['entries'], callable_bindings, strict=True):
                        endpoint(row, source, path, name, 'function', None, snippet)
                    directory = json.loads(subprocess.check_output(
                        [self.binary, 'outline-directory', mode, '--root', self.left], timeout=15))
                    self.assertEqual(directory, server.call('outline_directory', dict(path=mode)))
                    self.assertEqual(directory['source_coverage'], 'complete')
                    self.assertEqual(directory['entries'], outline['entries'])

    def test_typescript_using_bindings_keep_exact_spans(self):
        cases = {
            'ordinary-using.ts': (
                'const using = 1;\r\n'
                'function f(using: number) { if (using) using = 3; return (using); }\r\n'
                'export function good() {}\r\n',
                [('using', 2, b'using = 1')]),
            'resources.ts': (
                'using resource = makeResource();\r\nawait using next = makeNext();\r\n',
                [('resource', 2, b'resource = makeResource()'), ('next', 3, b'next = makeNext()')]),
            'typed-resources.ts': (
                'using resource: Resource = makeResource();\r\n'
                'await /* safe */ using next: Readable<string> = makeNext();\r\n',
                [('resource', 2, b'resource: Resource = makeResource()'),
                 ('next', 3, b'next: Readable<string> = makeNext()')]),
            'combined-resources.ts': (
                'await /* prefix */ using resource: Readable<string> = open();\r\n'
                'using /* bind */ second: { ready: boolean } = open(), third: Readable<string> = open();\r\n',
                [('resource', 2, b'resource: Readable<string> = open()'),
                 ('second', 3, b'second: { ready: boolean } = open()'),
                 ('third', 3, b'third: Readable<string> = open()')]),
        }
        with Stdio(self.binary, self.left) as server:
            for path, (code, expected) in cases.items():
                source = ('// café 🎛\r\n' + code).encode()
                (self.left / path).write_bytes(source)
                for name, line, excerpt in expected:
                    with self.subTest(path=path, name=name):
                        lookup = json.loads(subprocess.check_output(
                            [self.binary, 'find-declaration', path, name, '--root', self.left], timeout=15))
                        self.assertEqual(lookup, server.call('find_declaration', dict(path=path, name=name)))
                        hit, = lookup['hits']
                        first = source.index(excerpt)
                        self.assertEqual(hit, dict(path=path, excerpt=excerpt.decode(),
                                                   start_line=line, end_line=line,
                                                   start_byte=first, end_byte=first + len(excerpt)))
                outline = self.cli(path)
                self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                self.assertEqual(outline['source_coverage'], 'complete')
                self.assertEqual([row['name'] for row in outline['entries']],
                                 ['f', 'good'] if path == 'ordinary-using.ts' else [])

    def test_using_before_a_line_terminator_can_remain_an_identifier(self):
        with Stdio(self.binary, self.left) as server:
            for path, prefix in [('split.ts', b'using'), ('split-await.ts', b'await using')]:
                with self.subTest(path=path):
                    source = prefix + b'\r\na: Resource = getResource();\r\nexport function good() {}\r\n'
                    (self.left / path).write_bytes(source)
                    outline = self.cli(path)
                    self.assertEqual(outline, server.call('outline_file', dict(path=path)))
                    self.assertEqual(outline['source_coverage'], 'complete')
                    row, = outline['entries']
                    endpoint(row, source, path, 'good', 'function', None, b'function good() {}')
                    lookup = json.loads(subprocess.check_output(
                        [self.binary, 'find-declaration', path, 'a', '--root', self.left], timeout=15))
                    self.assertEqual(lookup, server.call('find_declaration', dict(path=path, name='a')))
                    self.assertEqual((lookup['status'], lookup['source_coverage'], lookup['hits']),
                                     ('missing', 'complete', []))

    def test_frozen_shared_declaration_projections(self):
        # The hosted native entry point must exercise both query-backed migrations.
        self.test_python_checked_projections_with_decorators_and_duplicate_owners()
        self.test_csharp_checked_projections_with_nested_classes_and_overloads()
        fixture = json.loads((Path(__file__).resolve().parents[1] /
                              'openspec/changes/share-symbol-declaration-extraction/cases.json').read_text())
        for path, source in fixture['sources'].items():
            (self.left / path).write_bytes(source.encode())
        with Stdio(self.binary, self.left) as server:
            for path, expected in fixture['outlines'].items():
                for value in (self.cli(path), server.call('outline_file', dict(path=path))):
                    self.assertEqual(value['entries'], expected)
                    self.assertEqual(value['entry_count'], len(expected))
                    self.assertEqual(value['source_coverage'], 'complete')
                    data = fixture['sources'][path].encode()
                    for row in value['entries']:
                        snippet = data[row['start_byte']:row['end_byte']]
                        endpoint(row, data, path, row['name'], row['kind'], row['parent'], snippet)
                        wrong = dict(row, start_byte=row['start_byte'] + 1)
                        with self.assertRaises(AssertionError):
                            endpoint(wrong, data, path, row['name'], row['kind'], row['parent'], snippet)
            for name, expected in fixture['searches'].items():
                path = expected['path']
                known = json.loads(subprocess.check_output(
                    [self.binary, 'find-declaration', path, name, '--root', self.left], timeout=15))
                self.assertEqual(known, server.call('find_declaration', dict(path=path, name=name)))
                self.assertEqual(known['hits'], expected['hits'])
                self.assertEqual(known['match_count'], expected['match_count'])
                # Separate cache per query: disabled, cold, then a confirmed warm lookup.
                cache = self.left.parent / ('cache-' + name)
                for pass_index in range(3):
                    env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache),
                               ASTROGRAPH_NO_CACHE='1' if pass_index == 0 else '0',
                               ASTROGRAPH_INDEX_STATS='1')
                    result = subprocess.run([self.binary, 'search', name, '--mode', 'declarations',
                                             '--include', path, '--root', self.left],
                                            env=env, capture_output=True, check=True, timeout=15)
                    value = json.loads(result.stdout)
                    self.assertEqual(value['hits'], expected['hits'])
                    self.assertEqual(value['match_count'], expected['match_count'])
                    self.assertEqual(value['source_coverage'], 'complete')
                    if path.endswith('.ts') and pass_index == 2:
                        self.assertIn(b'parsed=0 reused=1', result.stderr)
                    with Stdio(self.binary, self.left, env=dict(env, ASTROGRAPH_INDEX_STATS='0')) as cached:
                        wire = cached.result('search_code', dict(query=name, mode='declarations', include=path))
                        self.assertEqual(wire['structuredContent'], value)
        print('PASS frozen TS/Python CLI/MCP source, scope, and disabled/cold/warm lookup')
        # The existing hosted native entry point also exercises the newly
        # advertised language with the exact native executable supplied to it.
        from test_zig_declarations import ZigDeclarations
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ZigDeclarations)
        for case in suite:
            case.binary = self.binary
        result = unittest.TestResult()
        suite.run(result)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        self.assertGreater(result.testsRun, 0)
        self.assertFalse(result.skipped, result.skipped)
        print('PASS Zig CLI/MCP ownership, bytes, preparation, stale edit, and negative controls')
        from test_rust_declarations import RustDeclarations
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(RustDeclarations)
        for case in suite:
            case.binary = self.binary
        result = unittest.TestResult()
        suite.run(result)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        self.assertGreater(result.testsRun, 0)
        self.assertFalse(result.skipped, result.skipped)
        print('PASS Rust CLI/MCP ownership, bytes, preparation, stale edit, pinned method, and negative controls')
        self.test_callable_class_fields()
        self.test_typed_callable_field_wrappers()
        print('PASS JS/JSX/TS/TSX callable fields, wrappers, exclusions, preparation and stale reads')


    def test_outline_then_exact_source_and_live_ownership(self):
        fixtures = {
            '[id].ts': ("// café 梨 🍐\r\n".encode(), b'function top() { function nested() {} }',
                        b'class Alpha { same() { return 1; } }', b'same() { return 1; }',
                        b'class Beta { same() { return 2; } }', b'same() { return 2; }'),
            'two.py': ("# café 梨 🍐\r\n".encode(), b'def top():\r\n    def nested(): pass',
                       b'class Alpha:\r\n    def same(self): return 1', b'def same(self): return 1',
                       b'class Beta:\r\n    def same(self): return 2', b'def same(self): return 2'),
        }
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for path, (prefix, top, alpha, first, beta, second) in fixtures.items():
                original = prefix + b'\r\n'.join((top, alpha, beta)) + b'\r\n'
                for root in (self.left, self.right):
                    (root / path).write_bytes(original)
                def check(server, root, data, method='same'):
                    value = server.call('outline_file', dict(path=path))
                    self.assertEqual(value, self.cli(path, root))
                    self.assertEqual((value['status'], value['source_coverage'], value['entry_count']),
                                     ('resolved', 'complete', 5))
                    labels = [('top', 'function', None, top), ('Alpha', 'class', None, alpha),
                              (method, 'method', 'Alpha', first.replace(b'same', method.encode())),
                              ('Beta', 'class', None, beta), ('same', 'method', 'Beta', second)]
                    for row, (name, kind, parent, text) in zip(value['entries'], labels, strict=True):
                        if name == 'Alpha':
                            text = text.replace(b'same', method.encode())
                        endpoint(row, data, path, name, kind, parent, text)
                        opened = server.call('read_source', dict(path=path, start_line=row['start_line'],
                                                                  end_line=row['end_line']))
                        lines = data.splitlines(keepends=True)
                        expected = b''.join(lines[row['start_line'] - 1:row['end_line']])
                        self.assertEqual(opened['status'], 'current')
                        self.assertEqual(opened['excerpt'].encode(), expected)
                        self.assertEqual(opened['start_byte'], sum(map(len, lines[:row['start_line'] - 1])))
                        self.assertEqual(opened['end_byte'], opened['start_byte'] + len(expected))
                    return value
                before = check(left, self.left, original)
                check(right, self.right, original)
                wrong = deepcopy(before['entries'][2])
                wrong['parent'] = 'Beta'
                with self.assertRaises(AssertionError):
                    endpoint(wrong, original, path, 'same', 'method', 'Alpha', first)
                moved = (b'// shift\r\n' if path.endswith('ts') else b'# shift\r\n') + original.replace(first, first.replace(b'same', b'renamed'))
                (self.left / path).write_bytes(moved)
                after = check(left, self.left, moved, 'renamed')
                self.assertNotEqual(before['entries'], after['entries'])
                self.assertEqual(check(right, self.right, original), before)

    def test_parser_subset_and_exact_spans(self):
        function = b'async function* top() { yield 1; }'
        arrow = b'arrow = () => 1'
        assigned = b'assigned = function inner() {}'
        method = b'static same() { function nested() {} }'
        private = b'#same() {}'
        quoted = b'"quoted"() {}'
        getter = b'get value() { return 1; }'
        constructor = b'constructor() {}'
        cls = b'class Alpha { ' + b' '.join((method, private, quoted, getter, constructor)) + b' field = () => 1; [key]() {} }'
        javascript = (b'// multibyte ' + '梨'.encode() + b'\r\nexport ' + function +
                      b'\r\nexport const ' + arrow + b', ' + assigned + b';\r\nexport default ' + cls +
                      b'\r\nif (true) { function conditional() {} }\r\n')
        labels = [('top', 'function', None, function), ('arrow', 'function', None, arrow),
                  ('assigned', 'function', None, assigned), ('Alpha', 'class', None, cls),
                  ('same', 'method', 'Alpha', method), ('#same', 'method', 'Alpha', private),
                  ('quoted', 'method', 'Alpha', quoted), ('value', 'method', 'Alpha', getter),
                  ('constructor', 'method', 'Alpha', constructor),
                  ('field', 'method', 'Alpha', b'field = () => 1')]
        with Stdio(self.binary, self.left) as server:
            extensions = ('js', 'jsx', 'mjs', 'cjs', 'ts', 'tsx', 'mts', 'cts', 'TsX', 'CTS')
            for index, ext in enumerate(extensions):
                path = f'écran{index}.{ext}'
                # CommonJS cannot contain module exports.
                data = javascript.replace(b'export default ', b'').replace(b'export ', b'') if ext.lower() == 'cjs' else javascript
                (self.left / path).write_bytes(data)
                value = self.cli(path)
                self.assertEqual(value, server.call('outline_file', dict(path=path)))
                self.assertEqual(value['status'], 'resolved', (path, value))
                self.assertEqual(value['entry_count'], len(labels), value)
                for row, label in zip(value['entries'], labels, strict=True):
                    endpoint(row, data, path, *label)
            path = 'decorated.py'
            top = b'async def top():\r\n    def nested(): pass'
            method = b'async def same(self):\r\n        return 1'
            cls = b'class Alpha:\r\n    @decorator\r\n    ' + method + b'\r\n    class Nested:\r\n        def excluded(self): pass'
            data = '# 梨\r\n'.encode() + b'@decorator\r\n' + top + b'\r\n@decorator\r\n' + cls + b'\r\n'
            (self.left / path).write_bytes(data)
            value = self.cli(path)
            self.assertEqual(value, server.call('outline_file', dict(path=path)))
            labels = [('top', 'function', None, top), ('Alpha', 'class', None, cls),
                      ('same', 'method', 'Alpha', method)]
            for row, label in zip(value['entries'], labels, strict=True):
                endpoint(row, data, path, *label)
            # Full source limit is inclusive and enforced by existing source access.
            (self.left / 'boundary.py').write_bytes(b' ' * (512 * 1024))
            self.assertEqual(self.cli('boundary.py')['status'], 'resolved')
            # Defaults also bound a long outline; quoted names expand twice in MCP.
            names = [f'method{i}' + 'x' * 180 for i in range(110)]
            data = ('class Many { ' + ' '.join('"' + n + '\\n"() {}' for n in names) + ' }').encode()
            (self.left / 'long.ts').write_bytes(data)
            for mcp in (False, True):
                wire = server.result('outline_file', dict(path='long.ts')) if mcp else self.cli('long.ts')
                self.assertLessEqual(encoded(wire), 16384)
                result = json.loads(wire['content'][0]['text']) if mcp else wire
                self.assertEqual(result['entry_count'], 111)
                self.assertEqual(result['source_coverage'], 'partial')
                self.assertTrue(result['budget_truncated'])
                self.assertEqual([r['name'] for r in result['entries'][1:]],
                                 [n + '\n' for n in names[:len(result['entries']) - 1]])

    def test_mixed_case_extensions_and_transparent_callable_bindings(self):
        # Each wrapper preserves the callable binding's full declarator span.
        expressions = (
            ('parenthesized', b'parenthesized = ((() => 1))'),
            ('asserted', b'asserted = (function inner() {}) as () => void'),
            ('angle', b'angle = <() => number>(() => 1)'),
            ('satisfied', b'satisfied = (() => 1) satisfies () => number'),
            ('nonnull', b'nonnull = (() => 1)!'),
            ('nested', b'nested = (((() => 1) satisfies () => number) as () => number)!'),
        )
        data = ('// 梨\r\n'.encode() + b'export const ' +
                b', '.join(snippet for _, snippet in expressions) +
                b', scalar = (1 as number)!, called = (() => 1)();\r\n')
        with Stdio(self.binary, self.left) as server:
            for index, ext in enumerate(('ts', 'TS', 'mTs', 'CtS')):
                path = f'wrapped{index}.' + ext
                (self.left / path).write_bytes(data)
                value = self.cli(path)
                self.assertEqual(value, server.call('outline_file', dict(path=path)))
                self.assertEqual(value['status'], 'resolved', value)
                self.assertEqual(value['entry_count'], len(expressions))
                for row, (name, snippet) in zip(value['entries'], expressions, strict=True):
                    endpoint(row, data, path, name, 'function', None, snippet)
                    opened = server.call('read_source', dict(path=path,
                        start_line=row['start_line'], end_line=row['end_line']))
                    self.assertEqual(opened['status'], 'current')
                    self.assertEqual(opened['excerpt'].encode(), data.splitlines(keepends=True)[1])
            for ext, source, snippet in (
                ('Js', b'const wrapped = ((() => 1));\n', b'wrapped = ((() => 1))'),
                ('Py', b'def wrapped(): return 1\n', b'def wrapped(): return 1'),
            ):
                path = 'plain.' + ext
                (self.left / path).write_bytes(source)
                value = self.cli(path)
                self.assertEqual(value, server.call('outline_file', dict(path=path)))
                row, = value['entries']
                endpoint(row, source, path, 'wrapped', 'function', None, snippet)

    def test_long_owners_respect_early_output_bound(self):
        owner = 'Fruit' * 600
        python = f'class {owner}:\n' + ''.join(f'    def method{i}(self): pass\n' for i in range(60))
        escaped = r'\u0046ruit' * 600
        javascript = f'class {escaped} {{\n' + ''.join(f'    method{i}() {{}}\n' for i in range(60)) + '}\n'
        cases = [('owners.py', python)] + [(f'owners.{ext}', javascript)
                                          for ext in ('js', 'jsx', 'ts', 'tsx')]
        for path, data in cases:
            with self.subTest(path=path):
                (self.left / path).write_text(data)
                with Stdio(self.binary, self.left) as server:
                    for budget in (320, 100000):
                        cli = self.cli(path, max_result_bytes=budget, limit=1000)
                        wire = server.result('outline_file', dict(path=path, max_result_bytes=budget, limit=1000))
                        mcp = json.loads(wire['content'][0]['text'])
                        for value, size in ((cli, encoded(cli)), (mcp, encoded(wire))):
                            self.assertLessEqual(size, min(budget, 65536))
                            self.assertEqual(value['entry_count'], 61)
                            self.assertTrue(value['budget_truncated'])
                            self.assertEqual(value['source_coverage'], 'partial')
                            if budget == 320:
                                self.assertEqual(value['entries'], [])
                            else:
                                self.assertEqual(value['entries'][0]['name'], owner)
                                self.assertEqual([row['name'] for row in value['entries'][1:]],
                                                 [f'method{i}' for i in range(len(value['entries']) - 1)])
                                self.assertTrue(all(row['parent'] == owner for row in value['entries'][1:]))

    def test_statuses_bounds_and_recovery(self):
        fixtures = {'empty.ts': b'// empty\n', 'empty.py': b'# empty\n', 'broken.ts': b'function (',
                    'broken.py': b'def x(:', 'other.go': b'fn x() {}', 'invalid.ts': b'\xff',
                    'nul.ts': b'\0', 'large.ts': b' ' * (512 * 1024 + 1), 'ignored.ts': b'function x() {}'}
        for path, data in fixtures.items():
            (self.left / path).write_bytes(data)
        (self.left / '.ignore').write_text('ignored.ts\n')
        (self.left / 'link.ts').symlink_to(self.right / 'empty.ts')
        with Stdio(self.binary, self.left) as server:
            for path, status in [('empty.ts', 'resolved'), ('empty.py', 'resolved'),
                                 ('broken.ts', 'invalid'), ('broken.py', 'invalid'), ('other.go', 'unsupported'),
                                 *[(p, 'unavailable') for p in ('invalid.ts', 'nul.ts', 'large.ts', 'ignored.ts',
                                   'missing.ts', 'link.ts', '../right/empty.ts', str(self.right / 'empty.ts'))]]:
                value = server.call('outline_file', dict(path=path))
                self.assertEqual(value, self.cli(path))
                self.assertEqual(value['status'], status, path)
                self.assertEqual(value['entries'], [])
                self.assertEqual(value['source_coverage'], 'complete' if status == 'resolved' else 'partial')
            data = ''.join(f'function pear{i}() {{}}\n' for i in range(12)).encode()
            bounded_path = 'many "梨".ts'
            (self.left / bounded_path).write_bytes(data)
            full = self.cli(bounded_path, limit=10)
            self.assertEqual(full['entry_count'], 12)
            self.assertEqual(len(full['entries']), 10)
            self.assertEqual(full['source_coverage'], 'partial')
            for limit in (1, 5, 10):
                value = self.cli(bounded_path, limit=limit)
                self.assertEqual(value, server.call('outline_file', dict(path=bounded_path, limit=limit)))
                self.assertEqual(value['entries'], full['entries'][:limit])
                self.assertTrue(value['entries_omitted'])
            for mcp in (False, True):
                call = (lambda **args: server.result('outline_file', dict(path=bounded_path, **args))) if mcp else (lambda **args: self.cli(bounded_path, **args))
                wire = call()
                exact = encoded(wire)
                self.assertEqual(call(max_result_bytes=exact), wire)
                for budget in (320, exact - 1):
                    bounded = call(max_result_bytes=budget)
                    self.assertLessEqual(encoded(bounded), budget)
                    value = json.loads(bounded['content'][0]['text']) if mcp else bounded
                    self.assertEqual(value['source_coverage'], 'partial')
                    self.assertTrue(value['budget_truncated'])
                    self.assertEqual(value['entries'], self.cli(bounded_path)['entries'][:len(value['entries'])])
            for args in (dict(limit=0), dict(limit=1001), dict(limit=True), dict(max_result_bytes=319), dict(path='')):
                with self.assertRaises(ValueError):
                    server.call('outline_file', dict(path=bounded_path) | args)
            self.assertEqual(server.call('outline_file', dict(path='empty.ts'))['status'], 'resolved')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--binary']:
        if len(sys.argv) < 3 or not Path(sys.argv[2]).is_file():
            raise SystemExit('--binary requires an existing executable')
        FileOutlineTests.binary = Path(sys.argv[2]).resolve(strict=True)
        del sys.argv[1:3]
    unittest.main()
