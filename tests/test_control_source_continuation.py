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
                            self.assertEqual(error['message'], retry if type(limit) is int and limit > 10 else stock)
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

    def test_exact_callee_selection_from_returned_member(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = ("// ø 🎛\r\nfunction outerRelease() { return 'outer'; }\r\n"
                      "function execute() { return outerRelease(); }\r\n"
                      "export function controls() {\r\n"
                      " function release() { return 'actual'; }\r\n"
                      " function execute() { return release(); }\r\n"
                      " return { act: execute };\r\n}\r\n")
            (root / 'active.ts').write_bytes(source.encode())
            (root / 'panel.tsx').write_text("import { controls } from './active';\n"
                "function Panel() { const ui = controls();\n"
                "return <button onClick={() => ui.act()}>Restart</button>; }\n")
            with Stdio(BINARY, folder) as server:
                args = dict(repo=folder, symbol_id='active.ts::execute#function', direction='callees')
                with self.assertRaisesRegex(ValueError, 'absent or ambiguous'):
                    server.call('get_call_hierarchy', args)
                target = server.call('read_source', dict(path='panel.tsx', start_line=3,
                    end_line=3, max_result_bytes=4000))['verified_handlers'][0]['member_target']
                exact_id = target['symbol_id']
                base, _, suffix = exact_id.partition('@')
                start, end, source_id = suffix.split(':')
                self.assertEqual((int(start), int(end)),
                                 (target['start_byte'], target['end_byte']))
                # Identical bytes under a different relative path are another source.
                (root / 'peer.ts').write_bytes(source.encode())
                with self.assertRaisesRegex(ValueError, 'stale declaration selection'):
                    peer_id = exact_id.replace('active.ts::', 'peer.ts::', 1)
                    server.call('get_call_hierarchy', dict(args, symbol_id=peer_id))
                result = server.call('get_call_hierarchy', dict(args, symbol_id=target['symbol_id']))
                self.assertEqual(result['source']['excerpt'], 'function execute() { return release(); }')
                self.assertEqual(result['call_count'], 1)
                row = result['callees'][0]
                self.assertEqual(row['status'], 'resolved')
                self.assertEqual(row['call_site']['excerpt'], 'release()')
                self.assertEqual(row['destination']['excerpt'], "function release() { return 'actual'; }")
                raw = source.encode()
                for endpoint in (result['source'], row['call_site'], row['destination']):
                    self.assertEqual(raw[endpoint['start_byte']:endpoint['end_byte']], endpoint['excerpt'].encode())
                    self.assertEqual(endpoint['start_line'], 1 + raw[:endpoint['start_byte']].count(b'\n'))
                outer = b'function execute() { return outerRelease(); }'
                first = raw.index(outer)
                last = first + len(outer)
                selection = f'{base}@{first}:{last}:{source_id}'
                peer = server.call('get_call_hierarchy', dict(args, symbol_id=selection))
                self.assertEqual(peer['source']['excerpt'].encode(), outer)
                self.assertEqual(peer['callees'][0]['call_site']['excerpt'], 'outerRelease()')
                self.assertEqual(peer['callees'][0]['destination']['excerpt'], "function outerRelease() { return 'outer'; }")
                for bad in (f'{base}@{first+1}:{last}:{source_id}',
                            f'{base}@{first}:{last-1}:{source_id}',
                            f'{base}@-1:{last}:{source_id}',
                            f'{base}@{first}:{2**40}:{source_id}',
                            f'{base}@true:{last}:{source_id}',
                            f'{base}@{first}:{last}:wrong',
                            selection + ':extra', base + '@', None):
                    with self.subTest(bad=bad), self.assertRaises(ValueError):
                        server.call('get_call_hierarchy', dict(args, symbol_id=bad))
                with self.assertRaisesRegex(ValueError, 'only.*callees'):
                    server.call('get_call_hierarchy', dict(args, direction='callers', symbol_id=selection))
                with self.assertRaises(ValueError):
                    other_name = selection.replace('::execute#function', '::controls#function')
                    server.call('get_call_hierarchy', dict(args, symbol_id=other_name))

    def test_verified_citations_preserve_prior_bytes_and_fallback(self):
        # Independent labels, quoted UTF-8 paths, original CRLF bytes and a clipped peer.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = 'panel "é".tsx'
            hook = ("// ø 🎛\r\nexport function controls() {\r\n"
                    " function actual() { return 1; }\r\n"
                    " return { act: actual };\r\n}\r\n")
            panel = ("import { controls } from './active';\r\n"
                     "function Panel() { const ui = controls();\r\n"
                     " return <>\r\n"
                     " <button onClick={() => ui.act()}>First</button>\r\n"
                     " <button onClick={() => other.act()}>Unknown</button>\r\n"
                     " <button onClick={() => ui.act()}>Second</button>\r\n"
                     " <button onClick={() =>\r\n"
                     " ui.act()}>Clipped</button></>; }\r\n")
            (root / path).write_bytes(panel.encode())
            for name in ('active.ts', 'inactive.ts'):
                (root / name).write_bytes(hook.encode())
            args = dict(path=path, start_line=3, end_line=7, max_result_bytes=4000)
            env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
            def encoded(value):
                return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
            with Stdio(BINARY, folder, env) as server:
                result = server.call('read_source', args)
                self.assertEqual(len(result['verified_handlers']), 2)
                for row, line in zip(result['verified_handlers'], (4, 6), strict=True):
                    self.assertEqual(row['citations'], {
                        'handler': f'{path}:{line}', 'local_binding': f'{path}:2',
                        'import': f'{path}:1', 'return': 'active.ts:4',
                        'member_target': 'active.ts:3'})
                prior = json.loads(json.dumps(result))
                for row in prior['verified_handlers']:
                    row.pop('citations')
                returns = json.loads(json.dumps(prior))
                for row in returns['verified_handlers']:
                    row['citations'] = {'return': 'active.ts:4'}
                for adapter in ('cli', 'mcp'):
                    def wire(value):
                        return encoded(value) if adapter == 'cli' else encoded(dict(
                            content=[dict(type='text', text=encoded(value).decode())]))
                    for expected in (result, returns, prior):
                        cap = len(wire(expected))
                        if adapter == 'mcp':
                            observed = encoded(server.result('read_source', dict(args, max_result_bytes=cap)))
                        else:
                            observed = subprocess.check_output([BINARY, 'read-source', '--root', folder,
                                '--max-result-bytes', str(cap), path, '3', '7'], env=env).rstrip(b'\n')
                        self.assertEqual(observed, wire(expected))
                self.assertEqual(result['excerpt'].encode(), b''.join(panel.encode().splitlines(keepends=True)[2:7]))

    def test_range_resolves_called_returned_member(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            hook = ("// ø 🎛\r\nexport function controls() {\r\n"
                    " function release() { return 1; }\r\n"
                    " function actual() { return release(); }\r\n"
                    " return { act: actual };\r\n}\r\n")
            panel = ("import { controls } from './active';\r\n"
                     "function Panel() { const ui = controls();\r\n"
                     " return <button onClick={() => ui.act()}>Restart</button>;\r\n}\r\n")
            (root / 'active.ts').write_bytes(hook.encode())
            (root / 'panel.tsx').write_bytes(panel.encode())
            env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
            args = dict(path='panel.tsx', start_line=3, end_line=3, max_result_bytes=4000)
            with Stdio(BINARY, folder, env) as server:
                value = server.call('read_source', args)
                target = value['verified_handlers'][0]['member_target']
                declaration = b'function actual() { return release(); }'
                raw = hook.encode()
                self.assertEqual({k: v for k, v in target.items() if k != 'symbol_id'}, dict(member='act', name='actual', path='active.ts',
                    start_line=4, end_line=4, start_byte=raw.index(declaration),
                    end_byte=raw.index(declaration) + len(declaration)))
                reopened = server.call('read_source', dict(path=target['path'],
                    start_line=target['start_line'], end_line=target['end_line']))
                self.assertEqual(reopened['excerpt'].encode(), b' ' + declaration + b'\r\n')
                cli = subprocess.run([BINARY, 'read-source', '--root', folder,
                    '--max-result-bytes', '4000', 'panel.tsx', '3', '3'],
                    capture_output=True, check=True, env=env)
                self.assertEqual(json.loads(cli.stdout), value)
                # Preserve the complete prior connection at its exact adapter budget.
                prior = json.loads(json.dumps(value))
                prior['verified_handlers'][0].pop('member_target')
                prior['verified_handlers'][0].pop('citations')
                for adapter in ('cli', 'mcp'):
                    wire = prior if adapter == 'cli' else dict(content=[dict(type='text',
                        text=json.dumps(prior, ensure_ascii=False, separators=(',', ':')))])
                    budget = len(json.dumps(wire, ensure_ascii=False, separators=(',', ':')).encode())
                    if adapter == 'mcp':
                        self.assertEqual(server.call('read_source', dict(args, max_result_bytes=budget)), prior)
                    else:
                        reply = subprocess.run([BINARY, 'read-source', '--root', folder,
                            '--max-result-bytes', str(budget), 'panel.tsx', '3', '3'],
                            capture_output=True, check=True, env=env)
                        self.assertEqual(json.loads(reply.stdout), prior)
                for body in ('function actual() {} actual = other; return { act: actual };',
                             'function actual() {} return { act: actual, act: actual };',
                             'const actual = () => {}; return { act: actual };',
                             '''function actual() {} function actual() { return 2; } return { act: actual };''',
                             'declare function actual(): void; return { act: actual };',
                             'return { act: missing };'):
                    (root / 'active.ts').write_text('export function controls() { ' + body + ' }')
                    result = server.call('read_source', args)
                    self.assertFalse(any('member_target' in x for x in result.get('verified_handlers', [])), body)
                # Literal punctuation is not optional syntax. Quoted and escaped keys are parsed facts.
                (root / 'panel.tsx').write_bytes(panel.replace('ui.act()', 'ui.act("? : ?. ")').encode())
                for key in ("'act'", r"'\u0061ct'"):
                    (root / 'active.ts').write_bytes(hook.replace('act: actual', key + ': actual').encode())
                    result = server.call('read_source', args)
                    self.assertEqual(result['verified_handlers'][0]['member_target']['name'], 'actual')

                (root / 'active.ts').write_bytes(hook.encode())
                nested = "ui.act(); consume(() => ui.unrelated());"
                (root / 'panel.tsx').write_bytes(panel.replace('ui.act()', '{ ' + nested + ' }').encode())
                result = server.call('read_source', args)
                self.assertEqual(result['verified_handlers'][0]['member_target']['name'], 'actual')

                # Even an optional second property makes the called member ambiguous.
                (root / 'active.ts').write_bytes(hook.replace('act: actual', 'act: actual, other: release').encode())
                (root / 'panel.tsx').write_bytes(panel.replace('ui.act()', '{ ui.act(); ui.other?.(); }').encode())
                result = server.call('read_source', args)
                self.assertNotIn('member_target', result['verified_handlers'][0])

                (root / 'active.ts').write_bytes(hook.encode())
                for use in ('ui.act', "ui['act']()", 'ui.act.call(null)', '(() => ui.act())',
                            'ui.act?.()', '{ ui.act(); other?.act(); }',
                            '{ ui.act(); (other.act)(); }',
                            '{ ui.act(); (0, other.act)(); }',
                            '{ ui.act(); (flag ? other.act : ui.act)(); }',
                            '{ ui.act(); (other.act || ui.act)(); }'):
                    (root / 'panel.tsx').write_bytes(panel.replace('ui.act()', use).encode())
                    result = server.call('read_source', args)
                    self.assertFalse(any('member_target' in x for x in result.get('verified_handlers', [])), use)

    def test_range_includes_verified_handler_connection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'checkout'
            root.mkdir()
            alternate = Path(folder) / 'alternate'
            subprocess.run(['git', 'init', '-q', root], check=True)
            hook = b"export function controls() { return { act }; }\r\n"
            for name in ('active.ts', 'edited.ts'):
                (root / name).write_bytes(hook)
            panel = ("import { controls } from './active';\r\n"
                     "// ø 🎛\r\n"
                     "export function Panel() {\r\n"
                     " const ui = controls();\r\n"
                     " return <>\r\n"
                     " <button onClick={() =>\r\n"
                     "   ui.act('restart')}>Restart</button>\r\n"
                     " <button onClick={() => ui.act('pause')}>Pause</button>\r\n"
                     " </>;\r\n}\r\n")
            file = root / 'panel.tsx'
            file.write_bytes(panel.encode())
            subprocess.run(['git', '-C', root, 'add', '.'], check=True)
            subprocess.run(['git', '-C', root, '-c', 'user.name=Astrograph test',
                            '-c', 'user.email=test@example.invalid',
                            'commit', '-qm', 'Fixture'], check=True)
            subprocess.run(['git', '-C', root, 'worktree', 'add', '-q', '--detach', alternate], check=True)
            args = dict(path='panel.tsx', start_line=6, end_line=7)
            env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
            env.pop('ASTROGRAPH_CONTROL_SOURCE', None)
            with Stdio(BINARY, str(root), env) as server, Stdio(BINARY, str(alternate), env) as other:
                result = server.call('read_source', dict(args, max_result_bytes=4000))
                link, = result['verified_handlers']
                self.assertEqual(link['citations'], {
                    'handler': 'panel.tsx:6-7', 'local_binding': 'panel.tsx:4',
                    'import': 'panel.tsx:1', 'return': 'active.ts:1'})
                self.assertEqual(link['return']['path'], 'active.ts')
                self.assertEqual(link['return']['excerpt'], 'return { act };')
                self.assertEqual(link['local_binding']['excerpt'], 'ui = controls()')
                self.assertEqual(link['handler']['start_line'], 6)
                self.assertEqual(link['handler']['end_line'], 7)
                for anchor, path in ((link['local_binding'], file), (link['return'], root / 'active.ts'),
                                     (link['import'], file)):
                    raw = path.read_bytes()
                    self.assertEqual(raw[anchor['start_byte']:anchor['end_byte']], anchor['excerpt'].encode())
                    self.assertEqual(anchor['start_line'], 1 + raw[:anchor['start_byte']].count(b'\n'))
                for first, last in ((6, 6), (7, 7)):
                    with self.subTest(first=first, last=last):
                        ordinary = server.call('read_source', dict(args, start_line=first, end_line=last))
                        self.assertEqual(ordinary['status'], 'current')
                        self.assertNotIn('verified_handlers', ordinary)
                range_only = {key: value for key, value in result.items() if key != 'verified_handlers'}
                unlinked = dict(content=[dict(type='text', text=json.dumps(
                    range_only, ensure_ascii=False, separators=(',', ':')))])
                tight = max(320, len(json.dumps(unlinked, ensure_ascii=False, separators=(',', ':')).encode()))
                self.assertEqual(server.call('read_source', dict(args, max_result_bytes=tight)), range_only)
                file.write_bytes(panel.replace("'./active'", "'./edited'").encode())
                next_link, = server.call('read_source', args)['verified_handlers']
                alternate_link, = other.call('read_source', args)['verified_handlers']
                self.assertEqual(next_link['citations']['return'], 'edited.ts:1')
                self.assertEqual(alternate_link['citations']['return'], 'active.ts:1')
                self.assertEqual(next_link['return']['path'], 'edited.ts')
                self.assertEqual(alternate_link['return']['path'], 'active.ts')
                self.assertEqual(next_link['return']['excerpt'], alternate_link['return']['excerpt'])
                rejected = (
                    panel.replace("ui.act('restart')", "other.act('restart')"),
                    panel.replace("ui.act('restart')", "ui.unrelated('restart')"),
                    panel.replace("ui.act('restart')", "ui['act']('restart')"),
                    panel.replace("ui.act('restart')", "ui.act('restart'); other.act()"),
                    panel.replace('const ui', 'let ui'),
                    panel.replace('Panel()', 'Panel({ controls })'),
                    panel.replace("'./active'", "'./missing'"),
                )
                for changed in rejected:
                    with self.subTest(source=changed):
                        file.write_bytes(changed.encode())
                        self.assertNotIn('verified_handlers', server.call('read_source', args))
                file.write_bytes(panel.encode())
                for body in ('if (flag) return { act }; return { act };',
                             'return { ...other, act };',
                             'return { get act() { return other; } };',
                             'return { act, act: other };',
                             'return { unrelated };'):
                    with self.subTest(return_body=body):
                        (root / 'active.ts').write_text(f'export function controls() {{ {body} }}')
                        self.assertNotIn('verified_handlers', server.call('read_source', args))
                (root / 'active.ts').write_bytes(hook)
                (root / 'active.tsx').write_bytes(hook)
                self.assertNotIn('verified_handlers', server.call('read_source', args))

    def test_range_links_independent_handlers_in_source_order(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'first.ts').write_text('export function first() { return { act }; }')
            (root / 'second.ts').write_text('export function second() { return { play }; }')
            header = ("import { first } from './first';\n"
                      "import { second } from './second';\n"
                      "function Panel() { const a = first(); const b = second();\n"
                      " return <>\n")
            left = " <button onClick={() => a.act()}>First</button>\n"
            unsupported = " <button onClick={() => unknown()}>Other</button>\n"
            right = " <button onClick={() => b.play()}>Second</button>\n"
            clipped = " <button onClick={() =>\n"
            footer = " </>; }\n"
            panel = root / 'panel.tsx'
            panel.write_text(header + left + unsupported + right + clipped + " a.act()}>Clipped</button>\n" + footer)
            env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
            env.pop('ASTROGRAPH_CONTROL_SOURCE', None)
            args = dict(path='panel.tsx', start_line=4, end_line=8)
            with Stdio(BINARY, folder, env) as server:
                result = server.call('read_source', args)
                rows = result['verified_handlers']
                self.assertEqual([(x['handler']['start_line'], x['return']['path']) for x in rows],
                                 [(5, 'first.ts'), (7, 'second.ts')])
                self.assertEqual([x['local_binding']['excerpt'] for x in rows], ['a = first()', 'b = second()'])
                self.assertEqual(result['excerpt'], " return <>\n" + left + unsupported + right + clipped)
                plain = {key: value for key, value in result.items() if key != 'verified_handlers'}
                prior_rows = json.loads(json.dumps(rows))
                for row in prior_rows:
                    row.pop('citations')
                prefix = dict(plain, verified_handlers=prior_rows[:1])
                def wire_size(value):
                    text = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
                    return len(json.dumps(dict(content=[dict(type='text', text=text)]),
                                          ensure_ascii=False, separators=(',', ':')).encode())
                # One complete entry fits. The omission marker is optional at this boundary.
                self.assertEqual(server.call('read_source', dict(args, max_result_bytes=wire_size(prefix))), prefix)
                marked = dict(prefix, verified_handlers_omitted=True)
                self.assertEqual(server.call('read_source', dict(args, max_result_bytes=wire_size(marked))), marked)
                self.assertEqual(server.call('read_source', dict(args, max_result_bytes=wire_size(plain))), plain)
                # The CLI charges its direct JSON rather than the MCP envelope.
                for expected in (prefix, marked, plain):
                    budget = max(320, len(json.dumps(expected, ensure_ascii=False, separators=(',', ':')).encode()))
                    reply = subprocess.run(
                        [BINARY, 'read-source', '--root', folder, '--max-result-bytes', str(budget),
                         'panel.tsx', '4', '8'], env=env, capture_output=True, check=True)
                    self.assertEqual(json.loads(reply.stdout), expected)
                    self.assertLessEqual(len(reply.stdout.rstrip(b'\n')), budget)

                # Reject only the mutated receiver; its independent neighbor survives.
                panel.write_text((header + left + unsupported + right + footer).replace(
                    'const a = first();', 'const a = first(); a.act = replacement;'))
                surviving = server.call('read_source', args)
                self.assertEqual([(x['handler']['start_line'], x['return']['path'])
                                  for x in surviving['verified_handlers']], [(7, 'second.ts')])

                # Seven valid attributes still yield only the first six connections.
                panel.write_text(header + left * 7 + footer)
                repeated = server.call('read_source', dict(path='panel.tsx', start_line=4, end_line=12))
                self.assertEqual([x['handler']['start_line'] for x in repeated['verified_handlers']],
                                 list(range(5, 11)))
                # Unsupported candidates count toward the analysis bound as well.
                panel.write_text(header + unsupported * 6 + right + footer)
                bounded = server.call('read_source', dict(path='panel.tsx', start_line=4, end_line=12))
                self.assertNotIn('verified_handlers', bounded)
                self.assertEqual(bounded['excerpt'], ' return <>\n' + unsupported * 6 + right + footer)

    def test_range_withholds_written_receiver_members(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'active.ts').write_text('export function controls() { return { act }; }\n')
            panel = ("import { controls } from './active';\n"
                     "export function Panel() {\n"
                     " const ui = controls(); MUTATION\n"
                     " return <button onClick={() => ui.act()}>Restart</button>;\n}\n")
            args = dict(path='panel.tsx', start_line=4, end_line=4, max_result_bytes=4000)
            env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
            env.pop('ASTROGRAPH_CONTROL_SOURCE', None)
            mutations = (
                'ui.act = replacement;', "ui['act'] = replacement;",
                'ui[key] = replacement;', '(ui).act = replacement;',
                'ui.act ||= replacement;', 'ui.act++;', '--ui[key];',
                'delete ui.act;', 'delete ui[key];',
                '({ value: ui.act } = replacement);',
                '[ui[key]] = replacement;',
                'for (ui.act of replacements) {}',
                'for (ui[key] in replacements) {}',
                'const later = () => { ui.act = replacement; };',
                # Any direct member write invalidates this conservative source proof.
                'ui.other = replacement;',
            )
            controls = ('', 'consume(ui.act);',
                        'const other = {}; other.act = replacement;',
                        'const other = {}; other[ui.act] = replacement;',
                        '{ const ui = {}; ui.act = replacement; }',
                        'function shadow(ui) { ui.act = replacement; }')
            with Stdio(BINARY, folder, env) as server, Stdio(
                    BINARY, folder, dict(env, ASTROGRAPH_CONTROL_SOURCE='1')) as search_server:
                for mutation in mutations + controls:
                    with self.subTest(mutation=mutation):
                        source = panel.replace('MUTATION', mutation)
                        (root / 'panel.tsx').write_text(source)
                        wire = server.result('read_source', args)
                        result = json.loads(wire['content'][0]['text'])
                        cli = subprocess.run(
                            [BINARY, 'read-source', '--root', folder,
                             '--max-result-bytes', '4000', 'panel.tsx', '4', '4'],
                            env=env, capture_output=True, check=True)
                        self.assertEqual(json.loads(cli.stdout), result)
                        self.assertEqual(result['status'], 'current')
                        raw = source.encode()
                        self.assertEqual(raw[result['start_byte']:result['end_byte']],
                                         result['excerpt'].encode())
                        self.assertEqual(result['excerpt'], source.splitlines(keepends=True)[3])
                        self.assertEqual('verified_handlers' in result, mutation in controls)
                        self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                                           separators=(',', ':')).encode()), 4000)
                        # Search evidence retains its existing source-use semantics.
                        search = search_server.result('search_code', dict(
                            query='onClick', mode='occurrences', path='panel.tsx'))
                        self.assertTrue(any('local_binding' in action for action in
                                            search['structuredContent'].get('continuations', [])))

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
            raw = source.encode()
            self.assertEqual(len(result['structuredContent']['hits']), 2)
            self.assertEqual(result['structuredContent']['hits'][0]['excerpt'],
                             result['structuredContent']['hits'][1]['excerpt'])
            def assert_pair(action, index, label):
                self.assertEqual(action['hit_index'], index)
                handler = f"() => ui.act('{label}')".encode()
                start = raw.index(handler)
                self.assertEqual(action['handler']['start_byte'], start)
                self.assertEqual(action['handler']['end_byte'], start + len(handler))
                self.assertEqual(action['source_use']['start_byte'], raw.index(b'ui.act', start))
                self.assertEqual(action['source_use']['excerpt'], 'ui')
                self.assertEqual(action['returned_object']['return']['path'], 'actions.ts')
                self.assertNotIn('additional_source_uses', action)

            for index, label in enumerate(('pause', 'restart')):
                own = [a for a in actions if a.get('hit_index') == index]
                self.assertEqual(len(own), 1)
                action, = own
                assert_pair(action, index, label)
                # Both receivers remain present: swapping them must still fail.
                swapped = dict(action, source_use=actions[1-index]['source_use'])
                with self.assertRaises(AssertionError):
                    assert_pair(swapped, index, label)

    def test_multiline_pairing_refresh_and_unsupported_handlers(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            active = b'export function controls() { return { act }; }\n'
            moved = "// ø 🎛\r\nexport function controls() { return { changed }; }\r\n".encode()
            (root/'active.ts').write_bytes(active)
            (root/'moved.ts').write_bytes(moved)
            panel = ("import { controls } from './active';\n"
                     "// ø 🎛\nexport function Panel() {\n const ui = controls();\n return <>\n"
                     " <button onClick={() => ui.act('pause')}>Pause</button>\n"
                     " <button onClick={() => {\n  ui.act('restart');\n  ui.canvas.current?.focus();\n }}>Restart</button>\n"
                     " </>;\n}\n")
            args = {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'}

            def endpoint(observed, path, text, start=None):
                raw = (root/path).read_bytes()
                expected = text.encode()
                start = raw.index(expected) if start is None else start
                self.assertEqual(observed, dict(path=path, start_byte=start,
                    end_byte=start+len(expected), excerpt=text,
                    start_line=1+raw[:start].count(b'\n'),
                    end_line=1+raw[:start+len(expected)].count(b'\n')))

            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                for version in (0, 1):
                    source = panel if version == 0 else panel.replace('./active', './moved').replace('\n', '\r\n')
                    (root/'panel.tsx').write_bytes(source.encode())
                    for fmt in ('json', 'compact', 'auto'):
                        query = dict(args, format=fmt)
                        ordinary = server.result('search_code', query)
                        actions = ordinary['structuredContent']['continuations']
                        self.assertEqual(len(actions), 2)
                        for index, handler in enumerate(("() => ui.act('pause')", "() => {\n  ui.act('restart');\n  ui.canvas.current?.focus();\n }")):
                            if version:
                                handler = handler.replace('\n', '\r\n')
                            action, = [a for a in actions if a['hit_index'] == index]
                            endpoint(action['handler'], 'panel.tsx', handler)
                            endpoint(action['matched_attribute'], 'panel.tsx', 'onClick',
                                     source.encode().index(b'onClick', source.encode().index(handler.encode())-10))
                            endpoint(action['source_use'], 'panel.tsx', 'ui', source.encode().index(b'ui.act', source.encode().index(handler.encode())))
                            endpoint(action['local_binding'], 'panel.tsx', 'ui = controls()')
                            evidence = action['returned_object']
                            endpoint(evidence['import'], 'panel.tsx', source.splitlines()[0])
                            endpoint(evidence['return'], 'moved.ts' if version else 'active.ts',
                                     'return { changed };' if version else 'return { act };')
                            resolved = server.call(action['call']['name'], action['call']['arguments'])
                            endpoint(resolved['use_site'], 'panel.tsx', 'controls', source.encode().index(b'controls();'))
                            self.assertEqual(resolved['destination']['path'], 'moved.ts' if version else 'active.ts')
                        # Compare source rows at the same ordinary and tight budgets.
                        with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='0')) as stock:
                            baseline = stock.result('search_code', query)
                            exact = len(json.dumps(baseline, ensure_ascii=False, separators=(',', ':')).encode())
                            for budget in (320, 512, 1024, exact, 4096, 16384):
                                bounded_args = dict(query, max_result_bytes=budget)
                                original = stock.result('search_code', bounded_args)
                                bounded = server.result('search_code', bounded_args)
                                self.assertLessEqual(len(json.dumps(bounded, ensure_ascii=False, separators=(',', ':')).encode()), budget)
                                self.assertEqual(bounded['content'], original['content'])
                                for key, value in original['structuredContent'].items():
                                    self.assertEqual(bounded['structuredContent'][key], value)
                                for action in bounded['structuredContent'].get('continuations', []):
                                    self.assertIn(action, actions)
                for handler in ("() => flag ? ui.act() : other.act()",
                                "() => { ui.act(); other.act(); }",
                                "() => ui[key]()", "() => { ui.act(); other[key](); }",
                                "() => { ui.act(); make().act(); }", "() => { ui.act(); this.act(); }",
                                "() => () => ui.act()", "ui.act",
                                "() => external(ui)"):
                    (root/'panel.tsx').write_text(panel.replace("() => ui.act('pause')", handler))
                    result = server.result('search_code', args)['structuredContent']
                    self.assertFalse(any(a['hit_index'] == 0 for a in result.get('continuations', [])), handler)
                    self.assertTrue(any(a['hit_index'] == 1 for a in result.get('continuations', [])), handler)

                (root/'panel.tsx').write_text(panel.replace('const ui', 'let ui'))
                self.assertFalse(server.result('search_code', args)['structuredContent'].get('continuations'))
                # Preserve the source rows when an optional handler spans more
                # than the maximum source excerpt.
                oversized = "() => {\n" + "// padding\n" * 410 + "ui.act();\n}"
                (root/'panel.tsx').write_text(panel.replace("() => ui.act('pause')", oversized))
                bounded = server.result('search_code', args)['structuredContent']
                self.assertEqual(len(bounded['hits']), 2)
                self.assertFalse(any(a['hit_index'] == 0 for a in bounded.get('continuations', [])))

    def test_same_line_controls_and_nested_imported_helper(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'state.ts').write_text('export function change(value: unknown) { return value; }\nexport function controls() { return { act }; }')
            source = ("import { change } from './state';\n"
                      "export function Panel({ update }) { return <>"
                      "\n<button onClick={change}>First</button>\n"
                      "<button onClick={() => update(s => change(s))}>Second</button></>; }")
            (root/'panel.tsx').write_text(source)
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                result = server.result('search_code', {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'})['structuredContent']
                self.assertEqual(len(result['hits']), 2)
                actions = result['continuations']
                self.assertEqual(len(actions), 2)
                raw = source.encode()
                for index, (action, handler) in enumerate(zip(actions, ('change', '() => update(s => change(s))'))):
                    start = raw.index(handler.encode(), raw.index(b'onClick'))
                    self.assertEqual(action['hit_index'], index)
                    self.assertEqual(action['handler']['start_byte'], start)
                    self.assertEqual(action['handler']['excerpt'], handler)
                    self.assertEqual(action['source_use']['start_byte'], raw.index(b'change', start))
                    self.assertEqual(action['call']['arguments']['name'], 'change')
                (root/'panel.tsx').write_text(source.replace('update(s => change(s))', '() => change(0)'))
                unused = server.result('search_code', {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'})['structuredContent']
                self.assertEqual([a['hit_index'] for a in unused['continuations']], [0])
                # A word in a comment must not adopt a neighboring handler.
                (root/'panel.tsx').write_text(source + '\n// onClick\n')
                result = server.result('search_code', {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'})['structuredContent']
                self.assertFalse(any(a['hit_index'] == 2 for a in result['continuations']))
                # follow_import's line-based use site cannot distinguish these imports.
                (root/'panel.tsx').write_text(source.replace('\n<button', '<button'))
                result = server.result('search_code', {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'})['structuredContent']
                self.assertNotIn('continuations', result)
                # Several matched attributes on one line share a row, not a receiver.
                source = ("import { controls } from './state';\n"
                          "export function Panel() { const ui = controls();\n return <>"
                          "<button onClick={() => ui.act('pause')}>Pause</button>"
                          "<button onClick={() => ui.act('restart')}>Restart</button></>; }")
                (root/'panel.tsx').write_text(source)
                result = server.result('search_code', {'query':'onClick', 'mode':'occurrences', 'path':'panel.tsx'})['structuredContent']
                self.assertEqual(len(result['hits']), 1)
                self.assertEqual([a['hit_index'] for a in result['continuations']], [0, 0])
                self.assertEqual([a['source_use']['start_byte'] for a in result['continuations']],
                                 [source.encode().index(f"ui.act('{label}')".encode()) for label in ('pause', 'restart')])

    def test_direct_use_site_lookup_preserves_stock_evidence_at_tight_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'active.ts').write_text('export function factory() { return { command }; }')
            (root / 'panel.tsx').write_text("import { factory } from './active';\nconst game = factory();")
            args = {'path': 'panel.tsx', 'name': 'factory', 'use_line': 2}
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='0')) as stock:
                original = stock.result('follow_import', args)
            self.assertEqual(json.loads(original['content'][0]['text'])['returned_object']['return']['excerpt'], 'return { command };')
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

    def test_direct_eval_cannot_prove_returned_callable(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'panel.tsx').write_text("import { make } from './state';\n"
                                         "const ui = make();\n"
                                         "<button onClick={() => ui.act()}/>;\n")
            factory = ("export function make() {\n"
                       " function execute() { return 'original'; }\n"
                       " function replacement() { return 'replacement'; }\n"
                       " return { act: execute };\n}\n")
            cases = [
                factory.replace(' return {', " eval('execute = replacement');\n return {"),
                factory.replace(' return {', " (eval)('execute = replacement');\n return {"),
                factory + "function replacement() { return { act: () => 'replacement' }; }\n"
                          "eval('make = replacement');\n",
            ]
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_NO_CACHE='1')) as server:
                for source in cases:
                    with self.subTest(source=source):
                        (root/'state.ts').write_text(source)
                        imported = server.call('follow_import', dict(path='panel.tsx', name='make', use_line=2))
                        self.assertEqual(imported['status'], 'resolved')
                        self.assertNotIn('returned_object', imported)
                        result = server.call('read_source', dict(path='panel.tsx', start_line=3, end_line=3, max_result_bytes=4000))
                        self.assertFalse(any('member_target' in row for row in result.get('verified_handlers', [])))

    def test_prototype_setter_cannot_prove_returned_callable(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'panel.tsx').write_text("import { make } from './state';\n"
                                         "const ui = make();\n"
                                         "<button onClick={() => ui.__proto__()}/>;\n")
            (root/'state.ts').write_text("export function make() {\n"
                                        " function execute() { return 'original'; }\n"
                                        " function replacement() { return 'replacement'; }\n"
                                        " Object.defineProperty(execute, '__proto__', { value: replacement });\n"
                                        " return { '__proto__': execute };\n}\n")
            with Stdio(BINARY, folder, dict(os.environ, ASTROGRAPH_NO_CACHE='1')) as server:
                imported = server.call('follow_import', dict(path='panel.tsx', name='make', use_line=2))
                self.assertEqual(imported['status'], 'resolved')
                self.assertNotIn('returned_object', imported)
                result = server.call('read_source', dict(path='panel.tsx', start_line=3, end_line=3, max_result_bytes=4000))
                self.assertFalse(any('member_target' in row for row in result.get('verified_handlers', [])))

    def test_ordinary_import_return_abstains_on_unsupported_or_ambiguous_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = "import { make } from './state';\nconst game = make();\n"
            (root/'panel.tsx').write_text(source)
            args = dict(path='panel.tsx', name='make', use_line=2)
            env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
            env.pop('ASTROGRAPH_CONTROL_SOURCE', None)
            with Stdio(BINARY, folder, env) as server:
                for declaration in (
                    'function make() { if (flag) return { command }; return { command }; }',
                    'function make() { if (flag) { return { command }; } }',
                    'function make() { return flag ? { command } : { command }; }',
                    'function make() { return { ...other, command }; }',
                    'function make() { return { [key]: command }; }',
                    'function make() { return { get command() { return other; } }; }',
                    'function make() { return { command() {} }; }',
                    'function make() { return { command }; return { command }; }',
                    'async function make() { return { command }; }',
                    'function* make() { return { command }; }',
                    'const make = () => ({ command });',
                    'function make() { return { command }; } make = other;',
                    'function make() { return { broken',
                    'function make(): void; function make() { return { command }; }',
                ):
                    with self.subTest(declaration=declaration):
                        (root/'state.ts').write_text('export ' + declaration)
                        result = server.call('follow_import', args)
                        self.assertNotIn('returned_object', result)
                (root/'state.ts').write_text('export function make() { function nested() { return 1; } return { command }; }')
                self.assertEqual(server.call('follow_import', args)['returned_object']['return']['excerpt'], 'return { command };')
                for ambiguous in (
                    "import { make } from './state';\nfunction f(make: any) { make(); }",
                    source.replace('make();', 'make(); make();'),
                    source.replace('import {', 'import type {'),
                ):
                    (root/'panel.tsx').write_text(ambiguous)
                    result = server.call('follow_import', args)
                    self.assertEqual(result['status'], 'unresolved')
                    self.assertNotIn('returned_object', result)
                (root/'panel.tsx').write_text(source)
                (root/'state.tsx').write_text('export function make() { return { command }; }')
                self.assertEqual(server.call('follow_import', args)['status'], 'unresolved')

    def test_verified_import_respects_the_selected_lexical_scope(self):
        import_line = "import { change as amount } from './state';"
        target = 'export function change() { return "pære"; }'
        cases = (
            ('sibling-jsx', 'function sibling({ amount }) {}\nfunction panel() {\n  return <B onClick={amount}/>\n}', 5, True),
            ('destructured-jsx', 'function panel({ props: { amount } }) {\n  return <B onClick={amount}/>\n}', 4, False),
            ('direct-parameter', 'function panel(amount) {\n  amount()\n}', 4, False),
            ('block-binding', 'function panel() {\n  {\n    amount(); let amount;\n  }\n}', 5, False),
            ('hoisted-var', 'function panel() {\n  amount();\n  if (true) { var amount; }\n}', 4, False),
            ('sibling-block', 'function panel() {\n  { const amount = () => {}; }\n  amount();\n}', 5, True),
            ('catch-binding', 'try {} catch (amount) {\n  amount();\n}', 4, False),
            ('resource-binding', 'function panel() {\n  using amount = resource;\n  amount();\n}', 5, False),
            ('async-resource', 'async function panel() {\n  await using amount = resource;\n  amount();\n}', 5, False),
            ('other-resource', 'function panel() {\n  using other = resource;\n  amount();\n}', 5, True),
            ('named-function-expression', 'const panel = function amount() {\n  amount();\n};', 4, False),
            ('sibling-named-function-expression', 'const sibling = function amount() {};\nfunction panel() {\n  amount();\n}', 5, True),
            ('escaped-parameter', 'function panel(am\\u006funt) {\n  amount();\n}', 4, False),
            ('enum-initializer', 'enum E {\n  amount = 1, Other = amount()\n}', 4, False),
            ('wrapped-call', '(amount)();', 3, False),
            ('for-binding', 'for (const { amount } of values) {\n  amount();\n}', 4, False),
            ('static-block-var', 'class Panel { static { var amount; amount(); } }', 3, False),
            ('sibling-static-block-var', 'class Panel { static { var amount; } static { amount(); } }', 3, True),
            ('default-parameter', 'function panel(x = amount()) { var amount; }', 3, True),
            ('computed-key', 'class Panel { [amount()](amount) {} }', 3, True),
            ('parameter-decorator', 'class Panel { constructor(@amount() amount: unknown) {} }', 3, True),
            ('reopened-namespace', 'namespace N { export function amount() {} }\nnamespace N { amount(); }', 4, False),
            ('qualified-namespace', 'namespace N.Child { export function amount() {} }\nnamespace N.Child { amount(); }', 4, False),
            ('unrelated-namespace', 'namespace N { export function amount() {} }\nnamespace Other { amount(); }', 4, True),
            ('single-namespace', 'namespace N { amount(); }', 3, True),
            ('unrelated-property', 'const obj = { amount: 0 }; amount();', 3, True),
            ('method-call', 'const obj = { amount() {} }; obj.amount();', 3, False),
            ('ambiguous-line', 'amount(); amount();', 3, False),
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'state.ts').write_bytes(target.encode())
            files = {}
            for label, body, line, resolved in cases:
                path = f'{label}.tsx'
                raw = f'// café 🎛\n{import_line}\n{body}\n'.replace('\n', '\r\n').encode()
                files[path] = raw
                (root / path).write_bytes(raw)
            with Stdio(BINARY, root) as server:
                for label, body, line, resolved in cases:
                    with self.subTest(case=label):
                        path = f'{label}.tsx'
                        result = server.call('follow_import', {'path': path, 'name': 'amount', 'use_line': line})
                        self.assertEqual(result['status'], 'resolved' if resolved else 'unresolved')
                        if not resolved:
                            continue
                        raw = files[path]
                        lines = raw.splitlines(keepends=True)
                        text = lines[line - 1]
                        relative = text.index(b'amount()') if b'amount()' in text else text.index(b'{amount}') + 1
                        site = result['use_site']
                        start = sum(map(len, lines[:line - 1])) + relative
                        self.assertEqual((site['path'], site['start_line'], site['end_line'], site['start_byte'], site['end_byte'], site['excerpt']),
                                         (path, line, line, start, start + len('amount'), 'amount'))
                        self.assertEqual(result['import']['excerpt'], import_line)
                        self.assertEqual(result['destination']['excerpt'], target.removeprefix('export '))
                        self.assertEqual(result['destination']['path'], 'state.ts')

                (root / 'strict.ts').write_text("import { change as arguments } from './state';\narguments();\n")
                invalid = server.call('follow_import', {'path': 'strict.ts', 'name': 'arguments', 'use_line': 2})
                self.assertEqual(invalid['status'], 'unresolved')

    def test_direct_named_imports_match_frozen_source_and_linked_edits(self):
        changes = Path(__file__).resolve().parents[1] / 'openspec' / 'changes'
        fixture = changes / 'remove-oxc' / 'named-import-cases.json'
        if not fixture.is_file():
            fixture, = (changes / 'archive').glob('*-remove-oxc/named-import-cases.json')
        manifest = json.loads(fixture.read_bytes())
        importer = manifest['importer_path']
        destination = manifest['destination_path']
        name = manifest['local_name']
        raw_target = manifest['destination'].encode()

        def compare(server, root, expected):
            cli = json.loads(subprocess.check_output(
                [BINARY, 'follow-import', importer, name, '--root', root], timeout=15))
            mcp = server.call('follow_import', dict(path=importer, name=name))
            self.assertEqual(cli, expected)
            self.assertEqual(mcp, expected)
            for key in ('import', 'destination'):
                if key not in cli:
                    continue
                hit = cli[key]
                raw = (root / hit['path']).read_bytes()
                start, end = hit['start_byte'], hit['end_byte']
                self.assertEqual(hit['excerpt'].encode(), raw[start:end])
                self.assertEqual(hit['start_line'], 1 + raw[:start].count(b'\n'))
                self.assertEqual(hit['end_line'], 1 + raw[:end].count(b'\n'))

        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder) / 'original'
            edited = Path(folder) / 'edited'
            original.mkdir()
            env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
            def git(*args):
                subprocess.run(['git', '-c', f'core.hooksPath={os.devnull}', '-C', original, *args],
                               env=env, check=True, capture_output=True)
            git('init', '--template=', '-q')
            (original / destination).write_bytes(raw_target)
            with Stdio(BINARY, original) as server:
                for case in manifest['cases']:
                    with self.subTest(case=case['name']):
                        (original / importer).write_bytes(
                            (manifest['source_prefix'] + case['statement'] + '\r\n').encode())
                        compare(server, original, case['expected'])

                direct = next(case for case in manifest['cases'] if case['name'] == 'aliased')
                (original / importer).write_bytes(
                    (manifest['source_prefix'] + direct['statement'] + '\r\n').encode())
                git('add', '.')
                git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                    'commit', '-qm', 'Frozen named import')
                git('worktree', 'add', '--detach', '-q', str(edited), 'HEAD')
                with Stdio(BINARY, edited) as changed_server:
                    original_result = direct['expected']
                    compare(changed_server, edited, original_result)
                    changed = raw_target.replace('pære'.encode(), 'røre'.encode())
                    self.assertEqual(len(changed), len(raw_target))
                    (edited / destination).write_bytes(changed)
                    changed_destination = original_result['destination'] | {
                        'excerpt': original_result['destination']['excerpt'].replace('pære', 'røre'),
                    }
                    compare(changed_server, edited, original_result | {'destination': changed_destination})
                    compare(server, original, original_result)

    def test_default_and_ambiguous_destinations(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'state.ts').write_text('export function change() { return true; }\n')
            (root/'panel.tsx').write_text("import { change } from './state';\nexport function Panel() { return <button onClick={change}>Switch</button>; }\n")
            query={'query':'onClick','mode':'occurrences','path':'panel.tsx'}
            with Stdio(BINARY,folder,dict(os.environ,ASTROGRAPH_CONTROL_SOURCE='0')) as server:
                stock=server.result('search_code',query)
                self.assertTrue(stock['structuredContent']['continuations'])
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
                    # Derive the exact size of the source rows without optional metadata.
                    ordinary['structuredContent'].pop('continuations', None)
                    ordinary['structuredContent'].pop('continuations_omitted', None)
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
