"""Bounded upstream impact: labels come from fixture bytes, not analyzer edges."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import unittest

import test_file_outline as outline
from test_file_outline import encoded
from test_codex_launcher import check_endpoint
import test_verified_call_path as paths
from selected_stdio import Stdio


class VerifiedCallImpactTests(unittest.TestCase):
    binary = outline.FileOutlineTests.binary
    setUpClass = classmethod(outline.FileOutlineTests.setUpClass.__func__)
    setUp = outline.FileOutlineTests.setUp
    check_route = paths.VerifiedCallPathTests.check_route
    linked_fixture = paths.VerifiedCallPathTests.linked_fixture

    def test_deferred_provider_resolves_and_missing_edge_remains_partial(self):
        target = 'target.ts::target#function'
        (self.left / 'target.ts').write_text('export function target() {}\n')
        (self.left / 'caller.ts').write_text("import { target } from './target'\nexport function caller() { target() }\n")
        with Stdio(self.binary, self.left) as server:
            for provider, importer in (('a-provider.ts', 'z-use.ts'), ('z-provider.ts', 'a-use.ts')):
                (self.left / provider).write_text('export function helper(x: number) { return x + 1 }\n')
                (self.left / importer).write_text(f"import {{ helper }} from './{provider[:-3]}'\nfunction use() {{ helper(1) }}\n")
                value = self.impact(server, self.left, target)
                self.assertEqual((value['status'], value['unresolved_relationships']), ('complete', 0))
                self.assertEqual([r['caller_id'] for r in value['callers']], ['caller.ts::caller#function'])
                (self.left / provider).write_text('export function helper() {}\nexport function helper() {}\n')
                ambiguous = self.impact(server, self.left, target)
                self.assertEqual(ambiguous['coverage'], 'partial')
                self.assertGreater(ambiguous['unresolved_relationships'], 0)
                (self.left / provider).unlink()
                value = self.impact(server, self.left, target)
                self.assertEqual(value['coverage'], 'partial')
                self.assertGreater(value['unresolved_relationships'], 0)
                (self.left / importer).unlink()

    def test_disconnected_imports_and_repeated_destinations_follow_edits(self):
        target = 'target.ts::target#function'
        (self.left / 'target.ts').write_text('export function target() {}\n')
        (self.left / 'caller.ts').write_text(
            "import { target } from './target'\nexport function caller() { target() }\n")
        provider = self.left / 'provider.ts'
        helper = 'export function helper() {}\n'
        provider.write_text(helper)
        (self.left / 'use.ts').write_text(
            "import { helper } from './provider'\nfunction work() { helper(); helper() }\n")
        unused = self.left / 'unused.ts'
        with Stdio(self.binary, self.left) as server:
            complete = self.impact(server, self.left, target)
            self.assertEqual(complete['coverage'], 'supported_subset')
            self.assertEqual([r['caller_id'] for r in complete['callers']], ['caller.ts::caller#function'])
            # A provider with its own unused import still needs binding proof.
            provider.write_text("import { n } from './unused'\n" + helper)
            unused.write_text("import { target } from './target'\nexport const n = 1\n")
            self.assertEqual(self.impact(server, self.left, target), complete)
            for declarations, module, count in (
                    (1, 'missing', 1), (2, 'missing', 3), (2, 'provider', 2), (1, 'provider', 0)):
                with self.subTest(declarations=declarations, module=module):
                    provider.write_text(helper * declarations)
                    unused.write_text(f"import {{ helper }} from './{module}'\nexport const n = 1\n")
                    value = self.impact(server, self.left, target)
                    self.assertEqual(value['callers'], complete['callers'])
                    self.assertEqual(value['coverage'], 'partial' if count else 'supported_subset')
                    self.assertEqual(value['unresolved_relationships'], count)

    def test_call_free_discovery_keeps_unsupported_sources_partial(self):
        target = 'target.js::target#function'
        (self.left / 'target.js').write_text('function target() {}\nfunction caller() { target() }\n')
        other = self.left / 'other.js'
        with Stdio(self.binary, self.left) as server:
            for source in ('with (context) { value = 1 }', 'function invalid( {', 'eval(code)'):
                with self.subTest(source=source):
                    other.write_text(source)
                    value = self.impact(server, self.left, target)
                    self.assertEqual(value['coverage'], 'partial')
                    self.assertEqual([r['caller_id'] for r in value['callers']], ['target.js::caller#function'])
            other.write_text('function valid() { return 1 }')
            self.assertEqual(self.impact(server, self.left, target)['status'], 'complete')

    def test_two_hop_routes_survive_unrelated_import_directories(self):
        target = 'hook.ts::hook#function'
        hook = b'function hook() { return 1 }'
        direct = b'function direct() { return hook() }'
        render = b'function render() { return show() }'
        first = ('direct.ts', direct, b'hook()', 'hook.ts', hook)
        second = ('entry.ts', render, b'show()', 'direct.ts', direct)
        for root in (self.left, self.right):
            (root / 'hook.ts').write_bytes(b'export ' + hook + b'\n')
            (root / 'peer.ts').write_bytes(b'export ' + hook + b'\n')
            (root / 'direct.ts').write_bytes(b"import { hook } from './hook'\nexport " + direct + b'\n')
            (root / 'entry.ts').write_bytes(b"import { direct as show } from './direct'\nexport " + render + b'\n')
            (root / 'callback.ts').write_text("import { hook } from './hook'\nexport function pass() { return [hook] }\n")
            (root / 'shadow.ts').write_text("import { hook } from './hook'\nfunction shadow(hook) { return hook() }\n")
            (root / 'index.ts').write_text("export { hook } from './hook'\n")
            (root / 'barrel.ts').write_text("import { hook } from './index'\nexport function barrel() { return hook() }\n")
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for count in (0, 15, 16, 17):
                for i in range(1, count + 1):
                    directory = self.left / f'a{i}'
                    directory.mkdir(exist_ok=True)
                    (directory / 'index.ts').write_text("export { hook } from '../peer'")
                    (directory / 'f.ts').write_text("import { hook } from './index'; export function f() { return hook() }\n")
                value = self.impact(left, self.left, target)
                self.assertEqual([row['caller_id'] for row in value['callers']],
                                 ['barrel.ts::barrel#function', 'direct.ts::direct#function',
                                  'entry.ts::render#function'], count)
                barrel, direct_row, entry = value['callers']
                self.check_route(barrel, self.left, [
                    ('barrel.ts', b'function barrel() { return hook() }', b'hook()', 'hook.ts', hook)])
                hop, = barrel['path']
                check_endpoint(hop['import'], self.left, 'barrel.ts', b"import { hook } from './index'")
                check_endpoint(hop['reexport'], self.left, 'index.ts', b"export { hook } from './hook'")
                self.check_route(direct_row, self.left, [first])
                self.check_route(entry, self.left, [second, first])
                self.assertEqual(self.impact(left, self.left, target, max_depth=1)['callers'], [barrel, direct_row])
            config = self.left / 'tsconfig.json'
            config.write_text('{"compilerOptions":{"moduleSuffixes":[".native",""]}}')
            blocked = self.impact(left, self.left, target)
            self.assertEqual(blocked['callers'], [])
            self.assertEqual(blocked['coverage'], 'partial')
            self.assertIn('--include', blocked['next_step'])
            config.unlink()
            path = self.left / 'direct.ts'
            path.write_bytes(path.read_bytes().replace(b"'./hook'", b"'./peer'"))
            self.assertEqual(self.impact(left, self.left, target)['callers'], [barrel])
            (self.left / 'index.ts').write_text("export { hook } from './peer'\n")
            self.assertEqual(self.impact(left, self.left, target)['callers'], [])
            self.assertEqual(self.impact(right, self.right, target)['callers'], value['callers'])

    def test_unrelated_forwarded_names_in_frontier_file_do_not_consume_budget(self):
        (self.left / 'hook.ts').write_text('export function hook() {}\nexport function other() {}\n')
        (self.left / 'index.ts').write_text("export { hook } from './hook'\n")
        (self.left / 'consumer.ts').write_text("import { hook } from './index'\nexport function render() { hook() }\n")
        for i in range(17):
            directory = self.left / f'a{i:02}'
            directory.mkdir()
            (directory / 'index.ts').write_text("export { other } from '../hook'\n")
            (directory / 'f.ts').write_text("import { other } from './index'\nexport function f() { other() }\n")
        with Stdio(self.binary, self.left) as server:
            value = self.impact(server, self.left, 'hook.ts::hook#function')
            self.assertEqual([row['caller_id'] for row in value['callers']],
                             ['consumer.ts::render#function'])

    def test_package_noise_cannot_displace_an_earlier_relative_call(self):
        (self.left / 'hook.ts').write_text('export function hook() { return 1 }\n')
        (self.left / 'a.ts').write_text("import { hook } from './hook'\nexport function render() { return hook() }\n")
        for i in range(16):
            directory = self.left / f'z{i:02}'
            directory.mkdir()
            (directory / 'f.ts').write_text("import { other } from '@example/project/feature'\n")
        with Stdio(self.binary, self.left) as server:
            value = self.impact(server, self.left, 'hook.ts::hook#function')
            self.assertEqual([r['caller_id'] for r in value['callers']], ['a.ts::render#function'])
            self.assertEqual(value['coverage'], 'partial')

    def test_only_relevant_importers_exhaust_the_impact_configuration_budget(self):
        (self.left / 'hook.ts').write_text('export function hook() { return 1 }\n')
        for i in range(17):
            directory = self.left / f'a{i:02}'
            directory.mkdir()
            (directory / 'f.ts').write_text("import { hook } from '../hook'\nexport function f() { return hook() }\n")
        with Stdio(self.binary, self.left) as server:
            value = self.impact(server, self.left, 'hook.ts::hook#function', max_result_bytes=1048576)
            self.assertEqual([row['caller_id'] for row in value['callers']],
                             [f'a{i:02}/f.ts::f#function' for i in range(16)])
            self.assertEqual(value['coverage'], 'partial')
            self.assertIn('importer configuration budget', value['reason'])
            self.assertIn('--include', value['next_step'])
            self.assertEqual(value['stopped_at'], 'callers')
            wire = server.result('find_call_impact', dict(
                repo=str(self.left), symbol_id='hook.ts::hook#function', max_result_bytes=320))
            self.assertLessEqual(encoded(wire), 320)
            compact = json.loads(wire['content'][0]['text'])
            self.assertEqual(compact, self.cli(self.left, 'hook.ts::hook#function', max_result_bytes=320))
            self.assertEqual(compact['reason'], value['reason'])
            self.assertEqual(compact['stopped_at'], 'callers')
            self.assertTrue(compact['budget_truncated'])
            self.assertEqual(compact['callers'], [])
            self.assertIn('--include', compact['next_step'])

    def cli(self, root, target, **options):
        command = [self.binary, 'find-call-impact', target, '--root', root]
        for key, value in options.items():
            command.append('--' + key.replace('_', '-'))
            if value is not True:
                command.append(str(value))
        raw = subprocess.check_output(command, timeout=20)
        if 'max_result_bytes' in options:
            self.assertLessEqual(len(raw.rstrip(b'\n')), options['max_result_bytes'])
        return json.loads(raw)

    def impact(self, server, root, target, **options):
        value = server.call('find_call_impact', dict(repo=str(root), symbol_id=target, **options))
        self.assertEqual(value, self.cli(root, target, **options))
        return value

    def test_callback_boundaries_are_not_impact_hops(self):
        root = self.left
        target = 'target.ts::chosen#function'
        args = dict(repo=str(root), symbol_id=target)
        (root / 'target.ts').write_text('export function chosen() {}\n')
        (root / 'second.ts').write_text('export function chosen() {}\n')
        use = root / 'use.tsx'
        source = """import { chosen as run } from './target'
