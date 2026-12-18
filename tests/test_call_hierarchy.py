"""Public MCP caller regressions; original fixtures are separate from Express."""
import json
import copy
import errno
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
from mcp_client import initialize

# None means no binary was supplied by the environment or native_stdio.py.
BINARY = Path(os.environ['ASTROGRAPH_BINARY']).resolve() if 'ASTROGRAPH_BINARY' in os.environ else None
FIXTURES = Path(__file__).resolve().parents[1] / 'benchmarks/jcodemunch-matched/direct-callers/fixtures'


class Client:
    def __init__(self, command, root, env=None):
        self.process = subprocess.Popen(command, cwd=root, env=env, text=True,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL)
        self.process.text_mode = True
        initialize(self.process)

    def call(self, name='get_call_hierarchy', **arguments):
        p = self.process
        p.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                                 'params': {'name': name, 'arguments': arguments}}) + '\n')
        p.stdin.flush()
        return json.loads(p.stdout.readline())

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=30)
        self.process.stdout.close()


def consume(reply):
    """The same field access is used for both services; no response translation."""
    result = json.loads(reply['result']['content'][0]['text'])
    symbol = result['symbol']
    callers = result['callers']
    assert isinstance(symbol['name'], str)
    assert result['direct_caller_count'] == len(callers)
    for caller in callers:
        assert isinstance(caller['name'], str)
        assert isinstance(caller['file'], str)
        assert isinstance(caller['call_lines'], list)
    return result


def exact(site, root):
    data = (root / site['path']).read_bytes()
    start, end = site['start_byte'], site['end_byte']
    assert data[start:end] == site['excerpt'].encode()
    assert site['start_line'] == data[:start].count(b'\n') + 1
    assert site['end_line'] == data[:end-1].count(b'\n') + 1


class CallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global BINARY
        if BINARY is None:
            root = Path(__file__).resolve().parents[1]
            subprocess.run(['cargo', 'build', '--locked'], cwd=root, check=True)
            BINARY = root / 'target/debug/astrograph'

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='callers é ')
        self.root = Path(self.temp.name).resolve()
        (self.root / '.git').mkdir()
        for path in FIXTURES.iterdir():
            (self.root / path.name).write_bytes(path.read_bytes())
        self.client = Client([str(BINARY), 'serve', '--root', str(self.root)], self.root)

    def tearDown(self):
        self.client.close()
        self.temp.cleanup()

    def request(self, symbol='target.ts::encode#function', **overrides):
        return self.client.call(**dict(repo=str(self.root), symbol_id=symbol,
                                       direction='callers', depth=1, format='json') | overrides)

    def test_hierarchy_live_edit_parity(self):
        target = self.root / 'a.ts'
        target.write_bytes(b'export function work() { return 7 }\r\n')
        (self.root / 'b.ts').write_bytes(
            b'import { work } from "./a"\r\nexport function run() { return work() }\r\n')

        def cli(*args):
            return json.loads(subprocess.check_output([BINARY, *args, '--root', self.root]))

        symbol = 'a.ts::work#function'
        caller, = consume(self.request(symbol))['callers']
        self.assertEqual(caller['id'], 'b.ts::run#function')
        site, = caller['call_sites']
        self.assertEqual((site['path'], site['excerpt']), ('b.ts', 'work()'))
        exact(site, self.root)

        callee, = cli('direct-callees', caller['id'])['callees']
        self.assertEqual(callee['call_site'], site)
        destination = callee['destination']
        self.assertEqual((destination['path'], destination['excerpt']),
                         ('a.ts', 'function work() { return 7 }'))
        exact(destination, self.root)
        reference, = cli('find-references', 'a.ts', 'work')['references']
        use = reference['site']
        self.assertEqual((use['path'], use['start_byte'], use['excerpt']),
                         ('b.ts', site['start_byte'], 'work'))
        exact(use, self.root)

        with target.open('ab') as stream:
            stream.write(b'function outer() { function work() {} }\n')
        self.assertEqual(self.request(symbol)['error']['message'],
                         'selected function is absent or ambiguous')

    def test_repeated_workspace_export_evidence(self):
        fixture = (Path(__file__).resolve().parents[1] / 'openspec/changes/archive/'
                   '2026-12-07-verify-local-workspace-package-export/baseline.json')
        baseline = json.loads(fixture.read_text())
        for name, source in baseline['sources'].items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source, encoding='utf-8')
        link = self.root / 'node_modules/@astrograph-fixture/quote'
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(self.root / 'packages/quote', target_is_directory=True)
        manifest = self.root / 'packages/quote/package.json'
        source = baseline['retargeted_manifest']
        exports = '{\r\n    "./pricing": "./src/retargeted.js"\r\n  }'
        source = source.replace('  "exports":', '  "description": "' + 'é' * 3000 + '",\n  "exports":')
        source = source.replace('\n', '\r\n')
        manifest.write_bytes(source.encode())
        entry = self.root / 'entry.js'
        entry.write_text(entry.read_text().replace('quote(2.5)', ' + '.join(['quote(2.5)'] * 45)))
        target = 'packages/quote/src/retargeted.js'
        def cli(*args):
            return json.loads(subprocess.check_output([str(BINARY), *args, '--root', str(self.root)]))
        calls = cli('direct-callees', 'entry.js::submit#function')
        mcp = json.loads(self.client.call(repo=str(self.root), symbol_id='entry.js::submit#function',
                                         direction='callees')['result']['content'][0]['text'])
        self.assertEqual(calls['callees'], mcp['callees'])
        self.assertEqual(len(calls['callees']), 45)
        for row in calls['callees']:
            exact(row['call_site'], self.root)
            self.assertEqual(row['destination']['path'], target)
        raw = manifest.read_bytes()
        first = calls['callees'][0]['package_export']
        exact(first, self.root)
        self.assertEqual(first['excerpt'], source.rstrip())
        expected = raw.index(exports.encode())
        selection = calls['callees'][0]['selection']
        for row in calls['callees'][1:]:
            proof = row['package_export']
            exact(proof, self.root)
            self.assertEqual((proof['start_byte'], proof['end_byte']), (expected, expected + len(exports.encode())))
            self.assertEqual(row['selection'], selection)
        refs = cli('find-references', target, 'calculateQuote', '--max-result-bytes', '16384')
        self.assertGreater(refs['reference_count'], 2)
        self.assertTrue(refs['references_omitted'])
        self.assertEqual(refs['references'][0]['package_export']['excerpt'], source.rstrip())
        for row in refs['references'][1:]:
            exact(row['package_export'], self.root)
            self.assertEqual(row['package_export']['start_byte'], expected)
        reply = self.client.call('find_references', repo=str(self.root),
                                 symbol_id=f'{target}::calculateQuote#function')
        mcp_refs = json.loads(reply['result']['content'][0]['text'])
        self.assertGreater(mcp_refs['reference_count'], 2)
        self.assertTrue(mcp_refs['references_omitted'])
        self.assertLessEqual(len(json.dumps(reply['result'], ensure_ascii=False,
                                            separators=(',', ':')).encode()), 16384)
        self.assertEqual(mcp_refs['references'], refs['references'][:mcp_refs['reference_count']])
        for limit, count in ((4096, 0), (262144, 45)):
            cli_raw = subprocess.check_output([str(BINARY), 'find-references', target, 'calculateQuote',
                                               '--max-result-bytes', str(limit), '--root', str(self.root)])
            capped = self.client.call('find_references', repo=str(self.root), max_result_bytes=limit,
                                      symbol_id=f'{target}::calculateQuote#function')['result']
            self.assertLessEqual(len(cli_raw.rstrip(b'\n')), limit)
            self.assertLessEqual(len(json.dumps(capped, ensure_ascii=False, separators=(',', ':')).encode()), limit)
            cli_result = json.loads(cli_raw)
            self.assertEqual(cli_result['references'], json.loads(capped['content'][0]['text'])['references'])
            self.assertEqual(cli_result['reference_count'], count)
            self.assertEqual(cli_result['references_omitted'], count < 45)
            if count:
                self.assertEqual(refs['references'], cli_result['references'][:refs['reference_count']])
                for row in cli_result['references']:
                    exact(row['site'], self.root)
                    exact(row['package_export'], self.root)
        stale = cli('find-references', 'packages/quote/src/base.js', 'calculateQuote')
        self.assertFalse(any(row['site']['path'] == 'entry.js' for row in stale['references']))
        entry.write_text(baseline['sources']['entry.js'])
        single, = cli('direct-callees', 'entry.js::submit#function')['callees']
        self.assertEqual(single['package_export'], first)
        self.assertEqual(single['selection'], selection)

    def test_workspace_export_evidence_per_binding_and_current_checkout(self):
        manifest_path = 'packages/quote/package.json'
        base = 'packages/quote/src/base.js'
        active = 'packages/quote/src/retargeted.js'
        other = 'packages/quote/src/supplement.js'
        submit = 'entry.js::submit#function'
        entry = (
            "import { price as one, extra as two } from '@layout/quote/pricing';\n"
            "import { price as three } from '@layout/quote/supplement';\n"
            'export function submit() { return one() + two() + one() + two() + three() + three(); }\n'
        )

        def manifest(destination, ambiguous=False):
            mapping = (f'{{\r\n    "./pricing": "./src/{destination}.js",\r\n'
                       '    "./supplement": "./src/supplement.js"\r\n  }')
            prefix = ('{\r\n  "name": "@layout/quote",\r\n  "type": "module",\r\n  "description": "grøn",\r\n'
                      f'  "metadata": {{"exports": {mapping}}},\r\n  "exports": ')
            duplicate = f',\r\n  "exports": {mapping}' if ambiguous else ''
            return (prefix + mapping + duplicate + '\r\n}\r\n').encode(), (
                len(prefix.encode()), len((prefix + mapping).encode()))

        def install(root):
            (root / '.git').mkdir(exist_ok=True)
            (root / 'packages/quote/src').mkdir(parents=True)
            (root / 'package.json').write_text('{"workspaces":["packages/*"]}')
            (root / 'entry.js').write_text(entry)
            for path in (base, active, other):
                (root / path).write_text('export function price() { return 1; }\n'
                                         'export function extra() { return 2; }\n')
            link = root / 'node_modules/@layout/quote'
            link.parent.mkdir(parents=True)
            link.symlink_to('../../packages/quote', target_is_directory=True)
            (root / manifest_path).write_bytes(manifest('base')[0])

        def assert_proofs(rows, root, source, repeated_span, full_rows):
            for i, row in enumerate(rows):
                proof = row['package_export']
                self.assertEqual(proof['path'], manifest_path)
                exact(proof, root)
                span = (0, len(source.rstrip())) if i in full_rows else repeated_span
                self.assertEqual((proof['start_byte'], proof['end_byte']), span)

        def callees():
            return json.loads(self.client.call(repo=str(self.root), symbol_id=submit,
                                               direction='callees')['result']['content'][0]['text'])['callees']

        install(self.root)
        old_source, old_span = manifest('base')
        first_proofs = {0, 1, 4}
        assert_proofs(callees(), self.root, old_source, old_span, first_proofs)
        with tempfile.TemporaryDirectory(prefix='untouched workspace ') as temp:
            sibling = Path(temp).resolve()
            install(sibling)
            new_source, new_span = manifest('retargeted')
            (self.root / manifest_path).write_bytes(new_source)
            rows = callees()
            self.assertEqual([row['destination']['path'] for row in rows], [active] * 4 + [other] * 2)
            assert_proofs(rows, self.root, new_source, new_span, first_proofs)
            for path, name, count in ((active, 'price', 2), (active, 'extra', 2), (base, 'price', 0)):
                reply = self.client.call('find_references', repo=str(self.root),
                                         symbol_id=f'{path}::{name}#function')
                references = json.loads(reply['result']['content'][0]['text'])['references']
                self.assertEqual(len(references), count)
                assert_proofs(references, self.root, new_source, new_span, {0})
            saved = json.loads(subprocess.check_output([str(BINARY), 'direct-callees', submit,
                                                        '--root', str(sibling)]))['callees']
            self.assertEqual([row['destination']['path'] for row in saved], [base] * 4 + [other] * 2)
            assert_proofs(saved, sibling, old_source, old_span, first_proofs)
        ambiguous, _ = manifest('retargeted', ambiguous=True)
        (self.root / manifest_path).write_bytes(ambiguous)
        rows = callees()
        self.assertEqual(len(rows), 6)
        assert_proofs(rows, self.root, ambiguous, None, set(range(6)))
        reply = self.client.call('find_references', repo=str(self.root),
                                 symbol_id=f'{active}::price#function')
        references = json.loads(reply['result']['content'][0]['text'])['references']
        self.assertEqual(len(references), 2)
        assert_proofs(references, self.root, ambiguous, None, {0, 1})
        fake_exports = {'$serde_json::private::RawValue': json.dumps({'./pricing': './src/retargeted.js'})}
        (self.root / manifest_path).write_text(json.dumps({
            'name': '@layout/quote', 'type': 'module', 'exports': fake_exports,
        }))
        rows = callees()
        self.assertEqual([row['status'] for row in rows], ['unresolved'] * 6)
        for row in rows:
            self.assertNotIn('package_export', row)
            self.assertNotIn('destination', row)
        reply = self.client.call('find_references', repo=str(self.root),
                                 symbol_id=f'{active}::price#function')
        self.assertEqual(json.loads(reply['result']['content'][0]['text'])['references'], [])
        cli = json.loads(subprocess.check_output([str(BINARY), 'direct-callees', submit,
                                                  '--root', str(self.root)]))
        self.assertEqual(cli['callees'], rows)

    def test_self_import_respects_export_visibility(self):
        path = self.root / "self.ts"
        source = ("import { hidden as imported } from './self.ts';\n"
                  "function hidden() {}\n"
                  "function probe() { return imported(); }\n"
                  "function genuine() { return hidden(); }\n")
        path.write_text(source)
        def callers():
            result = consume(self.request("self.ts::hidden#function"))
            return {caller["name"] for caller in result["callers"]}
        self.assertEqual(callers(), {"genuine"})
        path.write_text(source.replace("function hidden", "export function hidden"))
        self.assertEqual(callers(), {"probe", "genuine"})

    def test_initialized_var_redeclaration_is_not_a_verified_target(self):
        path = self.root / 'redecl.js'
        path.write_text('function outer() {\n'
                        '  function chosen() {}\n'
                        '  var chosen;\n'
                        '  function caller() { chosen(); }\n'
                        '}\n')
        selected = 'redecl.js::chosen#function'
        self.assertEqual(consume(self.request(selected))['direct_caller_count'], 1)
        original = path.read_text()
        for declaration in ('var chosen = () => 1;',
                            'var {chosen} = {chosen: () => 1};',
                            'var [chosen] = [() => 1];'):
            with self.subTest(declaration=declaration):
                path.write_text(original.replace('var chosen;', declaration))
                result = consume(self.request(selected))
                self.assertEqual(result['direct_caller_count'], 0)
                self.assertEqual(result['coverage'], 'supported_subset')
        path.write_text(original)
        recovered = consume(self.request(selected))
        self.assertEqual([c['name'] for c in recovered['callers']], ['caller'])
        exact(recovered['callers'][0]['call_sites'][0], self.root)

    def test_iteration_assigned_var_is_not_a_verified_target(self):
        source = ('function outer() {\n'
                  '  function chosen() {}\n'
                  '  LOOP\n'
                  '  function caller() { chosen(); }\n'
                  '}\n')
        ordinary = ('var chosen;',
                    'for (const item of []) var chosen;',
                    'for (const item in {}) var chosen;',
                    'for (var chosen; false;) {}',
                    'for (let chosen of []) {}')
        assigned = ('for (var chosen of [() => 1]) {}',
                    'for (var chosen in { key: true }) {}',
                    'for (var [chosen] of [[() => 1]]) {}',
                    'for (var [chosen] in { key: true }) {}',
                    'for (var {length: chosen} in { key: true }) {}',
                    'for (var {value: chosen} of [{value: () => 1}]) {}',
                    'for (var {value: [chosen]} of [{value: [() => 1]}]) {}',
                    'for (var [...chosen] of [[]]) {}',
                    'for (var {...chosen} of [{}]) {}',
                    'for (const item of []) var chosen = () => 1;')
        path = self.root / 'redecl-loop.ts'
        selected = f'{path.name}::chosen#function'
        # Repeated edits exercise binding invalidation and recovery in one server.
        for loop in ordinary + assigned + ordinary:
            with self.subTest(loop=loop):
                path.write_text(source.replace('LOOP', loop))
                result = consume(self.request(selected))
                self.assertEqual(result['coverage'], 'supported_subset')
                self.assertEqual(result['skipped_files'], [])
                if loop in assigned:
                    self.assertEqual(result['callers'], [])
                    continue
                self.assertEqual([c['name'] for c in result['callers']], ['caller'])
                caller = result['callers'][0]
                self.assertEqual(caller['file'], path.name)
                self.assertEqual(len(caller['call_sites']), 1)
                site = caller['call_sites'][0]
                data = path.read_bytes()
                start = data.index(b'chosen();')
                self.assertEqual((site['path'], site['start_byte'], site['end_byte'],
                                  site['start_line'], site['end_line'], site['excerpt']),
                                 (path.name, start, start + len(b'chosen()'), 4, 4, 'chosen()'))
                exact(site, self.root)

    def test_wrapped_eval_skips_importer(self):
        (self.root / 'chosen.ts').write_text('export function chosen() {}\n')
        importer = self.root / 'eval-wrapper.ts'
        source = "import { chosen } from './chosen';\nfunction caller() { chosen(); }\n"
        importer.write_text(source)
        selected = 'chosen.ts::chosen#function'
        self.assertEqual(consume(self.request(selected))['direct_caller_count'], 1)
        importer.write_text(source + "eval('1');\n")
        skipped = consume(self.request(selected))
        self.assertEqual(skipped['coverage'], 'partial')
        self.assertIn('eval-wrapper.ts', skipped['skipped_files'])
        # These wrappers preserve the runtime identifier reference.
        for callee in ('(eval)', 'eval!', '(eval as any)',
                       '(eval satisfies any)', '(<any>eval)',
                       'eval<string>', '((eval as any)!)'):
            with self.subTest(callee=callee):
                importer.write_text(source + callee + "('1');\n")
                result = consume(self.request(selected))
                self.assertEqual(result['direct_caller_count'], 0)
                self.assertIn('eval-wrapper.ts', result['skipped_files'])
                self.assertIn('eval/with-containing files are skipped',
                              '; '.join(result['limits']))
        # Sequence and member calls are indirect eval; they do not change local scope.
        for callee in ('(0, eval)', 'globalThis.eval'):
            with self.subTest(indirect=callee):
                importer.write_text(source + callee + "('1');\n")
                result = consume(self.request(selected))
                self.assertEqual([c['name'] for c in result['callers']], ['caller'])
                self.assertNotIn('eval-wrapper.ts', result['skipped_files'])
                exact(result['callers'][0]['call_sites'][0], self.root)

    def test_escaped_declaration_has_the_same_local_and_imported_callers(self):
        (self.root / 'escaped.ts').write_text(
            r'export function \u0063hosen() {}' + '\nfunction local() { chosen(); }\n'
            'function aliased() { const alias = chosen; alias(); }\n'
            'function shadow(chosen) { chosen(); }\n'
            'function property(obj) { obj.chosen(); }\n')
        (self.root / 'escaped-importer.ts').write_text(
            "import { chosen as alias } from './escaped';\nfunction imported() { alias(); }\n")
        for selected in (r'escaped.ts::\u0063hosen#function', 'escaped.ts::chosen#function'):
            result = consume(self.request(selected))
            self.assertEqual({caller['name'] for caller in result['callers']},
                             {'local', 'aliased', 'imported'})
            self.assertEqual(result['coverage'], 'supported_subset')
            self.assertEqual({caller['file'] for caller in result['callers']},
                             {'escaped.ts', 'escaped-importer.ts'})
            for caller in result['callers']:
                for site in caller['call_sites']:
                    self.assertEqual(site['excerpt'],
                                     'chosen()' if caller['name'] == 'local' else 'alias()')
                    exact(site, self.root)

    def test_function_targets_exclude_mapped_parameter_bindings(self):
        path = self.root / 'mapped.cjs'
        selected = 'mapped.cjs::chosen#function'
        # In a sloppy function with simple parameters, arguments[0] and
        # the parameter/function declaration share one mutable binding.
        for parameters, prefix, directive, count in (
            ('chosen', '', '', 0),
            ('chosen, other', '', '', 0),
            ('chosen', '', '"use strict";', 1),
            ('chosen', '"use strict";\n', '', 1),
            ('chosen = null', '', '', 1),
            ('chosen, other = null', '', '', 1),
            ('chosen, ...rest', '', '', 1),
            ('{chosen}', '', '', 1),
            ('[chosen]', '', '', 1),
            ('value', '', '', 1),
            ('chosen', '', '', 0),
            ('value', '', '', 1),
        ):
            with self.subTest(parameters=parameters, prefix=prefix, directive=directive):
                source = (prefix + f'function outer({parameters}) {{ {directive}\n'
                          '  function chosen() {}\n'
                          '  arguments[0] = () => "replacement";\n'
                          '  function caller() { chosen(); }\n'
                          '}\n')
                path.write_text(source)
                result = consume(self.request(selected))
                self.assertEqual(result['coverage'], 'supported_subset')
                self.assertEqual(result['skipped_files'], [])
                self.assertEqual(result['direct_caller_count'], count)
                self.assertEqual([c['name'] for c in result['callers']],
                                 ['caller'] if count else [])
                for caller in result['callers']:
                    self.assertEqual(caller['file'], path.name)
                    site, = caller['call_sites']
                    data = source.encode()
                    start = data.index(b'chosen();')
                    line = data[:start].count(b'\n') + 1
                    self.assertEqual((site['path'], site['start_byte'], site['end_byte'],
                                      site['start_line'], site['end_line'], site['excerpt']),
                                     (path.name, start, start + len(b'chosen()'),
                                      line, line, 'chosen()'))
                    exact(site, self.root)

    def test_returned_class_field_is_not_a_factory_call(self):
        path = self.root / 'fields.ts'
        path.write_text('export function target() {}\n'
                        'function factory() {\n'
                        '  target();\n'
                        '  return class { value = target(); };\n'
                        '}\n')
        value = consume(self.request('fields.ts::target#function'))
        self.assertEqual([(c['name'], c['call_lines']) for c in value['callers']],
                         [('factory', [3])])
        site, = value['callers'][0]['call_sites']
        self.assertEqual((site['path'], site['excerpt'], site['start_byte'], site['end_byte']),
                         ('fields.ts', 'target()', 51, 59))
        exact(site, self.root)

    def test_static_field_and_computed_key_run_when_factory_creates_class(self):
        (self.root / 'fields.js').write_text(
            'function key() {}\n'
            'function factory() { return class { static x = key(); [key()] = key(); [key()]() {} }; }')
        result = consume(self.request('fields.js::key#function'))
        caller, = result['callers']
        self.assertEqual(caller['name'], 'factory')
        data = (self.root / 'fields.js').read_bytes()
        self.assertEqual([site['start_byte'] for site in caller['call_sites']],
                         [data.index(b'key(); [key()]'), data.index(b'[key()]') + 1,
                          data.index(b'[key()]()') + 1])
        for site in caller['call_sites']:
            exact(site, self.root)

    def test_explicit_js_import_from_ts_declines_competing_sibling(self):
        (self.root / 'sibling.js').write_text('export function chosen() {}\n')
        (self.root / 'sibling.ts').write_text('export function chosen() {}\n')
        (self.root / 'use.ts').write_text(
            "import { chosen as local } from './sibling.js';\n"
            'function imported() { return local(); }\n')
        # A TypeScript loader may substitute .ts for the written .js suffix.
        # Refusal is supported; attributing this to the JS sibling is not.
        js = consume(self.request('sibling.js::chosen#function'))
        ts = consume(self.request('sibling.ts::chosen#function'))
        self.assertEqual(js['callers'], [])
        self.assertTrue(ts['caller_count'] == 0 or
                        [c['name'] for c in ts['callers']] == ['imported'])
        self.assertTrue(js['limits'])
        (self.root / 'sibling.ts').unlink()
        declaration = self.root / 'sibling.d.ts'
        declaration.write_text('export declare function chosen(): void;')
        self.assertEqual(consume(self.request('sibling.js::chosen#function'))['callers'], [])
        declaration.unlink()
        unambiguous = consume(self.request('sibling.js::chosen#function'))
        self.assertEqual([c['name'] for c in unambiguous['callers']], ['imported'])
        exact(unambiguous['callers'][0]['call_sites'][0], self.root)
        # A declaration-file substitution also prevents confirming the JS binding.
        (self.root / 'sibling.d.ts').write_text('export declare function chosen(): void;\n')
        self.assertEqual(consume(self.request('sibling.js::chosen#function'))['callers'], [])

    def test_dotted_basename_and_declaration_competitor(self):
        module = self.root / 'helpers.server.ts'
        module.write_text('export function chosen() {}\n')
        (self.root / 'use.ts').write_text(
            "import { chosen } from './helpers.server';\n"
            'function imported() { return chosen(); }\n')
        selected = 'helpers.server.ts::chosen#function'
        callers = consume(self.request(selected))['callers']
        self.assertEqual([c['name'] for c in callers], ['imported'])
        exact(callers[0]['call_sites'][0], self.root)
        (self.root / 'helpers.server.d.ts').write_text('export declare function chosen(): void;\n')
        self.assertEqual(consume(self.request(selected))['callers'], [])

    def test_extensionless_js_target_with_declaration(self):
        (self.root / 'sibling.js').write_text('export function chosen() {}\n')
        (self.root / 'use.ts').write_text(
            "import { chosen } from './sibling';\nfunction imported() { chosen(); }\n")
        declaration = self.root / 'sibling.d.ts'
        declaration.write_text('export declare function chosen(): void;\n')
        selected = 'sibling.js::chosen#function'
        self.assertEqual(consume(self.request(selected))['callers'], [])
        declaration.unlink()
        self.assertEqual([c['name'] for c in consume(self.request(selected))['callers']],
                         ['imported'])

    @unittest.skipUnless(os.name == 'posix', 'requires byte-oriented Unix paths')
    def test_non_utf8_paths_do_not_hide_representable_callers(self):
        # A valid basename under an invalid directory can reach the parser.
        # An invalid basename is also eligible by suffix and must be counted.
        directory = os.path.join(os.fsencode(self.root), b'invalid-\xff')
        try:
            os.mkdir(directory)
        except OSError as error:
            if error.errno == errno.EILSEQ or (sys.platform == 'darwin' and error.errno == errno.EPERM):
                self.skipTest('filesystem or macOS sandbox rejects non-UTF-8 names')
            raise
        for name, source in [(b'caller.ts', b"import { encode } from '../target.ts';\n"
                                           b'function hidden() { encode(1); }\n'),
                             (b'broken.ts', b'function ('),
                             (b'bad-\xfe.ts', b'function (')]:
            with open(os.path.join(directory, name), 'wb') as stream:
                stream.write(source)
        value = consume(self.request())
        self.assertEqual(value['skipped_non_utf8_paths'], 3)
        self.assertEqual(value['coverage'], 'partial')
        self.assertTrue(value['coverage_reason'])
        self.assertIn('--include', value['next_step'])
        self.assertEqual(value['direct_caller_count'], 3)
        self.assertEqual(value['skipped_files'], [])
        self.assertEqual(consume(self.request())['direct_caller_count'], 3)

    def test_namespace_member_is_not_a_module_export(self):
        path = self.root / 'namespace.ts'
        path.write_text('namespace Hidden { export function chosen() {} }\n')
        (self.root / 'use.ts').write_text(
            "import { chosen as local } from './namespace.ts';\n"
            'function imported() { return local(); }\n')
        self.assertEqual(consume(self.request('namespace.ts::chosen#function'))['callers'], [])
        path.write_text('export function chosen() {}\n')
        value = consume(self.request('namespace.ts::chosen#function'))
        self.assertEqual([c['name'] for c in value['callers']], ['imported'])
        exact(value['callers'][0]['call_sites'][0], self.root)

    def test_direct_alias_import_and_live_redirect(self):
        result = consume(self.request())
        self.assertEqual({c['name'] for c in result['callers']}, {'direct', 'aliased', 'imported'})
        for caller in result['callers']:
            for site in caller['call_sites']:
                exact(site, self.root)
                self.assertIn(site['start_line'], caller['call_lines'])
        path = self.root / 'target.ts'
        path.write_text(path.read_text().replace('return encode(value)', 'return JSON.stringify(value)'))
        result = consume(self.request())
        self.assertEqual({c['name'] for c in result['callers']}, {'aliased', 'imported'})

    def test_javascript(self):
        result = consume(self.request('target.js::pack#function'))
        self.assertEqual({c['name'] for c in result['callers']}, {'jsDirect', 'jsAlias', 'jsImported'})
        for caller in result['callers']:
            for site in caller['call_sites']:
                exact(site, self.root)

    def test_invalid_requests_and_recovery(self):
        for args in ({'repo': '/not/this/checkout'}, {'symbol_id': '../target.ts::encode#function'},
                     {'symbol_id': 'target.ts::absent#function'}, {'depth': 2}, {'depth': True},
                     {'direction': 'sideways'}, {'format': 'auto'}, {'unexpected': 1}):
            with self.subTest(args=args):
                reply = self.request(**args)
                self.assertTrue('error' in reply or reply.get('result', {}).get('isError'), reply)
        self.assertEqual(consume(self.request())['direct_caller_count'], 3)

    def test_label_boundary_reports_partial_evidence_and_recovers(self):
        path = self.root / 'bounded.ts'
        prefix = 'handlers.'
        label = prefix + 'a' * (1024 - len(prefix))
        def write(name):
            path.write_text('export function hit() {}\n'
                            + name + ' = function () { hit(); };\n')
        selected = 'bounded.ts::hit#function'
        write(label)
        complete = consume(self.request(selected))
        self.assertEqual(complete['coverage'], 'supported_subset')
        self.assertEqual(complete['callers'][0]['name'], label)
        exact(complete['callers'][0]['call_sites'][0], self.root)
        write(label + 'b')
        partial = consume(self.request(selected))
        self.assertEqual(partial['coverage'], 'partial')
        self.assertEqual(partial['coverage_reason'], 'caller label exceeds analysis length limit')
        self.assertEqual(partial['callers'], [])
        write('handlers.short')
        self.assertEqual(consume(self.request(selected))['callers'][0]['name'], 'handlers.short')

    def test_candidate_edges_share_a_cross_file_budget_and_recover(self):
        # These edges do not match the query. A response-only limit cannot bound them.
        (self.root / 'z.ts').write_text('export function hit() {}\n'
                                       'export function noise() {}\n'
                                       'function kept() { hit(); }\n')
        for name in ('a.ts', 'b.ts'):
            (self.root / name).write_text("import { noise } from './z.ts';\n"
                                         'function many() { ' + 'noise();' * 9000 + ' }\n')
        (self.root / 'c.ts').write_bytes(b'\xff')
        result = consume(self.request('z.ts::hit#function'))
        self.assertEqual(result['coverage'], 'partial')
        self.assertEqual(result['coverage_reason'], 'caller analysis exceeds candidate edge budget')
        self.assertEqual([c['name'] for c in result['callers']], ['kept'])
        self.assertNotIn('c.ts', result['skipped_files'])  # stopped before reading this file
        exact(result['callers'][0]['call_sites'][0], self.root)
        for name in ('a.ts', 'b.ts', 'c.ts'):
            (self.root / name).unlink()
        ordinary = consume(self.request('z.ts::hit#function'))
        self.assertEqual(ordinary['coverage'], 'supported_subset')
        self.assertEqual(ordinary['caller_count'], 1)

    def test_extensionless_directory_work_is_bounded_cached_and_refreshed(self):
        folder = self.root / 'modules'
        folder.mkdir()
        # 183 distinct destinations in a 183-entry directory exceed 32,768
        # visits cumulatively; each individual uniqueness check is small.
        for i in range(183):
            (folder / f'm{i:03}.ts').write_text('export function hit() {}\n')
        selected = 'modules/m000.ts::hit#function'
        (self.root / 'a-explicit.ts').write_text(
            "import { hit } from './modules/m000.ts';\nfunction kept() { hit(); }\n")
        importer = self.root / 'b-many.ts'
        def imports(destination):
            return ''.join(f"import {{ hit as h{i} }} from './modules/m{destination(i):03}';\n"
                           for i in range(183)) + 'function many() { h0(); }\n'
        importer.write_text(imports(lambda i: i))
        # If analysis stops early, this unreadable later file is never examined.
        later = self.root / 'z-unreadable.ts'
        later.write_bytes(b'\xff')
        partial = consume(self.request(selected))
        self.assertEqual(partial['coverage'], 'partial')
        self.assertEqual(partial['coverage_reason'],
                         'caller analysis exceeds import directory entry budget')
        self.assertEqual([c['name'] for c in partial['callers']], ['kept'])
        self.assertNotIn(later.name, partial['skipped_files'])
        exact(partial['callers'][0]['call_sites'][0], self.root)
        later.unlink()
        # The same number of imports to one destination consumes one scan.
        importer.write_text(imports(lambda i: 0))
        cached = consume(self.request(selected))
        self.assertEqual(cached['coverage'], 'supported_subset')
        self.assertEqual([c['name'] for c in cached['callers']], ['kept', 'many'])
        for caller in cached['callers']:
            for site in caller['call_sites']:
                exact(site, self.root)
        # An ignored non-source sibling must invalidate only the extensionless
        # relationship on the next query in this same server.
        competitor = folder / 'm000.json'
        competitor.write_text('{}')
        refreshed = consume(self.request(selected))
        self.assertEqual(refreshed['coverage'], 'partial')
        self.assertIn(importer.name, refreshed['unresolved_import_files'])
        self.assertEqual([c['name'] for c in refreshed['callers']], ['kept'])
        exact(refreshed['callers'][0]['call_sites'][0], self.root)
        competitor.unlink()
        recovered = consume(self.request(selected))
        self.assertEqual(recovered['coverage'], 'supported_subset')
        self.assertEqual([c['name'] for c in recovered['callers']], ['kept', 'many'])

    def test_import_config_is_local_and_refreshed_each_query(self):
        (self.root / 'entry.ts').write_text('export function entry() {}\n')
        for directory in ('east', 'west'):
            folder = self.root / directory
            folder.mkdir()
            (folder / 'caller.ts').write_text(
                "import { entry } from '../entry.ts';\n"
                f'function {directory}() {{ entry(); }}\n')
        config = self.root / 'east/tsconfig.json'
        def callers():
            result = consume(self.request('entry.ts::entry#function'))
            return [caller['name'] for caller in result['callers']]
        self.assertEqual(callers(), ['east', 'west'])
        config.write_text('{"compilerOptions":{"moduleSuffixes":[".native", ""]}}')
        self.assertEqual(callers(), ['west'])
        config.write_text('{}')
        self.assertEqual(callers(), ['east', 'west'])

    def test_partial_sources_and_truthful_limits(self):
        (self.root / 'broken.js').write_bytes(b'function (')
        (self.root / 'undecodable.ts').write_bytes(b'\xff')
        value = consume(self.request())
        self.assertEqual(value['coverage'], 'partial')
        self.assertEqual(set(value['skipped_files']), {'broken.js', 'undecodable.ts'})
        self.assertTrue(value['limits'])
        self.assertEqual(value['direct_caller_count'], 3)

    def test_ambiguous_import_and_private_export_are_excluded(self):
        path = self.root / 'importer.ts'
        path.write_text(path.read_text().replace("'./target.ts'", "'./target'"))
        self.assertEqual(consume(self.request())['direct_caller_count'], 2)
        path.write_bytes((FIXTURES / path.name).read_bytes())
        target = self.root / 'target.ts'
        target.write_text(target.read_text().replace('export function encode', 'function encode'))
        self.assertEqual(consume(self.request())['direct_caller_count'], 2)

    def test_ambiguous_function_and_ignored_selection(self):
        path = self.root / 'target.ts'
        original = path.read_bytes()
        path.write_bytes(original + b'\nfunction outer() { function encode() {} }\n')
        self.assertIn('error', self.request())
        path.write_bytes(original)
        (self.root / '.ignore').write_text('target.ts\n')
        self.assertIn('error', self.request())

    def test_multibyte_crlf_sites_and_oracle_negative(self):
        path = self.root / 'target.ts'
        path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        value = consume(self.request())
        for caller in value['callers']:
            for site in caller['call_sites']:
                exact(site, self.root)
                with self.assertRaises(AssertionError):
                    exact(dict(site, start_byte=site['start_byte']+1), self.root)

    def test_mutated_target_binding_is_unconfirmed(self):
        path = self.root / 'target.js'
        path.write_bytes(path.read_bytes() + b'\npack = String;\n')
        # Cross-module calls also decline a target that has been reassigned.
        value = consume(self.request('target.js::pack#function'))
        self.assertEqual(value['direct_caller_count'], 0)

    def test_eval_prevents_confirmed_binding_claim(self):
        path = self.root / 'target.js'
        path.write_bytes(path.read_bytes() + b'\neval("pack = String");\n')
        self.assertIn('error', self.request('target.js::pack#function'))

    def test_excessive_call_sites_error_without_truncating_count(self):
        path = self.root / 'target.ts'
        path.write_bytes(path.read_bytes() + b'\nfunction many() { ' + b'encode(1);' * 1001 + b' }')
        self.assertIn('error', self.request())


class IntegrationOracleTests(unittest.TestCase):
    def test_only_one_additive_schema_is_permitted(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'rust/tests'))
        from native_stdio import ORACLE_PATH, assert_additive_caller_schema
        candidate = json.loads(ORACLE_PATH.read_text(encoding="utf-8"))
        assert_additive_caller_schema(candidate)
        for mutation in ('existing-schema', 'observation', 'extra-schema',
                         'extra-observation', 'removed-schema', 'missing-caller'):
            wrong = copy.deepcopy(candidate)
            if mutation == 'existing-schema':
                wrong['schemas']['search_code']['description'] += ' changed'
            elif mutation == 'observation':
                wrong['ping'] = {'result': {'changed': True}}
            elif mutation == 'extra-schema':
                wrong['schemas']['extra'] = {'name': 'extra'}
            elif mutation == 'extra-observation':
                wrong['extra'] = {}
            elif mutation == 'removed-schema':
                del wrong['schemas']['search_code']
            else:
                del wrong['schemas']['get_call_hierarchy']
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                assert_additive_caller_schema(wrong)


if __name__ == '__main__':
    unittest.main()
