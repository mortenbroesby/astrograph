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


def check_caller(value, filename):
    assert (value['status'], value['coverage'], value['unresolved_relationships']) == (
        'complete', 'supported_subset', 0), value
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
    assert (value['status'], value['coverage'], value['callers']) == (
        'incomplete', 'partial', []), value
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
        check_caller(cli('--unlimited-ast-visits'), LATE)
        check_caller(mcp(unlimited_ast_visits=True), LATE)
        check_exhausted(mcp())
        check_exhausted(mcp(unlimited_ast_visits=False))
        print('CLI and MCP exhausted, recovered, MCP defaults restored', flush=True)

        for i in range(399):
            (root / f'extra{i}.ts').write_text('export {};\n')
        for result in (cli('--unlimited-ast-visits'), mcp(unlimited_ast_visits=True)):
            assert result['coverage'] == 'partial' and '2000 eligible files' in result['reason'], result
            assert 'unlimited AST visits' in ' '.join(result['limits']), result
        print('2001 files remain partial on both surfaces')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='impact-pressure-') as tmp:
        run(Path(sys.argv[1]).resolve(strict=True), Path(tmp).resolve())
