"""Original synthetic fixtures; exercise the public stdio continuation boundary."""
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
from selected_stdio import Stdio

BINARY = os.environ.get('CONTROL_SOURCE_BINARY', str(Path('target/debug/astrograph').resolve()))


class Continuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'CONTROL_SOURCE_BINARY' not in os.environ:
            subprocess.run(['cargo', 'build', '--locked'], cwd=Path(__file__).resolve().parents[1], check=True)


    def test_occurrence_limit_recovery(self):
        stock = 'limit must be an integer from 1 to 10'
        retry = stock + '; retry search_code with limit=10 and all other arguments unchanged'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = ('// ø 🎛\r\n' + 'onClick();\r\n' * 12).encode()
            (root / 'panel.tsx').write_bytes(raw)
            args = {'query': 'onClick', 'mode': 'occurrences', 'path': 'panel.tsx'}
            schemas = []
            for opt in (None, '0', '1'):
                env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
                env.pop('ASTROGRAPH_CONTROL_SOURCE', None)
                if opt is not None:
                    env['ASTROGRAPH_CONTROL_SOURCE'] = opt
                with Stdio(BINARY, folder, env) as server:
                    server.process.stdin.write(json.dumps({'jsonrpc':'2.0', 'id':2, 'method':'tools/list'}) + '\n')
                    server.process.stdin.flush()
                    schemas.append(json.loads(server.process.stdout.readline())['result'])
                    for limit in (11, 20, 2**64-1, 0, -1, 10.5, 20.0, '20', True, None, [], {}):
                        with self.subTest(opt=opt, limit=limit):
                            with self.assertRaises(ValueError) as caught:
                                server.result('search_code', dict(args, limit=limit))
                            error = caught.exception.args[0]['error']
                            self.assertEqual(error['code'], -32602)
                            self.assertEqual(error['message'], retry if opt == '1' and type(limit) is int and limit > 10 else stock)
                    for mode in (None, 'lexical', 'declarations', 'selections', 'unknown'):
                        other = {'query':'onClick', 'limit':20}
                        if mode is not None:
                            other['mode'] = mode
                        with self.assertRaises(ValueError) as caught:
                            server.result('search_code', other)
                        self.assertEqual(caught.exception.args[0]['error']['message'], stock)
                    # No untrusted query/path is interpolated into the retry.
                    with self.assertRaises(ValueError) as caught:
                        server.result('search_code', dict(args, query='UNTRUSTED', path='UNTRUSTED', limit=20))
                    self.assertNotIn('UNTRUSTED', str(caught.exception))
                    for limit, count in ((1, 1), (10, 10), (None, 5)):
                        legal = args if limit is None else dict(args, limit=limit)
                        result = server.result('search_code', legal)['structuredContent']
                        self.assertEqual(len(result['hits']), count)
                        for hit in result['hits']:
                            self.assertEqual(raw[hit['start_byte']:hit['end_byte']], hit['excerpt'].encode())
                    # A rejected request leaves the same public connection usable.
                    for fmt in ('json', 'compact', 'auto'):
                        for budget in (320, 512, 1024, 4096):
                            result = server.result('search_code', dict(args, limit=10, format=fmt, max_result_bytes=budget))
                            self.assertLessEqual(len(json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()), budget)
                    for extra, message in (({'format':'unknown'}, 'format must be json, compact or auto'),
                                           ({'max_result_bytes':319}, 'max_result_bytes must be an integer from 320 to 4294967295')):
                        with self.assertRaises(ValueError) as caught:
                            server.result('search_code', dict(args, **extra))
                        self.assertEqual(caught.exception.args[0]['error']['message'], message)
            self.assertEqual(schemas[0], schemas[1])
            self.assertEqual(schemas[0], schemas[2])

    def test_handler_binding_and_shadow(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'state.ts').write_text('export function change() { return true; }\n')
            source = ("import { change } from './state';\n"
                      "// ø 🎛\n"
                      "export function Panel() {\n"
                      " return <button onClick={change}>Switch</button>;\n}\n")
            source = source.replace('\n', '\r\n')
            (root/'panel.tsx').write_bytes(source.encode())
            env = dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1', ASTROGRAPH_NO_CACHE='1')
            with Stdio(BINARY, folder, env) as server:
                first = server.result('search_code', {'query':'Switch'})
                action = first['structuredContent']['continuations'][0]['call']
                self.assertEqual(action['arguments'], {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx', 'limit':10})
                second = server.result(action['name'], action['arguments'])
                actions = second['structuredContent']['continuations']
                follow = next(a for a in actions if a['call']['name']=='follow_import')
                self.assertEqual(follow['call']['arguments']['name'], 'change')
                connected = server.call('follow_import', follow['call']['arguments'])
                self.assertEqual(connected['status'], 'resolved')
                for key in ('use_site','import','destination'):
                    span = connected[key]
                    raw = (root/span['path']).read_bytes()
                    self.assertEqual(raw[span['start_byte']:span['end_byte']],span['excerpt'].encode())
                (root/'panel.tsx').write_text(source.replace('Panel()', 'Panel(change: () => void)'))
                shadow = server.result(action['name'], action['arguments'])
                self.assertFalse(any(a['call']['name']=='follow_import' for a in shadow['structuredContent'].get('continuations', [])))
                # Navigation without a use site still resolves the module import.
                self.assertEqual(server.call('follow_import', {'path':'panel.tsx','name':'change'})['status'],'resolved')

    def test_hook_retarget_shift_and_inactive_sibling(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'active.ts').write_text("export function useStateSource() { return { command: () => 'flying' }; }\n")
            (root/'moved.ts').write_bytes("// moved ø 🎛\r\nexport function useStateSource() { return { command: () => 'flying' }; }\r\n".encode())
            text = ("import { useStateSource } from './active';\n"
                    "export function Panel() {\n const game = useStateSource();\n"
                    " return <button onClick={() => game.command()}>Reset</button>;\n}\n")
            with Stdio(BINARY,folder,dict(os.environ,ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                for version in (0,1):
                    source=text if version==0 else ('// ø\n// shifted\n'+text.replace('./active','./moved')).replace('\n', '\r\n')
                    (root/'panel.tsx').write_bytes(source.encode())
                    result=server.result('search_code',{'query':'onClick','mode':'occurrences','path':'panel.tsx'})
                    action=next(a for a in result['structuredContent']['continuations'] if a['call']['name']=='follow_import')
                    self.assertIn('game = useStateSource()',action['local_binding']['excerpt'])
                    connection = action['returned_object']
                    self.assertEqual(connection['import']['path'], 'panel.tsx')
                    self.assertEqual(connection['return']['path'], 'active.ts' if version == 0 else 'moved.ts')
                    self.assertIn('return { command:', connection['return']['excerpt'])
                    resolved=server.call('follow_import',action['call']['arguments'])
                    self.assertEqual(resolved['destination']['path'],'active.ts' if version==0 else 'moved.ts')
                    self.assertEqual(action['call']['arguments']['use_line'],3+2*version)
                    for endpoint in (action['local_binding'],action['source_use'],resolved['destination'],connection['import'],connection['return']):
                        raw=(root/endpoint['path']).read_bytes()
                        self.assertEqual(raw[endpoint['start_byte']:endpoint['end_byte']],endpoint['excerpt'].encode())
                        self.assertEqual(endpoint['start_line'], 1 + raw[:endpoint['start_byte']].count(b'\n'))
                        self.assertEqual(endpoint['end_line'], endpoint['start_line'] + endpoint['excerpt'].count('\n'))
                    for fmt in ('json', 'compact', 'auto'):
                        for budget in (320, 512, 1024, 4096):
                            bounded = server.result('search_code', {'query':'onClick','mode':'occurrences','path':'panel.tsx', 'format':fmt, 'max_result_bytes':budget})
                            self.assertLessEqual(len(json.dumps(bounded,ensure_ascii=False,separators=(',',':')).encode()), budget)
                            for offered in bounded['structuredContent'].get('continuations', []):
                                self.assertEqual(offered['returned_object'], connection)
                # Reassignment invalidates the simple-binding continuation.
                (root/'panel.tsx').write_text(text.replace('const game','let game').replace(' return <button',' game = external();\n return <button'))
                result=server.result('search_code',{'query':'onClick','mode':'occurrences','path':'panel.tsx'})
                self.assertFalse(any('local_binding' in a for a in result['structuredContent'].get('continuations',[])))

    def test_neighboring_controls_retain_each_receiver(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'actions.ts').write_text('export function controls() { return { act }; }')
            source = ("import { controls } from './actions';\n"
                      "export function Panel() {\n const ui = controls();\n return <>\n"
                      " <button onClick={() => ui.act('pause')}>Pause</button>\n"
                      " <button onClick={() => ui.act('restart')}>Restart</button>\n"
                      " </>;\n}\n")
            (root / 'panel.tsx').write_text(source)
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                result = server.result('search_code', {
                    'query': 'onClick', 'mode': 'occurrences', 'path': 'panel.tsx'
                })
            actions = result['structuredContent']['continuations']
            wanted = source.index("ui.act('restart')")
            self.assertTrue(any(
                use['start_byte'] == wanted and use['excerpt'] == 'ui'
                for action in actions if action.get('returned_object', {}).get('return', {}).get('path') == 'actions.ts'
                for use in [action['source_use'], *action.get('additional_source_uses', [])]
            ))

    def test_direct_use_site_lookup_preserves_stock_evidence_at_tight_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'active.ts').write_text('export function factory() { return { command }; }')
            (root / 'panel.tsx').write_text("import { factory } from './active';\nconst game = factory();")
            args = {'path': 'panel.tsx', 'name': 'factory', 'use_line': 2}
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='0')) as stock:
                original = stock.result('follow_import', args)
            self.assertNotIn('returned_object', json.loads(original['content'][0]['text']))
            budget = len(json.dumps(original, ensure_ascii=False, separators=(',', ':')).encode())
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                result = server.call('follow_import', args)
                self.assertEqual(result['returned_object']['return']['excerpt'], 'return { command };')
                self.assertEqual(result['returned_object']['return']['path'], 'active.ts')
                self.assertEqual(server.result('follow_import', dict(args, max_result_bytes=budget)), original)
                self.assertNotIn('returned_object', server.call('follow_import', {'path': 'panel.tsx', 'name': 'factory'}))
                (root / 'active.ts').write_text('export function factory() { return { name: "' + 'x'*5000 + '" }; }')
                self.assertNotIn('returned_object', server.call('follow_import', args))

    def test_return_evidence_abstains_and_refreshes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            panel = ("import { make } from './state';\n"
                     "export function Panel() { const game = make();\n"
                     " return <button onClick={() => game.command()}>Reset</button>; }\n")
            (root/'panel.tsx').write_text(panel)
            query = {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'}
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                for body in (
                    "if (flag) return { command }; return { command };",
                    "if (flag) { return { command }; }",
                    "return flag ? { command } : { command };",
                    "return { ...other, command };",
                    "return { [key]: command };",
                    "return { get command() { return other; } };",
                    "return { command }; return { command };",
                ):
                    (root/'state.ts').write_text('export function make() { '+body+' }')
                    result = server.result('search_code', query)
                    self.assertTrue(result['structuredContent']['continuations'])
                    self.assertFalse(any('returned_object' in a for a in result['structuredContent']['continuations']), body)
                for declaration in ('async function', 'function*'):
                    (root/'state.ts').write_text(f'export {declaration} make() {{ return {{ command }}; }}')
                    self.assertFalse(any('returned_object' in a for a in server.result('search_code', query)['structuredContent']['continuations']))
                (root/'state.ts').write_text('export function make() { return { command }; } make = other;')
                self.assertFalse(any('returned_object' in a for a in server.result('search_code', query)['structuredContent']['continuations']))
                (root/'state.ts').write_text('export function make() { function nested() { return 1; } return { command }; }')
                result = server.result('search_code', query)
                self.assertEqual(result['structuredContent']['continuations'][0]['returned_object']['return']['excerpt'], 'return { command };')
                (root/'panel.tsx').write_text(panel.replace('Panel()', 'Panel(make: () => unknown)'))
                self.assertNotIn('continuations', server.result('search_code', query)['structuredContent'])
                (root/'panel.tsx').write_text(panel)
                (root/'state.ts').write_text('export function make() { return { changed }; }')
                refreshed = server.result('search_code', query)['structuredContent']['continuations'][0]
                self.assertEqual(refreshed['returned_object']['return']['excerpt'], 'return { changed };')
                (root/'state.ts').write_text('export function make() { return { broken')
                self.assertNotIn('continuations', server.result('search_code', query)['structuredContent'])

    def test_default_and_ambiguous_destinations(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'state.ts').write_text('export function change() { return true; }\n')
            (root/'panel.tsx').write_text("import { change } from './state';\nexport function Panel() { return <button onClick={change}>Switch</button>; }\n")
            query={'query':'onClick','mode':'occurrences','path':'panel.tsx'}
            with Stdio(BINARY,folder,dict(os.environ,ASTROGRAPH_CONTROL_SOURCE='0')) as server:
                stock=server.result('search_code',query)
                self.assertNotIn('continuations',stock['structuredContent'])
            with Stdio(BINARY,folder,dict(os.environ,ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                for fmt in ('json','compact','auto'):
                    result=server.result('search_code',dict(query,format=fmt))
                    self.assertTrue(result['structuredContent'].get('continuations'))
                # A second runtime candidate invalidates use-site resolution.
                (root/'state.tsx').write_text('export function change() { return false; }\n')
                result=server.result('search_code',query)
                self.assertEqual(result['structuredContent']['hits'],stock['structuredContent']['hits'])
                self.assertNotIn('continuations',result['structuredContent'])

    def test_empty_filter_retry_and_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'nested').mkdir()
            (root/'nested'/'panel.tsx').write_text('export const Panel = () => <button onClick={() => true}>Switch</button>;\n')
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                result=server.result('search_code', {'query':'Switch','include':'*nested*'})
                self.assertEqual(result['structuredContent']['hits'],[])
                retry=result['structuredContent']['continuations'][0]
                self.assertEqual(retry['call']['arguments'],{'query':'Switch'})
                self.assertNotIn('start_line',json.dumps(retry))
                self.assertTrue(server.result('search_code',retry['call']['arguments'])['structuredContent']['hits'])
                for budget in (320,512,1024,4096):
                    empty=server.result('search_code',{'query':'Switch'*80,'include':'*nested*','max_result_bytes':budget})
                    self.assertLessEqual(len(json.dumps(empty,ensure_ascii=False,separators=(',',':')).encode()),budget)
                    result=server.result('search_code',{'query':'Switch','max_result_bytes':budget})
                    self.assertLessEqual(len(json.dumps(result,ensure_ascii=False,separators=(',',':')).encode()),budget)

    def test_optional_marker_preserves_exact_stock_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('one', 'two'):
                (root/f'{name}.tsx').write_text(
                    'export const Panel = () => <button onClick={() => true}>Switch</button>;\n')
            for fmt in ('json', 'compact', 'auto'):
                for limit in (1, 2):
                    query = {'query': 'Switch', 'format': fmt, 'limit': limit}
                    with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='0')) as stock:
                        ordinary = stock.result('search_code', query)
                    size = len(json.dumps(ordinary, ensure_ascii=False, separators=(',', ':')).encode())
                    with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as prototype:
                        # The optional marker itself must fit; it cannot evict a hit.
                        marker_size = len(',"continuations_omitted":true')
                        for budget in (size, size + marker_size - 1, size + marker_size):
                            result = prototype.result('search_code', dict(query, max_result_bytes=budget))
                            self.assertLessEqual(len(json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()), budget)
                            self.assertEqual(result['content'], ordinary['content'])
                            for key, value in ordinary['structuredContent'].items():
                                self.assertEqual(result['structuredContent'][key], value)
                            self.assertNotIn('budget_truncated', result['structuredContent'])
                            self.assertNotIn('continuations', result['structuredContent'])
                            self.assertEqual('continuations_omitted' in result['structuredContent'], budget == size + marker_size)

    def test_offered_calls_respect_public_argument_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'state.ts').write_text('export function change() { return true; }\n')
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                for length in (512, 513):
                    # Several legal directory components produce an over-limit relative path.
                    relative = Path('a'*180)/('b'*180)/('c'*(length - 180 - 180 - 2 - len('/panel.tsx')))/'panel.tsx'
                    self.assertEqual(len(relative.as_posix()), length)
                    path = root/relative
                    path.parent.mkdir(parents=True)
                    path.write_text('export const Panel = () => <button onClick={() => true}>Switch</button>;\n')
                    result = server.result('search_code', {'query': 'Switch', 'include': '**/panel.tsx'})
                    hit, = result['structuredContent']['hits']
                    self.assertEqual(hit['path'], relative.as_posix())
                    self.assertEqual(path.read_bytes()[hit['start_byte']:hit['end_byte']], hit['excerpt'].encode())
                    offered = result['structuredContent'].get('continuations', [])
                    self.assertEqual(len(offered), 1 if length == 512 else 0)
                    for action in offered:
                        self.assertTrue(server.result(action['call']['name'], action['call']['arguments'])['structuredContent']['hits'])
                    if length == 513:
                        with self.assertRaises(ValueError):
                            server.result('search_code', {'query':'onClick', 'mode':'occurrences', 'path':relative.as_posix()})
                    path.unlink()
                for letter in ('x', 'ø'):
                    for length in (512, 513):
                        name = letter * length
                        (root/'panel.tsx').write_text(
                            f"import {{ change as {name} }} from './state';\n"
                            f'export function Panel() {{ return <button onClick={{{name}}}>Switch</button>; }}\n')
                        result = server.result('search_code', {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'})
                        hit, = result['structuredContent']['hits']
                        self.assertEqual(hit['path'], 'panel.tsx')
                        self.assertEqual((root/'panel.tsx').read_bytes()[hit['start_byte']:hit['end_byte']], hit['excerpt'].encode())
                        offered = result['structuredContent'].get('continuations', [])
                        self.assertEqual(len(offered), 1 if length == 512 else 0)
                        for action in offered:
                            self.assertEqual(server.call(action['call']['name'], action['call']['arguments'])['status'], 'resolved')
                        if length == 513:
                            with self.assertRaises(ValueError):
                                server.result('follow_import', {'path':'panel.tsx', 'name':name})


if __name__ == '__main__':
    unittest.main()