const alias = run
export function outer() {
    run(0)
    schedule(() => schedule(() => alias(1)))
    const opts = { handle: function () { run(2) } }
    schedule((run) => run(3))
    schedule(() => consume(run))
    return <Button onClick={() => run(4)} />
}
"""
        use.write_text(source)
        with Stdio(self.binary, root) as server:
            for direct in (True, False):
                hierarchy = server.call('get_call_hierarchy', args)
                impact = self.impact(server, root, target)
                self.assertEqual([r['caller_id'] for r in impact['callers']],
                                 ['use.tsx::outer#function'] if direct else [])
                self.assertEqual(hierarchy['caller_count'], int(direct))
                self.assertEqual(hierarchy['anonymous_sites'], impact['anonymous_sites'])
                expected = [(b'alias(1)', b'() => alias(1)'),
                            (b'run(2)', b'function () { run(2) }'),
                            (b'run(4)', b'() => run(4)')]
                for site, (call, boundary) in zip(impact['anonymous_sites'], expected, strict=True):
                    check_endpoint(site['call_site'], root, 'use.tsx', call)
                    check_endpoint(site['callback'], root, 'use.tsx', boundary)
                outgoing = server.call('get_call_hierarchy', dict(
                    repo=str(root), symbol_id='use.tsx::outer#function', direction='callees'))
                self.assertEqual([c['call_site']['excerpt'] for c in outgoing['callees']
                                  if c['status'] == 'resolved'], ['run(0)'] if direct else [])
                source = source.replace('run(0)', '')
                use.write_text(source)
            use.write_text(source.replace('./target', './second'))
            self.assertEqual(server.call('get_call_hierarchy', args)['anonymous_sites'], [])
            self.assertEqual(self.impact(server, root, target)['anonymous_sites'], [])

    def test_callback_pressure_preserves_named_edges(self):
        target = 'target.ts::hook#function'
        (self.left / 'target.ts').write_text(
            'export function hook() {}\nfunction unrelated() {}\n'
            'const o = { handler: () => {' + 'unrelated();' * 16384 +
            '} }\nexport function real() { hook() }')
        with Stdio(self.binary, self.left) as server:
            hierarchy = server.call('get_call_hierarchy', dict(repo=str(self.left), symbol_id=target))
            impact = self.impact(server, self.left, target)
            self.assertEqual([r['name'] for r in hierarchy['callers']], ['real'])
            self.assertEqual([r['caller_id'] for r in impact['callers']], ['target.ts::real#function'])
            for result in (hierarchy, impact):
                self.assertEqual(result['anonymous_sites'], [])
                self.assertTrue(result['anonymous_sites_omitted'])
                self.assertEqual(result['coverage'], 'partial')

    def test_callback_through_named_reexport_tracks_edits(self):
        root = self.left
        target = 'target.ts::hook#function'
        for name in ('target', 'other'):
            (root / f'{name}.ts').write_text('export function hook() {}\n')
        forwarder = root / 'index.ts'
        statement = "export { hook as perform } from './target'"
        forwarder.write_text(statement)
        binding = "import { perform as run } from './index'"
        with Stdio(self.binary, root) as server:
            for direct in ('run();', ''):
                (root / 'use.ts').write_text(
                    binding + '\nexport function use() { ' + direct + ' listen(() => run(1)) }')
                value = self.impact(server, root, target)
                self.assertEqual(len(value['callers']), int(bool(direct)))
                row, = value['anonymous_sites']
                check_endpoint(row['call_site'], root, 'use.ts', b'run(1)')
                check_endpoint(row['import'], root, 'use.ts', binding.encode())
                check_endpoint(row['reexport'], root, 'index.ts', statement.encode())
            forwarder.write_text(statement.replace('target', 'other'))
            self.assertEqual(self.impact(server, root, target)['anonymous_sites'], [])

    def test_whole_callback_rows_at_escaped_bounds(self):
        root = self.left
        target = 'main.ts::chosen#function'
        args = dict(repo=str(root), symbol_id=target)
        path = root / 'main.ts'
        header = 'function chosen() {}\nfunction direct() { chosen() }\n'
        path.write_text(header + 'const o = { handler: () => chosen("' + 'x' * 600 + '") }\n')
        with Stdio(self.binary, root) as server:
            full = self.impact(server, root, target)
            self.assertEqual(len(full['anonymous_sites']), 1)
            for mcp in (True, False):
                exact = encoded(server.result('find_call_impact', args)) if mcp else encoded(full)
                for limit in (exact, exact - 1, 320):
                    if mcp:
                        wire = server.result('find_call_impact', args | dict(max_result_bytes=limit))
                        self.assertLessEqual(encoded(wire), limit)
                        value = json.loads(wire['content'][0]['text'])
                    else:
                        value = self.cli(root, target, max_result_bytes=limit)
                    if limit == exact:
                        self.assertEqual(value, full)
                    else:
                        self.assertTrue(value['budget_truncated'])
                        self.assertTrue(value['anonymous_sites_omitted'])
                        self.assertEqual(value.get('anonymous_sites', []), [])
                        if limit > 320:
                            self.assertEqual(value['callers'], full['callers'])
            path.write_text(header + 'schedule(() => chosen())\n' * 1001)
            many = server.call('get_call_hierarchy', args)
            self.assertEqual(len(many['anonymous_sites']), 999)
            self.assertTrue(many['anonymous_sites_omitted'])
            self.assertEqual(many['caller_count'], 1)
            path.write_text(header + "schedule(() => chosen('" + '"' * 131000 + "'))\n")
            wire = server.result('get_call_hierarchy', args)
            self.assertLessEqual(encoded(wire), 1048576)
            value = json.loads(wire['content'][0]['text'])
            self.assertEqual(len(value['anonymous_sites']), 0)
            self.assertTrue(value['anonymous_sites_omitted'])
            self.assertEqual(value['coverage'], 'partial')
            path.write_text(header + 'schedule(() => chosen("' + 'x' * 140000 + '"))\n')
            for value in (server.call('get_call_hierarchy', args), self.impact(server, root, target)):
                self.assertEqual(len(value['anonymous_sites']), 0)
                self.assertTrue(value['anonymous_sites_omitted'])
                self.assertEqual(len(value['callers']), 1)

    def test_pinned_pilot_before_after_and_shift(self):
        base = Path(__file__).resolve().parents[1] / 'benchmarks/jcodemunch-matched/edit-chain'
        pilot = runpy.run_path(str(base / 'replay.py'))
        hashes = json.loads((base / 'results.json').read_text())['source_sha256']
        with Stdio(self.binary, self.left) as server:
            for version, terminal, shift, key in [('ORIGINAL', 'charge', 0, 'before'),
                    ('EDITED', 'reserve', 0, 'after'), ('SHIFTED', 'reserve', 2, 'shifted')]:
                self.assertEqual(hashlib.sha256(pilot[version].encode()).hexdigest(), hashes[key])
                (self.left / 'pilot.js').write_text(pilot[version])
                target = f'pilot.js::{terminal}#function'
                value = self.impact(server, self.left, target)
                # shadow(charge) invokes an unsupported parameter binding.
                self.assertEqual(value['coverage'], 'partial')
                self.assertEqual(value['unresolved_relationships'], 1)
                self.assertEqual([r['caller_id'] for r in value['callers']],
                    ['pilot.js::checkout#function', 'pilot.js::dispatch#function'])
                checkout = ('function checkout() {\n    ' + ('audit' if terminal == 'charge' else 'notify') +
                    '();\n    log();\n    return ' + terminal + '();\n}').encode()
                direct = ('pilot.js', checkout, f'{terminal}()'.encode(), 'pilot.js',
                          f'function {terminal}() {{}}'.encode())
                dispatch = ('pilot.js', b'function dispatch() {\n    return checkout();\n}',
                            b'checkout()', 'pilot.js', checkout)
                for row, labels in zip(value['callers'], [[direct], [dispatch, direct]], strict=True):
                    self.check_route(row, self.left, labels)
                    for hop in row['path']:
                        for endpoint in (hop['source'], hop['call_site'], hop['destination']):
                            opened = server.call('read_source', dict(path=endpoint['path'],
                                start_line=endpoint['start_line'], end_line=endpoint['end_line']))
                            data = (self.left / endpoint['path']).read_bytes()
                            self.assertEqual(opened['excerpt'].encode(), b''.join(data.splitlines(keepends=True)[
                                endpoint['start_line'] - 1:endpoint['end_line']]))
                self.assertEqual(value['callers'][1]['path'][0]['call_site']['start_line'], 12 + shift)
                self.assertEqual(value['callers'][0]['path'][0]['call_site']['start_line'], 9 + shift)
                depth_one = self.impact(server, self.left, target, max_depth=1)
                self.assertEqual(depth_one['callers'], value['callers'][:1])
                if terminal == 'reserve':
                    self.assertEqual(self.impact(server, self.left, 'pilot.js::charge#function')['callers'], [])

    def test_linked_cycle_and_live_byte_identical_retarget(self):
        self.linked_fixture()
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for root, server, peer in [(self.left, left, 'primary'), (self.right, right, 'alternate')]:
                target = f'src/{peer}.ts::charge#function'
                value = self.impact(server, root, target)
                self.assertEqual([r['caller_id'] for r in value['callers']],
                    ['src/checkout.ts::checkout#function', 'src/dispatch.ts::dispatch#function'])
                retry = self.impact(server, root, target, unlimited_ast_visits=True)
                self.assertEqual(retry['callers'], value['callers'])
                checkout = b'function checkout() {\n    if (false) dispatch();\n    return pay();\n}'
                direct = ('src/checkout.ts', checkout, b'pay()', f'src/{peer}.ts',
                          b'function charge() { return 7; }')
                for row, labels in zip(value['callers'], [[direct], [
                    ('src/dispatch.ts', b'function dispatch() { return checkout(); }', b'checkout()',
                     'src/checkout.ts', checkout), direct]], strict=True):
                    self.check_route(row, root, labels)
                other = 'alternate' if peer == 'primary' else 'primary'
                self.assertEqual(self.impact(server, root, f'src/{other}.ts::charge#function')['callers'], [])
                cycle = self.impact(server, root, 'src/checkout.ts::checkout#function')
                self.assertEqual([r['caller_id'] for r in cycle['callers']], ['src/dispatch.ts::dispatch#function'])
            path = self.left / 'src/checkout.ts'
            path.write_bytes(path.read_bytes().replace(b"'./primary'", b"'./alternate'"))
            self.assertEqual(len(self.impact(left, self.left, 'src/alternate.ts::charge#function')['callers']), 2)
            self.assertEqual(self.impact(left, self.left, 'src/primary.ts::charge#function')['callers'], [])
            path.write_bytes(path.read_bytes().replace(b'pay()', b'0 + 1'))
            self.assertEqual(self.impact(left, self.left, 'src/alternate.ts::charge#function')['callers'], [])
            self.assertEqual(len(self.impact(right, self.right, 'src/alternate.ts::charge#function')['callers']), 2)

    def test_disconnected_imports_cannot_displace_forwarded_routes(self):
        target = 'target.ts::target#function'
        for name in ('target', 'decoy'):
            (self.left / f'{name}.ts').write_text('export function target() {}\n')
        (self.left / 'barrel.ts').write_text("export { target as perform } from './target'\n")
        (self.left / 'middle.ts').write_text(
            "import { perform as run } from './barrel'\nexport function middle() { run() }\n")
        (self.left / 'entry.ts').write_text(
            "import { middle } from './middle'\nexport function entry() { middle() }\n")
        with Stdio(self.binary, self.left) as server:
            control = self.impact(server, self.left, target)
            self.assertEqual([r['caller_id'] for r in control['callers']],
                             ['middle.ts::middle#function', 'entry.ts::entry#function'])
            # Both noise modules import and call a same-name function. Loading
            # imports first in path order would exhaust the shared edge cap.
            for i in range(2):
                (self.left / f'00{i}.ts').write_text(
                    "import { target } from './decoy'\nfunction noise() {" + 'target();' * 8300 + '}\n')
            for depth in (1, 2):
                value = self.impact(server, self.left, target, max_depth=depth)
                self.assertEqual(value['coverage'], 'partial')
                self.assertIn('budget', value['reason'])
                self.assertEqual(value['callers'], control['callers'][:depth])

            (self.left / 'target.ts').write_text('export function target() {}\nexport function other() {}\n')
            for i in range(2):
                (self.left / f'00{i}.ts').write_text(
                    "import { other as target } from './target'\nfunction noise() {" + 'target();' * 8300 + '}\n')
            same_module = self.impact(server, self.left, target)
            self.assertEqual(same_module['coverage'], 'partial')
            self.assertEqual(same_module['callers'], control['callers'])

            # Neither type-only syntax can supply a value binding.
            for i, clause in enumerate(('type { target }', '{ type target }')):
                (self.left / f'00{i}.ts').write_text(
                    f"import {clause} from './target'\nfunction local() {{}}\nfunction noise() {{" +
                    'local();' * 8300 + '}\n')
            type_only = self.impact(server, self.left, target)
            self.assertEqual(type_only['coverage'], 'partial')
            self.assertEqual(type_only['callers'], control['callers'])

    def test_unsupported_forwarder_cannot_supply_a_route(self):
        target = 'target.ts::target#function'
        (self.left / 'target.ts').write_text('export function target() {}\n')
        (self.left / 'middle.ts').write_text(
            "import { perform as run } from './barrel'\nexport function middle() { run() }\n")
        barrel = self.left / 'barrel.ts'
        forwarding = "export { target as perform } from './target'\n"
        with Stdio(self.binary, self.left) as server:
            barrel.write_text('eval(code);\n' + forwarding)
            blocked = self.impact(server, self.left, target)
            self.assertEqual(blocked['coverage'], 'partial')
            self.assertEqual(blocked['callers'], [])
            barrel.write_text(forwarding)
            self.assertEqual(len(self.impact(server, self.left, target)['callers']), 1)

    def test_selected_module_can_forward_the_second_hop(self):
        (self.left / 'target.ts').write_text(
            "export function target() {}\nexport { middle as perform } from './middle'\n")
        (self.left / 'middle.ts').write_text(
            "import { target } from './target'\nexport function middle() { target() }\n")
        (self.left / 'entry.ts').write_text(
            "import { perform } from './target'\nfunction entry() { perform() }\n")
        with Stdio(self.binary, self.left) as server:
            value = self.impact(server, self.left, 'target.ts::target#function')
            self.assertEqual([r['caller_id'] for r in value['callers']],
                             ['middle.ts::middle#function', 'entry.ts::entry#function'])
            self.assertEqual(value['callers'][1]['path'][0]['reexport']['path'], 'target.ts')

    def test_shortest_ties_and_order(self):
        for root, names in [(self.left, ('z', 'a')), (self.right, ('a', 'z'))]:
            for name in names:
                (root / f'{name}.ts').write_text("import { end } from './end';\nexport function step() { end(); }\n")
            (root / 'end.ts').write_text('export function end() {}\n')
            (root / 'start.ts').write_text("import { step as z } from './z';\nimport { step as a } from './a';\n"
                                         'function start() { z(); a(); start(); }\n')
            with Stdio(self.binary, root) as server:
                for _ in range(2):
                    value = self.impact(server, root, 'end.ts::end#function')
                    self.assertEqual([r['caller_id'] for r in value['callers']],
                        ['a.ts::step#function', 'z.ts::step#function', 'start.ts::start#function'])
                    self.assertEqual(value['callers'][2]['path'][0]['destination']['path'], 'a.ts')
                (root / 'start.ts').write_text("import { end } from './end';\nfunction start() { end(); }\n")
                self.assertTrue(all(r['hop_count'] == 1 for r in
                    self.impact(server, root, 'end.ts::end#function')['callers']))

    def test_shorter_guidance_alone_does_not_report_omission(self):
        target = 'a.ts::end#function'
        (self.left / 'bad.ts').write_bytes(b'\xff')
        with Stdio(self.binary, self.left) as server:
            for caller in ('', 'function use() { end() }'):
                (self.left / 'a.ts').write_text('function end() {}\n' + caller + '\n')
                args = dict(repo=str(self.left), symbol_id=target)
                wire = server.result('find_call_impact', args)
                full = self.cli(self.left, target)
                self.assertEqual(full, json.loads(wire['content'][0]['text']))
                self.assertEqual(full['coverage'], 'partial')
                self.assertEqual(len(full['callers']), int(bool(caller)))
                limit = encoded(wire) - 1
                short = server.result('find_call_impact', args | dict(max_result_bytes=limit))
                self.assertLessEqual(encoded(short), limit)
                for answer in (json.loads(short['content'][0]['text']),
                               self.cli(self.left, target, max_result_bytes=encoded(full) - 1)):
                    self.assertNotIn('budget_truncated', answer)
                    self.assertIn('--include', answer['next_step'])
                    self.assertEqual(answer, full | dict(next_step=answer['next_step']))

    def test_partial_analysis_and_whole_routes_at_response_bounds(self):
        (self.left / 'main.ts').write_text('function start() { mid(); }\nfunction mid() { end(); }\nfunction end() {}\n')
        target = 'main.ts::end#function'
        with Stdio(self.binary, self.left) as server:
            full = server.result('find_call_impact', dict(repo=str(self.left), symbol_id=target,
                                                        max_result_bytes=1048576))
            full_value = json.loads(full['content'][0]['text'])
            for budget in (320, 600, 1200, 2400, encoded(full) - 1, encoded(full)):
                wire = server.result('find_call_impact', dict(repo=str(self.left), symbol_id=target,
                                                            max_result_bytes=budget))
                self.assertLessEqual(encoded(wire), budget)
                if budget == encoded(full):
                    self.assertEqual(wire, full)
                else:
                    self.assertLess(len(json.loads(wire['content'][0]['text'])['callers']), 2)
                for value in (json.loads(wire['content'][0]['text']), self.cli(self.left, target, max_result_bytes=budget)):
                    self.assertEqual(value['callers'], full_value['callers'][:len(value['callers'])])
                    if len(value['callers']) < 2:
                        self.assertEqual(value['coverage'], 'partial')
                        self.assertTrue(value['budget_truncated'])
                        self.assertNotIn('stopped_at', value)
                        self.assertIn('--include', value['next_step'])
                        self.assertIn('inspect', value['next_step'].lower())
                        self.assertIn('max_result_bytes', value['next_step'])
            options = dict(repo=str(self.left), symbol_id=target, unlimited_ast_visits=True)
            unlimited = server.result('find_call_impact', options)
            budget = encoded(unlimited) - 1
            limited = server.result('find_call_impact', options | dict(max_result_bytes=budget))
            self.assertLessEqual(encoded(limited), budget)
            partial = json.loads(limited['content'][0]['text'])
            self.assertEqual(partial['coverage'], 'partial')
            self.assertEqual(partial['callers'], full_value['callers'][:1])
            (self.left / 'bad.ts').write_bytes(b'\xff')
            value = self.impact(server, self.left, target)
            self.assertEqual(value['coverage'], 'partial')
            self.assertEqual(value['callers'], full_value['callers'])
            (self.left / 'bad.ts').unlink()
            # Neither file alone reaches the edge bound; the request shares it.
            for name in ('y-heavy', 'z-heavy'):
                (self.left / f'{name}.ts').write_text('function noise() { ' + 'unknown();' * 8300 + '}\n')
            value = self.impact(server, self.left, target)
            self.assertEqual(value['coverage'], 'partial')
            self.assertEqual(value['callers'], full_value['callers'])
            self.assertIn('budget', value['reason'])

    def test_source_evidence_limit_preserves_whole_routes(self):
        middle = b'function mid() { /*' + b'x' * 120000 + b'*/ end(); }'
        start = b'function start() { /*' + b'y' * 120000 + b'*/ mid(); }'
        end = b'function end() {}'
        (self.left / 'main.ts').write_bytes(start + b'\n' + middle + b'\n' + end + b'\n')
        with Stdio(self.binary, self.left) as server:
            value = self.impact(server, self.left, 'main.ts::end#function', max_result_bytes=1048576)
            self.assertEqual(value['coverage'], 'partial')
            self.assertIn('256 KiB', value['reason'])
            row, = value['callers']
            self.check_route(row, self.left, [('main.ts', middle, b'end()', 'main.ts', end)])

    def test_unlimited_visit_policy_is_per_request(self):
        (self.left / 'main.ts').write_text('function end() {}\n')
        target = 'main.ts::end#function'
        with Stdio(self.binary, self.left) as server:
            base = dict(repo=str(self.left), symbol_id=target)
            unlimited = self.impact(server, self.left, target, unlimited_ast_visits=True)
            bounded = self.impact(server, self.left, target)
            self.assertEqual(bounded, server.call('find_call_impact', base | dict(unlimited_ast_visits=False)))
            self.assertTrue(any('unlimited AST visits' in limit for limit in unlimited['limits']))
            self.assertTrue(any('16 million AST visits' in limit for limit in bounded['limits']))
            for invalid in ('true', 1, None):
                with self.assertRaises(ValueError):
                    server.call('find_call_impact', base | dict(unlimited_ast_visits=invalid))
            for policy in (False, True):
                minimal = server.call('find_call_impact', base | dict(unlimited_ast_visits=policy, max_result_bytes=320))
                self.assertIs(minimal['unlimited_ast_visits'], policy)

    def test_invalid_arguments_and_recovery(self):
        (self.left / 'main.ts').write_text('function end() {}\nfunction start() { unknown(); }\n')
        target = 'main.ts::end#function'
        with Stdio(self.binary, self.left) as server:
            base = dict(repo=str(self.left), symbol_id=target)
            for extra in [dict(max_depth=0), dict(max_depth=3), dict(max_depth=1.5), dict(extra=True),
                          dict(max_result_bytes=319), dict(repo=str(self.right)), dict(symbol_id='../main.ts::end#function')]:
                with self.assertRaises(ValueError):
                    server.call('find_call_impact', base | extra)
            self.assertEqual(self.impact(server, self.left, target)['coverage'], 'partial')
            self.assertEqual(self.impact(server, self.left, 'main.ts::missing#function')['status'], 'incomplete')
        result = subprocess.run([self.binary, 'find-call-impact', target, '--root', self.left,
                                 '--max-depth', '3'], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
