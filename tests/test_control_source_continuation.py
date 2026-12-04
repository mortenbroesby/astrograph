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
            (root/'moved.ts').write_text("// moved\nexport function useStateSource() { return { command: () => 'paused' }; }\n")
            text = ("import { useStateSource } from './active';\n"
                    "export function Panel() {\n const game = useStateSource();\n"
                    " return <button onClick={() => game.command()}>Reset</button>;\n}\n")
            with Stdio(BINARY,folder,dict(os.environ,ASTROGRAPH_CONTROL_SOURCE='1')) as server:
                for version in (0,1):
                    source=text if version==0 else '// ø\n// shifted\n'+text.replace('./active','./moved')
                    (root/'panel.tsx').write_text(source)
                    result=server.result('search_code',{'query':'onClick','mode':'occurrences','path':'panel.tsx'})
                    action=next(a for a in result['structuredContent']['continuations'] if a['call']['name']=='follow_import')
                    self.assertIn('game = useStateSource()',action['local_binding']['excerpt'])
                    resolved=server.call('follow_import',action['call']['arguments'])
                    self.assertEqual(resolved['destination']['path'],'active.ts' if version==0 else 'moved.ts')
                    self.assertEqual(action['call']['arguments']['use_line'],3+2*version)
                    for endpoint in (action['local_binding'],action['source_use'],resolved['destination']):
                        raw=(root/endpoint['path']).read_bytes()
                        self.assertEqual(raw[endpoint['start_byte']:endpoint['end_byte']],endpoint['excerpt'].encode())
                # Reassignment invalidates the simple-binding continuation.
                (root/'panel.tsx').write_text(text.replace('const game','let game').replace(' return <button',' game = external();\n return <button'))
                result=server.result('search_code',{'query':'onClick','mode':'occurrences','path':'panel.tsx'})
                self.assertFalse(any('local_binding' in a for a in result['structuredContent'].get('continuations',[])))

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


if __name__ == '__main__':
    unittest.main()
