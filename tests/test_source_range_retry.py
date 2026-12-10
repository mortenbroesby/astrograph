"""Original fixtures for explicit source-range recovery through CLI and MCP."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
from selected_stdio import Stdio

BINARY = os.environ.get('SOURCE_RANGE_BINARY', str(Path('target/debug/astrograph').resolve()))


class SourceRangeRetry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'SOURCE_RANGE_BINARY' not in os.environ:
            subprocess.run(['cargo', 'build', '--locked'], check=True)

    def read(self, root, server, request):
        command = [BINARY, 'read-source', request['path'], str(request['start_line']),
                   str(request['end_line']), '--root', str(root)]
        if 'max_result_bytes' in request:
            command += ['--max-result-bytes', str(request['max_result_bytes'])]
        cli = subprocess.run(command, capture_output=True, check=True, timeout=15)
        self.assertEqual(cli.stderr, b'')
        wire = server.result('read_source', request)
        if 'max_result_bytes' in request:
            self.assertLessEqual(len(cli.stdout.rstrip(b'\n')), request['max_result_bytes'])
            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                               separators=(',', ':')).encode()),
                                 request['max_result_bytes'])
        value = json.loads(wire['content'][0]['text'])
        self.assertEqual(json.loads(cli.stdout), value)
        return value

    def exact(self, value, raw, path, first, last):
        # Split only on LF; CR, Unicode and an unterminated final line are bytes.
        parts = raw.split(b'\n')
        lines = [part + b'\n' for part in parts[:-1]]
        if parts[-1]:
            lines.append(parts[-1])
        start, end = sum(map(len, lines[:first - 1])), sum(map(len, lines[:last]))
        self.assertEqual({key: value[key] for key in (
            'status', 'path', 'start_line', 'end_line', 'start_byte', 'end_byte', 'excerpt')},
            dict(status='current', path=path, start_line=first, end_line=last,
                 start_byte=start, end_byte=end, excerpt=raw[start:end].decode()))

    def test_scoped_markdown_search_handoff(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = 'docs/preview.md'
            raw = b'# Preview\r\n\r\nworkspace-preview: enabled\r\n'
            (root / 'docs').mkdir()
            (root / path).write_bytes(raw)
            include = '**/*.md'
            with Stdio(BINARY, root) as server:
                search = server.result('search_code', dict(
                    query='workspace-preview', mode='lexical', include=include))
                self.assertEqual(search['structuredContent']['hits'][0]['path'], path)
                request = dict(path=path, start_line=3, end_line=3, include=include)
                value = json.loads(server.result('read_source', request)['content'][0]['text'])
                expected = dict(status='current', path=path, start_line=3, end_line=3,
                                 start_byte=13, end_byte=len(raw),
                                 excerpt=raw[13:].decode())

            cli = subprocess.run([
                BINARY, 'read-source', path, '3', '3', '--include', include,
                '--root', str(root),
            ], capture_output=True, timeout=15)
            self.assertEqual(value, expected)
            self.assertEqual(cli.returncode, 0, cli.stderr)
            self.assertEqual(json.loads(cli.stdout), expected)

    def test_scoped_read_keeps_restrictions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'docs').mkdir()
            (root / 'docs/ignored.md').write_bytes(b'ignored\r\n')
            (root / 'docs/invalid.md').write_bytes(b'\xff\n')
            (root / 'docs/target.md').write_bytes(b'target\r\n')
            (root / '.ignore').write_text('docs/ignored.md\n', encoding='utf-8')
            try:
                (root / 'docs/link.md').symlink_to('target.md')
            except (NotImplementedError, OSError):
                link = None
            else:
                link = 'docs/link.md'
            with Stdio(BINARY, root) as server:
                for path, include in [
                    ('docs/target.md', '**/*.txt'),
                    ('docs/ignored.md', '**/*.md'),
                    ('docs/invalid.md', '**/*.md'),
                ]:
                    value = server.call('read_source', dict(
                        path=path, start_line=1, end_line=1, include=include))
                    self.assertEqual(value, {'status': 'unresolved',
                                              'reason': 'source unavailable'})
                if link is not None:
                    self.assertEqual(server.call('read_source', dict(
                        path=link, start_line=1, end_line=1, include='**/*.md')),
                        {'status': 'unresolved', 'reason': 'source unavailable'})
                with self.assertRaises(ValueError):
                    server.result('read_source', dict(
                        path='docs/target.md', start_line=1, end_line=1, include='['))

            cli = subprocess.run([
                BINARY, 'read-source', 'docs/target.md', '1', '1',
                '--include', '[', '--root', str(root),
            ], capture_output=True, timeout=15)
            self.assertEqual(cli.returncode, 2)
            self.assertEqual(cli.stdout, b'')

    def adapter_read(self, adapter, root, server, request):
        if adapter == 'cli':
            reply = subprocess.run([
                BINARY, 'read-source', request['path'], str(request['start_line']),
                str(request['end_line']), '--root', str(root), '--max-result-bytes',
                str(request['max_result_bytes'])], capture_output=True, check=True, timeout=15)
            self.assertEqual(reply.stderr, b'')
            size = len(reply.stdout.rstrip(b'\n'))
            value = json.loads(reply.stdout)
        else:
            reply = server.result('read_source', request)
            size = len(json.dumps(reply, ensure_ascii=False, separators=(',', ':')).encode())
            value = json.loads(reply['content'][0]['text'])
        self.assertLessEqual(size, request['max_result_bytes'])
        return value, size

    def serialized_case(self, root, server, path, raw, first, last, budget, endpoints):
        for adapter, (end, expected_size) in endpoints.items():
            with self.subTest(adapter=adapter, path=path, first=first):
                request = dict(path=path, start_line=first, end_line=last,
                               max_result_bytes=budget)
                rejected, _ = self.adapter_read(adapter, root, server, request)
                hint = dict(start_line=first, end_line=end)
                self.assertEqual(rejected, dict(
                    status='unresolved', reason='result exceeds byte budget',
                    budget_truncated=True, retry_range=hint))
                retry, size = self.adapter_read(adapter, root, server, dict(request, **hint))
                self.exact(retry, raw, path, first, end)
                if expected_size is not None:
                    self.assertEqual(size, expected_size)
                beyond, _ = self.adapter_read(adapter, root, server,
                                              dict(request, end_line=end + 1))
                self.assertEqual(beyond, rejected)

    def test_serialized_quoted_prefixes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = ('// ' + '\"\\é' * 14 + '\r\n').encode() * 6
            (root / 'quoted.ts').write_bytes(raw)
            with Stdio(BINARY, root) as server:
                self.serialized_case(root, server, 'quoted.ts', raw, 1, 6, 430,
                                     dict(cli=(3, 383), mcp=(1, 317)))
                self.serialized_case(root, server, 'quoted.ts', raw, 2, 6, 430,
                                     dict(cli=(4, None), mcp=(2, None)))
                # The CLI endpoint is an explicit wrong-endpoint control for MCP.
                wrong, _ = self.adapter_read('mcp', root, server, dict(
                    path='quoted.ts', start_line=1, end_line=3, max_result_bytes=430))
                self.assertEqual(wrong['status'], 'unresolved')
                (root / 'quoted.ts').write_bytes(
                    ('// ' + '\"\\é' * 120 + '\r\n// tiny\r\n').encode())
                for adapter in ('cli', 'mcp'):
                    for last in (1, 2):
                        result, _ = self.adapter_read(adapter, root, server, dict(
                            path='quoted.ts', start_line=1, end_line=last, max_result_bytes=320))
                        self.assertEqual(result, dict(status='unresolved',
                            reason='result exceeds byte budget', budget_truncated=True))

    def check_serialized_frozen_restart(self):
        root = Path(os.environ['SOURCE_RANGE_RESTART_ROOT'])
        path = 'demos/lunar-lander/index.tsx'
        raw = (root / path).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '65b5978299f2745106392bc0017801df0bb079270fddca1e533de19786c668b7')
        with Stdio(BINARY, root) as server:
            self.serialized_case(root, server, path, raw, 1, 120, 4000,
                                 dict(cli=(116, 3986), mcp=(109, 3990)))
            # A larger budget preserves the verified handler connection.
            for adapter in ('cli', 'mcp'):
                full, _ = self.adapter_read(adapter, root, server, dict(
                    path=path, start_line=1, end_line=120, max_result_bytes=16000))
                self.exact(full, raw, path, 1, 120)
                self.assertTrue(full['verified_handlers'])
                continuation, _ = self.adapter_read(adapter, root, server, dict(
                    path=path, start_line=110, end_line=120, max_result_bytes=4000))
                self.exact(continuation, raw, path, 110, 120)
                active = 'demos/lunar-lander/use-paused-restart-flight.ts'
                returned = [row['return'] for row in continuation['verified_handlers']]
                self.assertTrue(any(row['path'] == active and
                                    row['start_line'] == row['end_line'] == 116
                                    for row in returned))
                for row in returned:
                    disk = (root / row['path']).read_bytes()
                    self.assertEqual(row['excerpt'].encode(),
                                     disk[row['start_byte']:row['end_byte']])

    def test_longest_prefix_and_exact_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fixtures = [
                # EOF, non-one start, CRLF and no trailing LF.
                ('short.ts', '// α\r\n// β\r\n// τέλος'.encode(), 2, 20, 3,
                 'line range exceeds source'),
                # A line exactly at the cap is retained, including its LF.
                ('exact.rs', b'a' * 4095 + b'\n' + b'b\n', 1, 2, 1,
                 'range exceeds source excerpt limit'),
                # UTF-8 bytes, not character count, determine the prefix.
                ('unicode.ts', ('// prefix\r\n// ' + 'λ' * 1450 + '\r\n// ' +
                                'λ' * 750 + '\r\n').encode(), 2, 3, 2,
                 'range exceeds source excerpt limit'),
                # Preserve excerpt-limit precedence when the end also exceeds EOF.
                ('both.ts', b'ok\n' + b'x' * 4097, 1, 99, 1,
                 'range exceeds source excerpt limit'),
                ('terminated.rs', b'one\ntwo\n', 1, 3, 2, 'line range exceeds source'),
            ]
            for path, raw, *_ in fixtures:
                (root / path).write_bytes(raw)
            with Stdio(BINARY, root) as server:
                for path, raw, first, last, expected_end, reason in fixtures:
                    with self.subTest(path=path):
                        request = dict(path=path, start_line=first, end_line=last,
                                       max_result_bytes=320)
                        rejected = self.read(root, server, request)
                        hint = dict(start_line=first, end_line=expected_end)
                        self.assertEqual(rejected, dict(status='unresolved', reason=reason,
                                                        retry_range=hint))
                        # The next request is explicit and retains the original path.
                        retry = dict(request, **hint, max_result_bytes=24000)
                        self.exact(self.read(root, server, retry), raw, path, first, expected_end)

    def test_no_prefix_or_unavailable_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for path, raw in [('sample.rs', b'one\ntwo\n'), ('empty.rs', b''),
                              ('large.rs', b'x' * 4097), ('invalid.rs', b'\xff'),
                              ('notes.txt', b'one\n'), ('ignored.rs', b'one\n')]:
                (root / path).write_bytes(raw)
            (root / '.ignore').write_text('ignored.rs\n')
            with Stdio(BINARY, root) as server:
                for path, first, last, reason in [
                    ('sample.rs', 0, 1, 'expected a positive, ordered line range'),
                    ('sample.rs', 2, 1, 'expected a positive, ordered line range'),
                    ('sample.rs', 3, 8, 'line range exceeds source'),
                    ('empty.rs', 1, 2, 'line range exceeds source'),
                    ('large.rs', 1, 2, 'range exceeds source excerpt limit'),
                    *[(path, 1, 99, 'source unavailable') for path in
                      ('missing.rs', 'invalid.rs', 'notes.txt', 'ignored.rs', '../sample.rs')],
                ]:
                    with self.subTest(path=path, first=first, last=last):
                        result = self.read(root, server, dict(path=path, start_line=first,
                                           end_line=last, max_result_bytes=320))
                        self.assertEqual(result, dict(status='unresolved', reason=reason))

    def test_handler_evidence_requires_the_explicit_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = (b"import { controls } from './active';\n"
                   b"function Panel() { const ui = controls();\n"
                   b"return <button onClick={() => ui.act()}/>; }\n")
            (root / 'panel.tsx').write_bytes(raw)
            (root / 'active.ts').write_bytes(
                b"export function controls() { return { act }; }")
            with Stdio(BINARY, root) as server:
                request = dict(path='panel.tsx', start_line=1, end_line=3,
                               max_result_bytes=16000)
                successful = self.read(root, server, request)
                self.exact(successful, raw, 'panel.tsx', 1, 3)
                self.assertEqual(len(successful['verified_handlers']), 1)
                rejected = self.read(root, server, dict(request, end_line=99,
                                                       max_result_bytes=320))
                self.assertEqual(rejected, dict(
                    status='unresolved', reason='line range exceeds source',
                    retry_range=dict(start_line=1, end_line=3)))
                self.assertEqual(self.read(root, server,
                                           dict(request, **rejected['retry_range'])),
                                 successful)


def load_tests(_loader, tests, _pattern):
    # The frozen external checkout is available for explicit local replays.
    if __name__ == '__main__' and os.environ.get('SOURCE_RANGE_RESTART_ROOT'):
        tests.addTest(SourceRangeRetry('check_serialized_frozen_restart'))
    return tests


if __name__ == '__main__':
    unittest.main()
