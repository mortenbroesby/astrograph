"""Opt-in release replay of the exact #735 checkout and a real visit cutoff."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'benchmarks'))
from selected_stdio import Stdio

TARGET = 'target.ts::target#function'
LATE, EARLY = 'caller.ts', '0000-caller.ts'


def check_caller(value, filename, unlimited=False):
    policy = 'unlimited AST visits' if unlimited else '16 million AST visits'
    assert policy in ' '.join(value['limits']), value
    assert (value['status'], value['coverage'], value['unresolved_relationships']) == (
        'complete', 'supported_subset', 0), value
    check_route(value, filename)


def check_route(value, filename):
    row, = value['callers']
    hop, = row['path']
    assert row['caller_id'] == hop['source_id'] == f'{filename}::caller#function'
    assert hop['destination_id'] == TARGET
    for key, path, start, end, text in (
        ('call_site', filename, 68, 76, 'target()'),
        ('source', filename, 42, 79, 'function caller(): void { target(); }'),
        ('destination', 'target.ts', 7, 33, 'function target(): void {}'),
    ):
        span = hop[key]
        assert (span['path'], span['start_byte'], span['end_byte'], span['excerpt']) == (
            path, start, end, text), span


def check_exhausted(value):
    assert (value['status'], value['coverage']) == ('incomplete', 'partial'), value
    assert '16 million AST visits' in ' '.join(value['limits']), value
    assert value['stopped_at'] == 'callers' and '--include' in value['next_step'], value
    check_route(value, LATE)
    assert 'AST visit budget' in value['reason'], value


def run(binary, root):
    def cli(*flags):
        command = [binary, 'find-call-impact', TARGET, '--root', root, *flags]
        return json.loads(subprocess.check_output(command, timeout=600))

    (root / 'target.ts').write_text('export function target(): void {}\n')
    (root / LATE).write_text("import { target } from './target';\n"
                             "export function caller(): void { target(); }\n")
    noise = [root / f'0000-noise-{i:04}.ts' for i in range(1600)]
    noise[0].write_text('export {};\nconst a0=0;\n')
    data = 'export {};\n' + ''.join(f'const a{i}=0;\n' for i in range(600))
    with Stdio(binary, root) as server:
        def mcp(**options):
            return server.call('find_call_impact', dict(repo=str(root), symbol_id=TARGET, **options))

        def verify(label, name):
            check_caller(cli(), name)
            check_caller(mcp(), name)
            print(f'{label} CLI and MCP complete, {name} target() [68,76)', flush=True)

        verify('control', LATE)
        for path in noise:
            path.write_text(data)
        verify('1602 late', LATE)
        (root / LATE).rename(root / EARLY)
        verify('1602 early', EARLY)
        (root / EARLY).rename(root / LATE)

        # Frozen controls from design.md, each with independent filename order.
        for path in noise:
            path.unlink()
        for label, count, contents, stem in (
            ('plain', 650, 'export {};\n' + ''.join(f'const a{i}=0;\n' for i in range(420)), 'noise'),
            ('typed', 650, 'export {};\nconst a0: number=0;\n' + ''.join(f'const a{i}=0;\n' for i in range(1, 420)), 'noise'),
            ('utilities', 1100, ''.join(f'export function plus{i}(x: number) {{ return x + {i}; }}\n' for i in range(70)), 'utils'),
        ):
            paths = [root / f'0000-{stem}-{i:04}.ts' for i in range(count)]
            for path in paths:
                path.write_text(contents)
            verify(f'{label} late', LATE)
            (root / LATE).rename(root / EARLY)
            verify(f'{label} early', EARLY)
            (root / EARLY).rename(root / LATE)
            for path in paths:
                path.unlink()

        # Genuine relationship work requires binding and call verification.
        for path in noise:
            path.write_text(data + 'function local() {}\nfunction uses() { local(); }\n')
        check_exhausted(cli())
        check_exhausted(mcp())
        check_caller(cli('--unlimited-ast-visits'), LATE, unlimited=True)
        check_caller(mcp(unlimited_ast_visits=True), LATE, unlimited=True)
        check_exhausted(mcp())
        check_exhausted(mcp(unlimited_ast_visits=False))
        print('CLI and MCP exhausted, recovered, MCP defaults restored', flush=True)

        for i in range(399):
            (root / f'extra{i}.ts').write_text('export {};\n')
        for result in (cli('--unlimited-ast-visits'), mcp(unlimited_ast_visits=True)):
            assert result['coverage'] == 'partial' and '2000 eligible files' in result['reason'], result
            assert 'unlimited AST visits' in ' '.join(result['limits']), result
        print('2001 files remain partial on both surfaces')



def mixed_routes(binary, root):
    sources = {
        'target.ts': 'export function target() {}\n',
        'barrel.ts': "export { target as perform } from './target'\n",
        'middle.ts': "import { perform as run } from './barrel'\nexport function middle() { run() }\n",
        'entry.ts': "import { middle } from './middle'\nexport function entry() { middle() }\n",
    }
    noise = ('export {};\n' + ''.join(f'const a{i}=0;\n' for i in range(600))
             + 'function local() {}\nfunction uses() { local(); }\n')

    def endpoint(path, text):
        start = sources[path].index(text)
        line = sources[path][:start].count('\n') + 1
        return dict(path=path, start_byte=start, end_byte=start + len(text),
                    excerpt=text, start_line=line, end_line=line)

    middle = 'middle.ts::middle#function'
    entry = 'entry.ts::entry#function'
    direct = dict(source_id=middle, destination_id=TARGET,
                  source=endpoint('middle.ts', 'function middle() { run() }'),
                  destination=endpoint('target.ts', 'function target() {}'),
                  call_site=endpoint('middle.ts', 'run()'),
                  reexport=endpoint('barrel.ts', sources['barrel.ts'].strip()))
    direct['import'] = endpoint('middle.ts', sources['middle.ts'].splitlines()[0])
    upstream = dict(source_id=entry, destination_id=middle, destination=direct['source'],
                    source=endpoint('entry.ts', 'function entry() { middle() }'),
                    call_site=endpoint('entry.ts', 'middle()'))
    expected = [dict(caller_id=middle, status='verified', hop_count=1, path=[direct]),
                dict(caller_id=entry, status='verified', hop_count=2, path=[upstream, direct])]

    def verify(server, depth, unlimited=False):
        args = dict(repo=str(root), symbol_id=TARGET, max_depth=depth, unlimited_ast_visits=unlimited)
        result = server.call('find_call_impact', args)
        command = [binary, 'find-call-impact', TARGET, '--root', root, '--max-depth', str(depth)]
        if unlimited:
            command.append('--unlimited-ast-visits')
        assert result == json.loads(subprocess.check_output(command, timeout=600))
        assert result['callers'] == expected[:depth], result
        assert (result['status'], result['coverage'], result['unresolved_relationships']) == (
            'complete', 'supported_subset', 0), result
        return result

    with Stdio(binary, root) as server:
        for prefix in ('0000', 'zzzz'):
            files = sources | {f'{prefix}-noise-{i:04}.ts': noise for i in range(600)}
            for reverse in (False, True):
                for name in sorted(files, reverse=reverse):
                    (root / name).write_text(files[name])
                one = verify(server, 1)
                two = verify(server, 2)
                verify(server, 2, True)
                assert server.call('find_call_impact', dict(repo=str(root), symbol_id=TARGET)) == two
                print('mixed', prefix, 'reverse' if reverse else 'forward',
                      one['status'], two['status'], two.get('reason'), flush=True)
                for name in files:
                    (root / name).unlink()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='impact-mixed-') as tmp:
        mixed_routes(Path(sys.argv[1]).resolve(strict=True), Path(tmp).resolve())
    with tempfile.TemporaryDirectory(prefix='impact-pressure-') as tmp:
        run(Path(sys.argv[1]).resolve(strict=True), Path(tmp).resolve())
