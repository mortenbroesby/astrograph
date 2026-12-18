"""Exercise the built stdio server against two linked Git worktrees."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "benchmarks"))
from mcp_client import batch_replies, batch_requests, initialize
from native_cli import main as verify_native_cli
from selected_stdio import Stdio


def git(checkout, *args):
    # Ignore machine-specific signing settings, templates and hooks in the fixture.
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", "-c", "core.hooksPath=" + os.devnull, "-C", checkout, *args],
                   env=env, check=True, capture_output=True)


def search_results(binary, checkout, query, limits, *, cache=None, **arguments):
    requests = [
        {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {
            "name": "search_code", "arguments": {"query": query, "limit": limit, **arguments}}}
        for i, limit in enumerate(limits)
    ]
    env = os.environ.copy()
    env.pop("ASTROGRAPH_CACHE_DIR", None)
    env["ASTROGRAPH_NO_CACHE"] = "1" if cache is None else "0"
    if cache is not None:
        env["ASTROGRAPH_CACHE_DIR"] = str(cache)
    output = subprocess.run(
        [binary, "serve", "--root", checkout], check=True, timeout=15,
        input=batch_requests(requests),
        capture_output=True, text=True, env=env)
    responses = batch_replies(output.stdout)
    results = []
    for request, response in zip(requests, responses, strict=True):
        if response["id"] != request["id"] or response["result"].get("isError"):
            raise AssertionError(response)
        results.append(response["result"])
    return results


def searches(binary, checkout, query, limits):
    return [json.loads(result["content"][0]["text"])
            for result in search_results(binary, checkout, query, limits)]


class ZeroConfigTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "checkout"
        self.root.mkdir()
        self.write_fixture()
        self.cache = self.root.with_name("cache")
        self.env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(self.cache), ASTROGRAPH_INDEX_STATS="1")
        for key in ("ASTROGRAPH_NO_CACHE", "ASTROGRAPH_CONTROL_SOURCE"):
            self.env.pop(key, None)

    def write_fixture(self):
        (self.root / "price.ts").write_text("export function price() { return 7; }")
        (self.root / "cart.ts").write_text("import {price} from './price'; price();")
        # A disjoint import is eligible for a shared exclusion. Matching imports stay live.
        (self.root / "tax.ts").write_text("export function tax() { return 2; }")
        (self.root / "other.ts").write_text("import {tax} from './tax'; tax();")

    def cli(self, *args):
        result = subprocess.run([self.binary, *args, "--root", self.root], env=self.env,
                                capture_output=True, check=True, timeout=15, text=True)
        self.stats = result.stderr
        return json.loads(result.stdout)

    def roots(self):
        return self.cli("list-prepared")["roots"]

    def restart(self):
        receipt, = self.roots()
        self.assertTrue(receipt["selectable"])
        self.assertTrue(self.cli("search", "price", "--mode", "declarations")["hits"])
        self.assertIn("parsed=0 reused=4", self.stats)
        refs = self.cli("find-references", "price.ts", "price")
        self.assertEqual([r["site"]["path"] for r in refs["references"]], ["cart.ts"])
        if os.name == "posix":
            self.assertRegex(self.stats, r"shared_hits=[1-9]")
        self.assertEqual(self.roots(), [receipt])
        (self.root / "cart.ts").write_text("import {other} from './other'; other();")
        self.assertEqual(self.cli("find-references", "price.ts", "price")["references"], [])
        self.assertEqual(self.cli("prepare-index")["written"], 1)

    def test_cli_first_retrieval_registers_checkout(self):
        self.assertTrue(self.cli("search", "price")["hits"])
        self.assertTrue(self.cli("search", "price")["hits"])
        self.assertIn("scanned=0 reused=4", self.stats)
        self.restart()

    def test_mcp_first_retrieval_without_search_batch(self):
        with Stdio(self.binary, self.root, self.env) as server:
            server.result("find_declaration", dict(path="price.ts", name="price"))
        self.restart()

    def test_partial_cooldown_and_expiry(self):
        large = self.root / "large.ts"
        large.write_bytes(b"x" * (512 * 1024 + 1))
        self.cli("search", "price")
        receipt, = self.roots()
        self.assertEqual(receipt["status"], "partial")
        large.unlink()
        self.cli("search", "price")
        self.assertEqual(self.roots(), [receipt])
        with closing(sqlite3.connect(self.cache / "inventory-v1.sqlite3")) as inventory:
            inventory.execute("UPDATE relationship_receipts SET prepared_at=0")
            inventory.commit()
        self.cli("search", "price")
        self.assertEqual(self.roots()[0]["status"], "complete")

    def test_protocol_errors_and_bypass_do_not_prepare(self):
        with Stdio(self.binary, self.root, self.env) as server:
            server.process.stdin.write(json.dumps(dict(jsonrpc="2.0", id=2, method="tools/list")) + "\n")
            server.process.stdin.flush()
            self.assertIn("tools", json.loads(server.process.stdout.readline())["result"])
            with self.assertRaises(ValueError) as error:
                server.result("search_code", dict(query="price", mode="occurrences", path="price.ts", limit=11))
            self.assertIn("retry search_code with limit=10", str(error.exception))
        self.assertEqual(self.roots(), [])
        self.env["ASTROGRAPH_NO_CACHE"] = "1"
        self.assertTrue(self.cli("search", "price")["hits"])
        self.assertFalse(self.cache.exists())

    def test_storage_retry_reset_and_replacement(self):
        self.cache.write_text("unavailable")
        self.assertTrue(self.cli("search", "price")["hits"])
        self.assertEqual(self.cache.read_text(), "unavailable")
        self.cache.unlink()
        self.assertTrue(self.cli("search", "price")["hits"])
        self.assertEqual(self.cli("reset-index")["status"], "reset")
        self.assertIsNone(self.roots()[0]["relationships"])
        self.cli("search", "price")
        self.assertIsNotNone(self.roots()[0]["relationships"])
        self.root.rename(self.root.with_name("old"))
        self.root.mkdir()
        self.assertFalse(self.roots()[0]["selectable"])
        self.write_fixture()
        self.cli("search", "price")
        self.assertTrue(self.roots()[0]["selectable"])

    @unittest.skipUnless(os.name == "posix", "uses POSIX advisory locking")
    def test_busy_writer_yields_and_retries(self):
        import fcntl
        self.cache.mkdir(mode=0o700)
        with (self.cache / "prepare.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            # Exclude process startup. A blocking explicit writer waits three seconds.
            with Stdio(self.binary, self.root, self.env) as server:
                start = time.monotonic()
                reply = server.result("search_code", dict(query="price"))
                self.assertTrue(reply["structuredContent"]["hits"])
            self.assertLess(time.monotonic() - start, 2)
            self.assertTrue(self.cli("search", "price")["hits"])
            self.assertEqual(self.roots(), [])
        self.cli("search", "price")
        self.assertTrue(self.roots()[0]["selectable"])

    def test_default_guidance_keeps_fitting_evidence(self):
        args = dict(query="absent", include="price.ts", max_result_bytes=4000)
        with Stdio(self.binary, self.root, self.env) as server:
            miss = server.result("search_code", args)["structuredContent"]
            self.assertEqual(self.cli("search", "absent", "--include", "price.ts", "--max-result-bytes", "4000"),
                             server.result("search_code", dict(args, mode="lexical"))["structuredContent"])
            long_miss = self.cli("search", "å" * 300, "--include", "price.ts", "--max-result-bytes", "320")
            self.assertNotIn("continuations", long_miss)
            action, = miss["continuations"]
            self.assertNotIn("include", action["call"]["arguments"])
            (self.root / "panel.tsx").write_text("export function Panel(){return <button>Switch</button>}")
            plain = server.result("search_code", dict(query="Switch"))
            self.assertNotIn("continuations", plain["structuredContent"])
            (self.root / "panel.tsx").write_text("export function Panel(){return <button onClick={() => true}>Switch</button>}")
            full = server.result("search_code", dict(query="Switch"))
            guidance = full["structuredContent"].pop("continuations")
            self.assertEqual(guidance[0]["call"]["arguments"]["path"], "panel.tsx")
            size = len(json.dumps(full, separators=(",", ":")).encode())
            tight = server.result("search_code", dict(query="Switch", max_result_bytes=size))
            self.assertEqual(tight, full)


class DirectCliTests(unittest.TestCase):
    def test_public_retrieval_arguments(self):
        verify_native_cli(Path(sys.argv[1]).resolve())


class WorktreeSearchTests(unittest.TestCase):
    def test_selection_retention(self):
        west = '// ø\r\nfunction quoteTotal() {\r\n  return "blå-west";\r\n}\r\n'.encode()
        east = '// ø\r\nfunction quoteTotal() {\r\n  return "blå-east";\r\n}\r\n'.encode()
        (self.left / 'west.ts').write_bytes(west)
        (self.left / 'east.ts').write_bytes(east)
        args = dict(query='quoteTotal', mode='selections')

        def size(result):
            return len(json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode())

        def select(server, path):
            row, = server.call('search_code', dict(args, include=path))
            return row['handle']

        def read(server, handle):
            return server.call('read_selected', {'handle': handle})

        # Match the counter position in fresh sessions so the pair spans f to 10.
        def boundary(**limits):
            with Stdio(self.binary, self.left) as session:
                for _ in range(15):
                    select(session, 'east.ts')
                return session.result('search_code', dict(args, **limits))

        total = size(boundary())
        exact = boundary(max_result_bytes=total)
        short = boundary(max_result_bytes=total - 1)
        self.assertEqual(size(exact), total)
        pair = exact['structuredContent']['hits']
        self.assertEqual([row['path'] for row in pair], ['east.ts', 'west.ts'])
        self.assertEqual(len(pair[1]['handle']), len(pair[0]['handle']) + 1)
        self.assertFalse(exact['structuredContent'].get('budget_truncated'))
        self.assertEqual([r['path'] for r in short['structuredContent']['hits']], ['east.ts'])
        self.assertTrue(short['structuredContent']['budget_truncated'])
        self.assertLessEqual(size(short), total - 1)

        with Stdio(self.binary, self.left) as server:
            original = select(server, 'west.ts')
            for _ in range(32):
                result = server.result('search_code', dict(args, include='east.ts', max_result_bytes=320))
                self.assertLessEqual(size(result), 320)
                self.assertEqual(result['structuredContent']['hits'], [])
                self.assertTrue(result['structuredContent']['budget_truncated'])
            saved = read(server, original)
            self.assertEqual(saved['status'], 'current')
            self.assertEqual(saved['path'], 'west.ts')
            self.assertEqual(saved['excerpt'].encode(), west[7:-2])

            for _ in range(30):
                select(server, 'east.ts')
            partial = server.result('search_code', dict(args, max_result_bytes=total - 1))
            self.assertTrue(partial['structuredContent']['budget_truncated'])
            row, = partial['structuredContent']['hits']
            self.assertEqual(row['path'], 'east.ts')
            self.assertEqual(read(server, row['handle'])['excerpt'].encode(), east[7:-2])
            self.assertEqual(read(server, original), saved)
            latest = select(server, 'east.ts')
            self.assertEqual(read(server, original), {'status': 'stale'})
            current = read(server, latest)
            self.assertEqual(current['status'], 'current')
            self.assertEqual(current['path'], 'east.ts')
            self.assertEqual(current['excerpt'].encode(), east[7:-2])
            with Stdio(self.binary, self.left) as other:
                self.assertEqual(read(other, latest), {'status': 'stale'})
            self.assertEqual(read(server, latest), current)
            (self.left / 'east.ts').write_bytes(east.replace(b'east', b'edit'))
            self.assertEqual(read(server, latest), {'status': 'stale'})

    def test_shared_source_selection_journey(self):
        sources = {'sample.TsX': '// café\r\nneedle default\r\n'.encode(),
                   'note.txt': '🍐 header\r\nneedle scoped\r\n'.encode()}
        for path, raw in sources.items():
            (self.left / path).write_bytes(raw)
        (self.left / 'nested').mkdir()
        (self.left / 'nested/note.txt').write_bytes(sources['note.txt'])
        (self.left / 'ignored.txt').write_bytes(sources['note.txt'])
        (self.left / '.ignore').write_text('ignored.txt\n')

        def cli(*args):
            return json.loads(subprocess.check_output(
                [self.binary, *args, '--root', self.left], timeout=15))

        with Stdio(self.binary, self.left) as server:
            for path, include in [('sample.TsX', None), ('note.txt', '*.txt')]:
                options = {} if include is None else {'include': include}
                flags = [] if include is None else ['--include', include]
                raw = sources[path]
                expected = dict(path=path, start_line=1, end_line=2,
                                start_byte=0, end_byte=len(raw), excerpt=raw.decode())
                direct = cli('search', 'needle', *flags)['hits']
                mcp = server.call('search_code', dict(query='needle', **options))
                for hits in (direct, mcp):
                    self.assertEqual(hits, [expected])
                hit = direct[0]
                args = dict(path=hit['path'], start_line=hit['start_line'],
                            end_line=hit['end_line'], **options)
                opened = cli('read-source', path, str(hit['start_line']), str(hit['end_line']), *flags)
                for result in (opened, server.call('read_source', args)):
                    self.assertEqual(result, dict(status='current', **expected))

            for path in ('nested/note.txt', 'ignored.txt', 'sample.TsX'):
                args = dict(path=path, start_line=1, end_line=1, include='*.txt')
                direct = cli('read-source', path, '1', '1', '--include', '*.txt')
                for result in (direct, server.call('read_source', args)):
                    self.assertEqual(result['status'], 'unresolved')
                    self.assertNotIn('excerpt', result)

            args = dict(query='needle', mode='occurrences')
            rows = server.call('search_code', dict(path='sample.TsX', **args))
            self.assertEqual([row['path'] for row in rows], ['sample.TsX'])
            with self.assertRaisesRegex(ValueError, 'invalid scoped source path'):
                server.call('search_code', dict(path='note.txt', **args))

    def test_reference_session_current(self):
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0")
        original = "// café\r\nimport { bravo as use } from './core';\r\nuse();\r\n".encode()
        redirect = original.replace(b'bravo', b'alpha')
        for root in (self.left, self.right):
            (root / 'core.ts').write_text('export function alpha() {}\nexport function bravo() {}\n')
            (root / 'client.ts').write_bytes(original)
            (root / 'second.ts').write_bytes(original)

        def verify(server, root, name, paths, partial=False):
            args = dict(repo=str(root), symbol_id=f'core.ts::{name}#function')
            data = json.loads(server.result('find_references', args)['content'][0]['text'])
            fresh = json.loads(subprocess.check_output(
                [self.binary, 'find-references', 'core.ts', name, '--root', root], timeout=15))
            self.assertEqual(data, fresh)
            self.assertEqual(data['coverage'], 'partial' if partial else 'supported_subset')
            sites = [row['site'] for row in data['references']]
            self.assertEqual([site['path'] for site in sites], paths)
            self.assertEqual(data['source']['path'], 'core.ts')
            for span in [data['source'], *sites]:
                raw = (root / span['path']).read_bytes()
                text = f'function {name}() {{}}' if span['path'] == 'core.ts' else 'use'
                start = raw.index(text.encode()) if span['path'] == 'core.ts' else raw.rindex(b'use()')
                line = raw[:start].count(b'\n') + 1
                self.assertEqual((span['start_byte'], span['end_byte'], span['excerpt']),
                                 (start, start + len(text), text))
                self.assertEqual((span['start_line'], span['end_line']), (line, line))

        client = self.right / 'client.ts'
        before = client.stat()
        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            for server, root in ((left, self.left), (right, self.right)):
                verify(server, root, 'alpha', [])
                verify(server, root, 'alpha', [])
                verify(server, root, 'bravo', ['client.ts', 'second.ts'])
            client.write_bytes(redirect)
            os.utime(client, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertEqual(client.stat().st_mtime_ns, before.st_mtime_ns)
            verify(right, self.right, 'alpha', ['client.ts'])
            verify(right, self.right, 'bravo', ['second.ts'])
            verify(left, self.left, 'alpha', [])
            client.write_bytes(b'import {')
            verify(right, self.right, 'alpha', [], partial=True)
            client.write_bytes(redirect)
            verify(right, self.right, 'alpha', ['client.ts'])
            config = self.right / 'tsconfig.json'
            config.write_text('{')
            verify(right, self.right, 'alpha', [], partial=True)
            config.unlink()
            verify(right, self.right, 'alpha', ['client.ts'])
            client.write_bytes(original.replace(b'bravo', b'alias').replace(b'./core', b'./link'))
            verify(right, self.right, 'alpha', [])
            link = self.right / 'link.ts'
            link.write_text("export { alpha as alias } from './core';")
            verify(right, self.right, 'alpha', ['client.ts'])
            link.write_text("export { bravo as alias } from './core';")
            verify(right, self.right, 'alpha', [])
            verify(right, self.right, 'bravo', ['client.ts', 'second.ts'])
        for disabled in ('0', '1'):
            with Stdio(self.binary, self.right, dict(env, ASTROGRAPH_NO_CACHE=disabled)) as restarted:
                verify(restarted, self.right, 'bravo', ['client.ts', 'second.ts'])

    def test_impact_session_current(self):
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0")
        original = "// café\r\nimport { run } from './west';\r\nexport function start() { run(); }\r\n".encode()
        redirect = original.replace(b'./west', b'./east')
        for root in (self.left, self.right):
            for name in ('west', 'east'):
                (root / f'{name}.ts').write_text(f"export function run() {{ return '{name}'; }}\n")
            (root / 'client.ts').write_bytes(original)
            (root / 'second.ts').write_bytes(original)

        def verify(server, root, owner):
            for name in ('west', 'east'):
                target = f'{name}.ts::run#function'
                result = json.loads(server.result('find_call_impact', {
                    'repo': str(root), 'symbol_id': target,
                })['content'][0]['text'])
                fresh = json.loads(subprocess.check_output(
                    [self.binary, 'find-call-impact', target, '--root', root], timeout=15))
                self.assertEqual(result, fresh)
                self.assertEqual(result['coverage'], 'partial' if owner is None else 'supported_subset')
                expected = ['client.ts::start#function'] if name == owner else []
                if name == 'west':
                    expected.append('second.ts::start#function')
                self.assertEqual([row['caller_id'] for row in result['callers']], expected)
                for row in result['callers']:
                    hop, = row['path']
                    self.assertEqual(hop['destination_id'], target)
                    caller = row['caller_id'].split('::')[0]
                    for key, path, text in (
                        ('source', caller, 'function start() { run(); }'),
                        ('call_site', caller, 'run()'),
                        ('destination', f'{name}.ts', f"function run() {{ return '{name}'; }}"),
                    ):
                        span = hop[key]
                        raw = (root / path).read_bytes()
                        start = raw.index(text.encode())
                        line = 1 + raw[:start].count(b'\n')
                        self.assertEqual((span['path'], span['excerpt'], span['start_byte'], span['end_byte']),
                                         (path, text, start, start + len(text.encode())))
                        self.assertEqual((span['start_line'], span['end_line']), (line, line))

        path = self.right / 'client.ts'
        before = path.stat()
        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            verify(left, self.left, 'west')
            verify(right, self.right, 'west')
            for content, owner in ((redirect, 'east'), (b'import {', None), (original, 'west')):
                path.write_bytes(content)
                os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
                self.assertEqual(path.stat().st_mtime_ns, before.st_mtime_ns)
                verify(right, self.right, owner)
                verify(left, self.left, 'west')
        for disabled in ('0', '1'):
            with Stdio(self.binary, self.right, dict(env, ASTROGRAPH_NO_CACHE=disabled)) as restarted:
                verify(restarted, self.right, 'west')

    def test_installed_workspace_package_export_call_impact(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes"
        fixture = changes / "verify-local-workspace-package-export/baseline.json"
        if not fixture.is_file():
            fixture, = (changes / "archive").glob("*-verify-local-workspace-package-export/baseline.json")
        baseline = json.loads(fixture.read_text(encoding="utf-8"))
        sources = dict(baseline["sources"], **{
            "upstream.js": "import { submit } from './entry.js';\nexport function dispatch() { return submit(); }\n",
        })
        manifest = "packages/quote/package.json"
        target = "packages/quote/src/base.js"
        for root in (self.left, self.right):
            for name, source in sources.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")
            link = root / "node_modules" / "@astrograph-fixture" / "quote"
            link.parent.mkdir(parents=True)
            link.symlink_to(root / "packages/quote", target_is_directory=True)

        def cli(root, symbol):
            raw = subprocess.check_output([
                self.binary, "find-call-impact", symbol, "--root", root,
            ], timeout=15)
            return json.loads(raw)

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for root, server in ((self.left, left), (self.right, right)):
                value = json.loads(server.result("find_call_impact", {
                    "repo": str(root), "symbol_id": target + "::calculateQuote#function",
                })["content"][0]["text"])
                self.assertEqual(value, cli(root, target + "::calculateQuote#function"))
                self.assertEqual([row["caller_id"] for row in value["callers"]], [
                    "direct.js::submit#function", "entry.js::submit#function",
                    "upstream.js::dispatch#function",
                ])
                for row, depth in zip(value["callers"], (1, 1, 2), strict=True):
                    self.assertEqual(row["hop_count"], depth)
                    self.assertEqual(len(row["path"]), depth)
                    for hop in row["path"]:
                        self.assertEqual(hop["call_site"]["path"], hop["source"]["path"])
                        for key in ("source", "destination", "call_site", "package_export"):
                            if key not in hop:
                                continue
                            proof = hop[key]
                            raw = (root / proof["path"]).read_bytes()
                            first, end = proof["start_byte"], proof["end_byte"]
                            self.assertEqual(raw[first:end], proof["excerpt"].encode())
                            self.assertEqual(proof["start_line"], 1 + raw[:first].count(b"\n"))
                            self.assertEqual(proof["end_line"], 1 + raw[:end - 1].count(b"\n"))
                for row in value["callers"][1:]:
                    self.assertEqual(row["path"][-1]["package_export"]["path"], manifest)
            changed = json.loads(baseline["retargeted_manifest"])
            (self.right / manifest).write_text(json.dumps(changed), encoding="utf-8")
            retargeted = "packages/quote/src/retargeted.js"
            retargeted_args = {
                "repo": str(self.right), "symbol_id": retargeted + "::calculateQuote#function",
            }
            retargeted_value = json.loads(right.result(
                "find_call_impact", retargeted_args)["content"][0]["text"])
            self.assertEqual(retargeted_value, cli(self.right, retargeted + "::calculateQuote#function"))
            self.assertEqual([row["caller_id"] for row in retargeted_value["callers"]], [
                "entry.js::submit#function", "upstream.js::dispatch#function",
            ])
            self.assertEqual([row["caller_id"] for row in cli(
                self.right, target + "::calculateQuote#function")["callers"]],
                ["direct.js::submit#function"])
            (self.right / "node_modules" / "@astrograph-fixture" / "quote").unlink()
            uninstalled = json.loads(right.result(
                "find_call_impact", retargeted_args)["content"][0]["text"])
            self.assertEqual(uninstalled["callers"], [])
            self.assertEqual(uninstalled["coverage"], "partial")
            self.assertEqual(cli(self.left, target + "::calculateQuote#function")["callers"][1]["path"][-1][
                "destination"]["path"], target)

            (self.left / "00-unrelated.js").write_text("".join(
                f"import {{ value as dep{i} }} from '@irrelevant/package{i}/value';\n"
                for i in range(65)))
            capped = cli(self.left, target + "::calculateQuote#function")
            self.assertEqual(capped["coverage"], "partial")
            self.assertEqual([row["caller_id"] for row in capped["callers"]],
                             ["direct.js::submit#function"])
            self.assertEqual(capped, json.loads(left.result("find_call_impact", {
                "repo": str(self.left), "symbol_id": target + "::calculateQuote#function",
            })["content"][0]["text"]))

    def test_installed_workspace_package_export_call(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes"
        fixture = changes / "verify-local-workspace-package-export/baseline.json"
        if not fixture.is_file():
            fixture, = (changes / "archive").glob("*-verify-local-workspace-package-export/baseline.json")
        baseline = json.loads(fixture.read_text(encoding="utf-8"))
        package = "@astrograph-fixture/quote"
        manifest = "packages/quote/package.json"
        original, edited = (baseline["observations"][item]["expected_path"] for item in ("original", "edited"))
        for root in (self.left, self.right):
            for name, source in baseline["sources"].items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")
            link = root / "node_modules" / package
            link.parent.mkdir(parents=True)
            link.symlink_to(root / "packages/quote", target_is_directory=True)
        changed = json.loads(baseline["retargeted_manifest"])
        changed = {"metadata": {"./pricing": "./src/base.js"}, **changed}
        (self.right / manifest).write_text(json.dumps(changed), encoding="utf-8")

        def mcp(server, root):
            return server.call("get_call_hierarchy", {
                "repo": str(root), "symbol_id": "entry.js::submit#function", "direction": "callees",
            })["callees"][0]

        def cli(root, destination, *options):
            raw = subprocess.check_output([
                self.binary, "trace-call-path", "entry.js::submit#function",
                f"{destination}::calculateQuote#function", "--root", root, *options,
            ], timeout=15)
            return json.loads(raw)

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for server, root, target in ((left, self.left, original), (right, self.right, edited)):
                hit = mcp(server, root)
                trace = cli(root, target)
                self.assertEqual(hit["status"], "resolved")
                self.assertEqual(trace["status"], "verified")
                for edge in (hit, trace["path"][0]):
                    self.assertEqual(edge["destination"]["path"], target)
                    proof = edge["package_export"]
                    self.assertEqual(proof["path"], manifest)
                    raw = (root / manifest).read_bytes()
                    self.assertEqual(raw[proof["start_byte"]:proof["end_byte"]], proof["excerpt"].encode())
                    self.assertEqual(json.loads(proof["excerpt"])["exports"]["./pricing"],
                                     "./src/" + Path(target).name)
            self.assertIn(cli(self.right, original)["status"], ("not_found", "incomplete"))
            bounded = cli(self.right, edited, "--max-result-bytes", "800")
            self.assertEqual(bounded["status"], "incomplete")
            self.assertTrue(bounded["budget_truncated"])
            self.assertEqual(bounded["path"], [])
            changed["exports"]["./pricing"] = {"import": "./src/retargeted.js"}
            (self.right / manifest).write_text(json.dumps(changed), encoding="utf-8")
            self.assertEqual(mcp(right, self.right)["status"], "unresolved")
            self.assertEqual(cli(self.right, edited)["status"], "incomplete")
            self.assertEqual(mcp(left, self.left)["destination"]["path"], original)

    def test_bounded_import_return(self):
        from copy import deepcopy

        prefix = '// café 梨 🎛\r\n'.encode()
        source = prefix + b"import { make as hook } from './old';\r\nfunction panel(/**/) { const ui = hook(); }\r\n"
        # Escapes expand again inside MCP's JSON text envelope.
        returned = b'return { command: "\\\\\\\"", label: "pear" };'
        declaration = b'function make() {\r\n' + b'// "\\ padding\r\n' * 300 + returned + b'\r\n}'
        for root in (self.left, self.right):
            (root / 'panel.tsx').write_bytes(source)
            (root / 'old.ts').write_bytes(prefix + b'export ' + declaration)
            (root / 'new.ts').write_bytes(prefix * 2 + b'export ' + declaration)

        def encoded(value):
            return len(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode())

        def endpoint(row, root, path, text, omitted=False):
            data = (root / path).read_bytes()
            start = data.index(text, data.index(b'const ui') if text == b'hook' else 0)
            expected = dict(path=path, start_byte=start, end_byte=start + len(text),
                start_line=1 + data[:start].count(b'\n'),
                end_line=1 + data[:start + len(text) - 1].count(b'\n'))
            expected.update(excerpt_omitted=True) if omitted else expected.update(excerpt=text.decode())
            self.assertEqual(row, expected)

        args = dict(path='panel.tsx', name='hook', use_line=3)
        env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
        env.pop('ASTROGRAPH_CONTROL_SOURCE', None)
        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            def check(server, root, path):
                full = server.result('follow_import', args)
                full_value = json.loads(full['content'][0]['text'])
                self.assertEqual(full_value['status'], 'resolved')
                endpoint(full_value['destination'], root, path, declaration)
                endpoint(full_value['returned_object']['return'], root, path, returned)
                self.assertEqual(server.result('follow_import', dict(args, max_result_bytes=encoded(full))), full)
                compact = server.result('follow_import', dict(args, max_result_bytes=4000))
                value = json.loads(compact['content'][0]['text'])
                self.assertEqual(value['status'], 'resolved')
                endpoint(value['use_site'], root, 'panel.tsx', b'hook')
                endpoint(value['import'], root, 'panel.tsx', (root/'panel.tsx').read_bytes().split(b'\r\n')[1])
                endpoint(value['destination'], root, path, declaration, omitted=True)
                endpoint(value['returned_object']['return'], root, path, returned)
                self.assertNotIn('import', value['returned_object'])
                size = encoded(compact)
                self.assertLessEqual(size, 4000)
                self.assertGreater(size, encoded(value))
                self.assertEqual(server.result('follow_import', dict(args, max_result_bytes=size)), compact)
                for budget in (320, size - 1):
                    bounded = server.result('follow_import', dict(args, max_result_bytes=budget))
                    self.assertLessEqual(encoded(bounded), budget)
                    fallback = json.loads(bounded['content'][0]['text'])
                    self.assertEqual(fallback['status'], 'unresolved')
                    self.assertTrue(fallback['budget_truncated'])
                    self.assertNotIn('returned_object', fallback)
                self.assertEqual(server.result('follow_import', dict(args, max_result_bytes=4000)), compact)
                return value

            value = check(left, self.left, 'old.ts')
            for field, replacement in (('path', 'new.ts'), ('start_byte', value['returned_object']['return']['start_byte'] + 1)):
                wrong = deepcopy(value['returned_object']['return'])
                wrong[field] = replacement
                with self.assertRaises(AssertionError):
                    endpoint(wrong, self.left, 'old.ts', returned)
            print('PASS return oracle rejects wrong path and shifted byte coordinate')
            importer = self.left / 'panel.tsx'
            retargeted = source.replace(b"'./old'", b"'./new'")
            importer.write_bytes(retargeted)
            check(left, self.left, 'new.ts')
            check(right, self.right, 'old.ts')

            shadowed = retargeted.replace(b'/**/', b'hook', 1)
            self.assertEqual(len(shadowed), len(retargeted))
            original_stat = importer.stat()
            importer.write_bytes(shadowed)
            os.utime(importer, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
            self.assertEqual(left.call('follow_import', args), {
                'status': 'unresolved', 'reason': 'use site does not uniquely confirm this import',
            })
            check(right, self.right, 'old.ts')
            importer.write_bytes(retargeted)
            check(left, self.left, 'new.ts')

    def test_returned_member_targets_stay_in_the_active_worktree(self):
        panel = ("import { controls } from './active';\n"
                 "function Panel() { const ui = controls();\n"
                 " return <>\n"
                 " <button onClick={() => ui.act()}>Restart</button>\n"
                 " <button onClick={() => other.act()}>Other</button>\n"
                 " <button onClick={() => ui.act()}>Again</button>\n"
                 " </>; }\n")
        hook = ("// ø 🎛\r\nfunction execute() { return 'outer'; }\r\n"
                "export function controls() {\r\n"
                " function release() { return 'active'; }\r\n"
                " function execute() { return release(); }\r\n"
                " return { act: execute };\r\n}\r\n")
        for root in (self.left, self.right):
            (root / 'panel.tsx').write_bytes(panel.encode())
            (root / 'active.ts').write_bytes(hook.encode())
            (root / 'edited.ts').write_bytes(hook.replace("'active'", "'edited'").encode())
        args = dict(path='panel.tsx', start_line=3, end_line=7, max_result_bytes=4000)
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            def check(server, root, path):
                value = server.call('read_source', args)
                self.assertEqual([x['handler']['start_line'] for x in value['verified_handlers']], [4, 6])
                for link in value['verified_handlers']:
                    self.assertEqual(link['citations'], {
                        'handler': f"panel.tsx:{link['handler']['start_line']}",
                        'local_binding': 'panel.tsx:2', 'import': 'panel.tsx:1',
                        'return': f'{path}:6', 'member_target': f'{path}:5'})
                    target = link['member_target']
                    self.assertEqual((target['member'], target['name'], target['path']),
                                     ('act', 'execute', path))
                    declaration = b'function execute() { return release(); }'
                    raw = (root / path).read_bytes()
                    start = raw.index(declaration)
                    self.assertEqual((target['start_byte'], target['end_byte']),
                                     (start, start + len(declaration)))
                    self.assertEqual((target['start_line'], target['end_line']), (5, 5))
                    reopened = server.call('read_source', dict(path=path, start_line=5, end_line=5))
                    self.assertEqual(reopened['excerpt'].encode(), b' ' + declaration + b'\r\n')
                # Drop every optional target before either previously fitting connection.
                prior = json.loads(json.dumps(value))
                for row in prior['verified_handlers']:
                    row.pop('member_target')
                    row['citations'].pop('member_target')
                text = json.dumps(prior, ensure_ascii=False, separators=(',', ':'))
                cap = len(json.dumps(dict(content=[dict(type='text', text=text)]),
                                     ensure_ascii=False, separators=(',', ':')).encode())
                bounded = server.call('read_source', dict(args, max_result_bytes=cap))
                self.assertEqual(bounded['excerpt'], prior['excerpt'])
                for actual, expected in zip(bounded['verified_handlers'], prior['verified_handlers']):
                    for key in ('handler', 'local_binding', 'import', 'return'):
                        self.assertEqual(actual[key], expected[key])
                reply = subprocess.run([self.binary, 'read-source', '--root', root,
                    '--max-result-bytes', '4000', 'panel.tsx', '3', '7'],
                    capture_output=True, check=True)
                self.assertEqual(json.loads(reply.stdout), value)
                return value
            original = check(left, self.left, 'active.ts')
            check(right, self.right, 'active.ts')
            (self.right / 'panel.tsx').write_bytes(panel.replace('./active', './edited').encode())
            check(right, self.right, 'edited.ts')
            self.assertEqual(check(left, self.left, 'active.ts'), original)

    def test_returned_member_target_survives_optional_focus(self):
        panel = ("import { controls } from './active';\n"
                 "function Panel() {\n"
                 "  const ui = controls();\n"
                 "  return (\n"
                 "    <button onClick={() => { ui.restart(); ui.canvas.current?.focus(); }}>\n"
                 "      Restart\n"
                 "    </button>\n"
                 "  );\n"
                 "}\n")
        hook = ("export function controls() {\n"
                "  function releaseHeldInputs() { return \"released\"; }\n"
                "  function restart() { return releaseHeldInputs(); }\n"
                "  const canvas = { current: null };\n"
                "  return { restart, canvas };\n"
                "}\n")
        for root in (self.left, self.right):
            (root / 'panel.tsx').write_text(panel, encoding='utf-8')
            (root / 'active.ts').write_text(hook, encoding='utf-8')
            (root / 'edited.ts').write_text(hook.replace('released', 'edited'), encoding='utf-8')

        args = dict(path='panel.tsx', start_line=2, end_line=9, max_result_bytes=4000)
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            def check(server, root, path):
                value = server.call('read_source', args)
                self.assertIn('verified_handlers', value, value)
                self.assertEqual(len(value['verified_handlers']), 1)
                link = value['verified_handlers'][0]
                self.assertEqual(link['member_target']['name'], 'restart')
                self.assertEqual(link['member_target']['path'], path)
                self.assertEqual(link['citations']['member_target'], f'{path}:3')
                selected = link['member_target']['symbol_id']
                direct = json.loads(subprocess.check_output([
                    self.binary, 'direct-callees', selected, '--root', root,
                ]))
                self.assertEqual(direct['callees'][0]['call_site']['excerpt'],
                                 'releaseHeldInputs()')
                return value

            original = check(left, self.left, 'active.ts')
            (self.right / 'panel.tsx').write_bytes(panel.replace('./active', './edited').encode())
            edited = check(right, self.right, 'edited.ts')
            self.assertNotEqual(original['verified_handlers'][0]['member_target']['path'],
                                edited['verified_handlers'][0]['member_target']['path'])
            self.assertEqual(check(left, self.left, 'active.ts'), original)
            for suffix in (
                    'ui.restart(); ui.canvas.current.focus();',
                    'ui.restart(ui.canvas.current?.focus());',
                    'ui.canvas.current?.focus(); ui.restart();',
                    'ui.restart(); ui.canvas.current?.[focus]();',
                    'ui.canvas = other; ui.restart(); ui.canvas.current?.focus();'):
                self.left.joinpath('panel.tsx').write_text(
                    panel.replace('ui.restart(); ui.canvas.current?.focus();', suffix),
                    encoding='utf-8')
                value = left.call('read_source', args)
                handlers = value.get('verified_handlers', [])
                self.assertTrue(not handlers or 'member_target' not in handlers[0], value)
            self.left.joinpath('panel.tsx').write_text(panel, encoding='utf-8')
            self.assertEqual(check(left, self.left, 'active.ts'), original)

    def test_verified_static_button_citation_stays_with_handler(self):
        from copy import deepcopy

        panel = ("import { controls } from './active';\n"
                 "function Panel() {\n"
                 "  const ui = controls();\n"
                 "  return (\n"
                 "    <button\n"
                 "      onClick={() => ui.restart()}\n"
                 "    >\n"
                 "      Restart\n"
                 "    </button>\n"
                 "  );\n"
                 "}\n"
                 "const Decoy = () => <button onClick={() => unknown.restart()}>Restart</button>;\n")
        hook = ("export function controls() {\n"
                "  function releaseHeldInputs() { return \"released\"; }\n"
                "  function restart() { return releaseHeldInputs(); }\n"
                "  return { restart };\n"
                "}\n")
        for root in (self.left, self.right):
            (root / 'panel.tsx').write_text(panel, encoding='utf-8')
            (root / 'active.ts').write_text(hook, encoding='utf-8')

        args = dict(path='panel.tsx', start_line=2, end_line=12, max_result_bytes=4000)
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            value = None
            for server, root in ((left, self.left), (right, self.right)):
                value = server.call('read_source', args)
                self.assertEqual(len(value['verified_handlers']), 1)
                self.assertEqual(value['verified_handlers'][0]['citations']['control'],
                                 'panel.tsx:5-9')
                self.assertNotIn('control', value['verified_handlers'][0])
                raw = (root / 'panel.tsx').read_bytes().splitlines(keepends=True)
                lines = value['excerpt'].encode().splitlines(keepends=True)
                self.assertEqual(lines[3:8], raw[4:9])
                cli = json.loads(subprocess.check_output([
                    self.binary, 'read-source', 'panel.tsx', '2', '12', '--root', root,
                    '--max-result-bytes', '4000']))
                self.assertEqual(cli, value)
                selected = value['verified_handlers'][0]['member_target']['symbol_id']
                direct = json.loads(subprocess.check_output([
                    self.binary, 'direct-callees', selected, '--root', root]))
                expected = server.call('get_call_hierarchy', dict(
                    repo=str(root), symbol_id=selected, direction='callees', depth=1))
                self.assertEqual(direct, expected)

            prior = deepcopy(value)
            prior['verified_handlers'][0]['citations'].pop('control')
            old_mcp_size = len(json.dumps(
                dict(content=[dict(type='text', text=json.dumps(
                    prior, ensure_ascii=False, separators=(',', ':')))]),
                ensure_ascii=False, separators=(',', ':')).encode())
            bounded = right.call('read_source', dict(args, max_result_bytes=old_mcp_size))
            self.assertEqual(bounded, prior)
            old_selection = value['verified_handlers'][0]['member_target']['symbol_id']
            active = (self.right / 'active.ts').read_text(encoding='utf-8')
            (self.right / 'active.ts').write_text(active.replace('released', 'released!'),
                                                  encoding='utf-8')
            stale = subprocess.run([
                self.binary, 'direct-callees', old_selection, '--root', self.right,
            ], capture_output=True)
            self.assertEqual(stale.returncode, 2)
            self.assertIn(b'stale', stale.stderr)
            (self.right / 'active.ts').write_text(active, encoding='utf-8')

            clipped = left.call('read_source', dict(args, end_line=8))
            self.assertNotIn('control', clipped['verified_handlers'][0])
            self.assertNotIn('control', clipped['verified_handlers'][0]['citations'])
            (self.left / 'panel.tsx').write_text(panel.replace('Restart', '{label}'),
                                                encoding='utf-8')
            dynamic = left.call('read_source', args)
            self.assertNotIn('control', dynamic['verified_handlers'][0])
            self.assertNotIn('control', dynamic['verified_handlers'][0]['citations'])

            (self.right / 'panel.tsx').write_text(panel.replace('./active', './edited'), encoding='utf-8')
            (self.right / 'edited.ts').write_text(hook.replace('released', 'released after edit'),
                                                  encoding='utf-8')
            edited = right.call('read_source', args)
            self.assertEqual(edited['verified_handlers'][0]['citations']['control'],
                             'panel.tsx:5-9')
            self.assertEqual(edited['verified_handlers'][0]['member_target']['path'], 'edited.ts')

    def test_call_chain_changes_are_versioned_and_bounded(self):
        changes = Path(__file__).resolve().parents[2] / "openspec" / "changes"
        fixture = changes / "compare-verified-call-chain" / "baseline.json"
        if not fixture.is_file():
            fixture, = (changes / "archive").glob("*-compare-verified-call-chain/baseline.json")
        frozen = json.loads(fixture.read_text(encoding="utf-8"))
        labels = frozen["independent_labels"]
        path, entry = labels["path"], labels["entry"]
        before = frozen["snapshots"]["original"]["source"].encode()
        after = frozen["snapshots"]["edited"]["source"].encode()
        (self.left / path).write_bytes(before)
        (self.left / "invalid.js").symlink_to("function dispatch() {}")
        multiple = (
            "function one() {}\nfunction two() {}\nfunction three() {}\n"
            "function dispatch() {\n  return one();\n  return two();\n}\n"
        )
        (self.left / "multiple.js").write_text(multiple, encoding="utf-8")
        repeated = multiple.replace("return one();", "one();").replace("return two();", "one();")
        (self.left / "repeated.js").write_text(repeated, encoding="utf-8")
        git(self.left, "add", ".")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Pin call-chain baseline")
        revision = subprocess.check_output(["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()
        git(self.right, "reset", "--hard", revision)
        (self.right / path).write_bytes(after)
        (self.right / "invalid.js").unlink()
        (self.right / "invalid.js").write_bytes(after)
        (self.right / "multiple.js").write_text(
            multiple.replace("return two()", "return three()"), encoding="utf-8")
        (self.right / "repeated.js").write_text(
            repeated.replace("  one();", "  three();", 1), encoding="utf-8")

        def cli(root):
            return json.loads(subprocess.check_output(
                [self.binary, "compare-call-chain", path, entry, "--root", root], timeout=15))

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            args = dict(repo=str(self.right), path=path, entry=entry)
            value = right.call("compare_call_chain", args)
            self.assertEqual(value, cli(self.right))
            self.assertEqual(value["before_revision"], revision)
            self.assertNotEqual(value["before_source_identity"], value["after_source_identity"])
            self.assertEqual(left.call("compare_call_chain", dict(args, repo=str(self.left)))["changes"], [])
            observed = {row["kind"]: row for row in value["changes"]}
            self.assertEqual(value["change_count"], len(labels["edit"]))
            self.assertEqual(set(observed), {row["kind"] for row in labels["edit"]})
            for expected in labels["edit"]:
                for version, data in (("before", before), ("after", after)):
                    label = expected[version]
                    hit = observed[expected["kind"]][version]
                    if label is None:
                        self.assertIsNone(hit)
                        continue
                    self.assertEqual(hit["version"], version)
                    self.assertEqual((hit["caller"], hit["target"]), (label["caller"], label["target"]))
                    for endpoint in (hit["call_site"], hit["destination"]):
                        self.assertEqual(endpoint["path"], path)
                        self.assertEqual(data[endpoint["start_byte"]:endpoint["end_byte"]],
                                         endpoint["excerpt"].encode())
                    self.assertEqual(hit["call_site"]["start_byte"], label["call_bytes"][0])
            bounded = right.result("compare_call_chain", dict(args, max_result_bytes=320))
            self.assertLessEqual(len(json.dumps(bounded, separators=(",", ":")).encode()), 320)
            self.assertTrue(json.loads(bounded["content"][0]["text"])["budget_truncated"])
            with self.assertRaises(ValueError):
                right.call("compare_call_chain", dict(args, path="invalid.js"))
            ambiguous = right.call("compare_call_chain", dict(args, path="multiple.js"))
            self.assertTrue(ambiguous["ambiguous_pairing"])
            self.assertEqual({row["kind"] for row in ambiguous["changes"]}, {"added", "removed"})
            repeated = right.call("compare_call_chain", dict(args, path="repeated.js"))
            self.assertTrue(repeated["ambiguous_pairing"])
            self.assertEqual(repeated["coverage"], "partial")
            self.assertEqual([(row["kind"], row["after"]["target"]) for row in repeated["changes"]],
                             [("added", "three")])
            (self.right / path).write_bytes(b"// shift\n" + before)
            self.assertEqual(right.call("compare_call_chain", args)["changes"], [])

    def test_call_chain_reports_direct_relative_import_redirect(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes"
        fixture_path = changes / "compare-direct-cross-file-call-redirect/baseline.json"
        if not fixture_path.is_file():
            fixture_path, = (changes / "archive").glob("*-compare-direct-cross-file-call-redirect/baseline.json")
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        sources = fixture["sources"]
        (self.left / "dispatch.js").write_text(sources["dispatch.js"], encoding="utf-8")
        (self.left / "retail.js").write_text(sources["retail.js"], encoding="utf-8")
        (self.left / "wholesale.js").write_text(sources["wholesale.js"], encoding="utf-8")
        (self.left / "dispatch.ts").write_text(
            sources["dispatch.js"].replace("./retail.js", "./retail.ts"), encoding="utf-8")
        (self.left / "dispatch-alias.js").write_text(
            sources["dispatch.js"].replace("{ quote }", "{ quote as boundQuote }")
            .replace("return quote(", "return boundQuote("), encoding="utf-8")
        (self.left / "dispatch-unrelated.js").write_text(
            sources["dispatch.js"].replace("function submit", "function unrelated")
            + "export function submit() { return 7; }\n", encoding="utf-8")
        (self.left / "dispatch-multiple.js").write_text(
            sources["dispatch.js"].replace("return quote(3);", "if (flag) { return quote(3); } return quote(5);")
            .replace("submit()", "submit(flag)"), encoding="utf-8")
        (self.left / "retail.ts").write_text(
            sources["retail.js"].replace(" * 2", " * 3"), encoding="utf-8")
        (self.left / "wholesale.ts").write_text(
            sources["wholesale.js"].replace(" * 4", " * 5"), encoding="utf-8")
        git(self.left, "add", ".")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Pin direct import baseline")
        revision = subprocess.check_output(
            ["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()
        git(self.right, "reset", "--hard", revision)
        (self.right / "dispatch.js").write_text(fixture["edited_entry"], encoding="utf-8")
        for path in ("dispatch-alias.js", "dispatch-unrelated.js", "dispatch-multiple.js"):
            (self.right / path).write_text(
                (self.left / path).read_text(encoding="utf-8").replace("./retail.js", "./wholesale.js"),
                encoding="utf-8")
        (self.right / "retail.ts").write_text(
            sources["retail.js"].replace(" * 2", " * 99"), encoding="utf-8")
        (self.right / "dispatch.ts").write_text(
            fixture["edited_entry"].replace("./wholesale.js", "./wholesale.ts"), encoding="utf-8")
        (self.right / "wholesale.ts").write_text(
            sources["wholesale.js"].replace(" * 4", " * 6"), encoding="utf-8")

        def check(path, expected_old, expected_new):
            args = {"repo": str(self.right), "path": path, "entry": "submit"}
            cli = json.loads(subprocess.check_output([
                self.binary, "compare-call-chain", path, "submit", "--root", self.right,
            ], timeout=15))
            with Stdio(self.binary, self.right) as server:
                value = server.call("compare_call_chain", args)
                self.assertEqual(value, cli)
                self.assertEqual(value["before_revision"], revision)
                self.assertEqual(value["change_count"], 1, value)
                row = value["changes"][0]
                self.assertEqual(row["kind"], "redirected")
                for version, expected in (("before", expected_old), ("after", expected_new)):
                    evidence = row[version]
                    self.assertEqual(evidence["call_site"]["path"], path)
                    self.assertEqual(evidence["destination"]["path"], expected["path"])
                    for endpoint in (evidence["call_site"], evidence["destination"]):
                        raw = (self.right / endpoint["path"]).read_bytes() if version == "after" else (
                            self.left / endpoint["path"]).read_bytes()
                        self.assertEqual(raw[endpoint["start_byte"]:endpoint["end_byte"]],
                                         endpoint["excerpt"].encode())
                    self.assertEqual(evidence["destination"]["excerpt"], expected["excerpt"])
                bounded = server.result("compare_call_chain", dict(args, max_result_bytes=320))
                compact = json.loads(bounded["content"][0]["text"])
                self.assertLessEqual(len(json.dumps(compact, separators=(",", ":")).encode()), 320)
                self.assertTrue(compact["budget_truncated"])

        check("dispatch.js", fixture["expected"]["before"]["destination"], {
            "path": "wholesale.js", "excerpt": "function quote(quantity) { return quantity * 4; }"})
        check("dispatch-alias.js", fixture["expected"]["before"]["destination"], {
            "path": "wholesale.js", "excerpt": "function quote(quantity) { return quantity * 4; }"})
        check("dispatch.ts", {
            "path": "retail.ts", "excerpt": "function quote(quantity) { return quantity * 3; }"}, {
            "path": "wholesale.ts", "excerpt": "function quote(quantity) { return quantity * 6; }"})
        with Stdio(self.binary, self.left) as sibling, Stdio(self.binary, self.right) as server:
            args = {"repo": str(self.right), "path": "dispatch.js", "entry": "submit"}
            self.assertEqual(
                sibling.call("compare_call_chain", dict(args, repo=str(self.left)))["changes"], [])
            (self.right / "dispatch.js").write_text("// shift\n" + sources["dispatch.js"], encoding="utf-8")
            self.assertEqual(server.call("compare_call_chain", args)["changes"], [])
            (self.right / "dispatch.js").write_text(fixture["edited_entry"], encoding="utf-8")
            unrelated = server.call("compare_call_chain", dict(args, path="dispatch-unrelated.js"))
            self.assertEqual(unrelated["changes"], [])
            self.assertEqual(unrelated["coverage"], "supported_subset")
            multiple = server.call("compare_call_chain", dict(args, path="dispatch-multiple.js"))
            self.assertEqual(multiple["changes"], [])
            self.assertEqual(multiple["coverage"], "partial")
            (self.right / "tsconfig.json").write_text('{"extends":"./resolver.json"}\n', encoding="utf-8")
            (self.right / "resolver.json").write_text(
                '{"compilerOptions":{"moduleSuffixes":[".alternate",""]}}\n', encoding="utf-8")
            divergent = server.call("compare_call_chain", args)
            self.assertEqual(divergent["changes"], [])
            self.assertEqual(divergent["coverage"], "partial")
            (self.right / "tsconfig.json").unlink()
            (self.right / "wholesale.js").write_text("export const quote = 0;\n", encoding="utf-8")
            noncallable = server.call("compare_call_chain", args)
            self.assertEqual(noncallable["changes"], [])
            self.assertEqual(noncallable["coverage"], "partial")

        (self.left / ".rgignore").write_text("retail.js\n", encoding="utf-8")
        git(self.left, "add", ".rgignore")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Exclude the historical destination")
        ignored_revision = subprocess.check_output(
            ["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()
        git(self.right, "reset", "--hard", ignored_revision)
        (self.right / ".rgignore").unlink()
        (self.right / "dispatch.js").write_text(fixture["edited_entry"], encoding="utf-8")
        cli = json.loads(subprocess.check_output([
            self.binary, "compare-call-chain", "dispatch.js", "submit", "--root", self.right,
        ], timeout=15))
        with Stdio(self.binary, self.right) as server:
            self.assertEqual(server.call("compare_call_chain", args), cli)
        self.assertEqual(cli["before_revision"], ignored_revision)
        self.assertEqual(cli["changes"], [])
        self.assertEqual(cli["coverage"], "partial")

        nested_sources = {
            "nested/dispatch.js": sources["dispatch.js"].replace("./retail.js", "./local.js"),
            "nested/local.js": sources["retail.js"],
            "nested/other.js": sources["wholesale.js"],
        }
        for nested_path, source in nested_sources.items():
            path = self.left / nested_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source, encoding="utf-8")
        (self.left / "nested/.rgignore").write_text("local.js\n", encoding="utf-8")
        git(self.left, "add", "nested")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Exclude the nested historical destination")
        nested_revision = subprocess.check_output(
            ["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()
        git(self.right, "reset", "--hard", nested_revision)
        (self.right / "nested/.rgignore").unlink()
        (self.right / "nested/dispatch.js").write_text(
            fixture["edited_entry"].replace("./wholesale.js", "./other.js"), encoding="utf-8")
        nested_args = {"repo": str(self.right), "path": "nested/dispatch.js", "entry": "submit"}
        with Stdio(self.binary, self.right) as server:
            nested = server.call("compare_call_chain", nested_args)
        self.assertEqual(nested["before_revision"], nested_revision)
        self.assertEqual(nested["changes"], [])
        self.assertEqual(nested["coverage"], "partial")

    def test_multi_file_change_impact(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes/archive"
        fixture = json.loads(
            (changes / "2026-12-12-compare-multi-file-change-impact/baseline.json").read_text(
                encoding="utf-8"))
        sources = fixture["base_sources"]
        for path, source in sources.items():
            (self.left / path).write_text(source, encoding="utf-8")
        git(self.left, "add", *sources)
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Pin multi-file impact sources")
        pinned = subprocess.check_output(
            ["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()
        git(self.right, "reset", "--hard", pinned)
        live = sources | fixture["cases"]["removed_route"]["working_changes"]
        for path, source in live.items():
            (self.right / path).write_text(source, encoding="utf-8")

        def cli(root, *limits):
            return json.loads(subprocess.check_output(
                [self.binary, "compare-change-impact", "--root", root, *limits], timeout=30))

        def exact_range(endpoint, source, excerpt):
            data = source.encode()
            start = data.index(excerpt.encode())
            self.assertEqual(endpoint["start_byte"], start)
            self.assertEqual(endpoint["end_byte"], start + len(excerpt.encode()))
            self.assertEqual(endpoint["start_line"], data[:start].count(b"\n") + 1)
            self.assertEqual(endpoint["excerpt"], excerpt)

        with Stdio(self.binary, self.right) as server:
            args = {"repo": str(self.right)}
            answer = server.call("compare_change_impact", args)
            self.assertEqual(answer, cli(self.right))
            capped = cli(self.right, "--max-result-bytes", "320")
            self.assertEqual(server.call("compare_change_impact", args | {"max_result_bytes": 320}),
                             capped)
        self.assertEqual(answer["before_revision"], pinned)
        self.assertTrue(capped["budget_truncated"])
        self.assertEqual(capped["changes"], [])
        self.assertEqual(cli(self.left)["changes"], [])
        rows = {row["name"]: row for row in answer["changes"]}
        self.assertEqual(set(rows), {"linePrice", "computeTax", "calculateOrder"})
        self.assertEqual(rows["linePrice"]["impact"]["after"]["callers"], [])
        for name, argument, versions in (
            ("linePrice", "price(quantity)", ("before",)),
            ("computeTax", "computeTax(subtotal)", ("before", "after")),
        ):
            row = rows[name]
            exact_range(row["before"], sources[row["path"]], sources[row["path"]].removeprefix("export ").rstrip())
            exact_range(row["after"], live[row["path"]], live[row["path"]].removeprefix("export ").rstrip())
            for version in versions:
                checkout = sources if version == "before" else live
                callers = row["impact"][version]["callers"]
                self.assertEqual([caller["caller_id"] for caller in callers], [
                    "order.ts::calculateOrder#function", "receipt.ts::printReceipt#function"])
                self.assertEqual(len(callers[1]["path"]), 2)
                exact_range(callers[0]["path"][0]["call_site"], checkout["order.ts"], argument)
                self.assertTrue(any(
                    hop["call_site"]["excerpt"] == "calculateOrder(quantity)"
                    for hop in callers[1]["path"]))

    def test_multi_file_change_impact_withholds_blocked_ancestors(self):
        directory = self.right / "impact"
        directory.mkdir()
        target = directory / "target.ts"
        target.write_text("export function target() { return 1; }\n", encoding="utf-8")

        def pin():
            git(self.right, "add", "-A", "impact")
            git(self.right, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-qm", "Pin ancestor state")

        def assert_partial():
            cli = json.loads(subprocess.check_output(
                [self.binary, "compare-change-impact", "--root", self.right], timeout=30))
            with Stdio(self.binary, self.right) as server:
                self.assertEqual(cli, server.call("compare_change_impact", {"repo": str(self.right)}))
            self.assertEqual(cli["source_coverage"], "partial")
            self.assertEqual(cli["changes"], [])

        pin()
        target.unlink()
        directory.rmdir()
        directory.symlink_to("missing", target_is_directory=True)
        assert_partial()
        pin()
        directory.unlink()
        directory.mkdir()
        target.write_text("export function target() { return 2; }\n", encoding="utf-8")
        assert_partial()

    def test_multi_file_change_impact_does_not_run_git_filters(self):
        attributes = self.right / ".gitattributes"
        attributes.write_text("*.ts filter=impact-probe\n", encoding="utf-8")
        source = self.right / "tracked.ts"
        source.write_text("export function tracked() { return 1; }\n", encoding="utf-8")
        git(self.right, "add", ".gitattributes", "tracked.ts")
        git(self.right, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Pin unfiltered source")
        git(self.right, "config", "filter.impact-probe.clean", "touch .impact-filter-ran; cat")
        index = Path(subprocess.check_output(
            ["git", "-C", self.right, "rev-parse", "--path-format=absolute", "--git-path", "index"],
            text=True).strip())
        before = index.read_bytes()
        source.write_text("export function tracked() { return 12; }\n", encoding="utf-8")
        answer = json.loads(subprocess.check_output(
            [self.binary, "compare-change-impact", "--root", self.right], timeout=30))
        self.assertEqual([row["name"] for row in answer["changes"]], ["tracked"])
        self.assertFalse((self.right / ".impact-filter-ran").exists())
        self.assertEqual(index.read_bytes(), before)

    def test_multi_file_change_impact_bounds_live_discovery(self):
        filler = self.right / "notes"
        filler.mkdir()
        for index in range(4096):
            (filler / f"{index}.txt").touch()
        answer = json.loads(subprocess.check_output(
            [self.binary, "compare-change-impact", "--root", self.right], timeout=30))
        self.assertEqual(answer["source_coverage"], "partial")
        self.assertEqual(answer["changes"], [])
        self.assertIn("live source discovery", answer["reason"])

    def test_call_chain_reports_workspace_export_redirect(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes"
        archived = json.loads((changes / "archive/2026-12-07-verify-local-workspace-package-export/baseline.json").read_text(encoding="utf-8"))
        sources = archived["sources"]
        (self.left / "package.json").write_text(sources["package.json"], encoding="utf-8")
        for path in ("entry.js", "direct.js", "packages/quote/package.json", "packages/quote/src/base.js", "packages/quote/src/retargeted.js"):
            target = self.left / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(sources[path], encoding="utf-8")
        (self.left / "node_modules/@astrograph-fixture").mkdir(parents=True)
        (self.left / "node_modules/@astrograph-fixture/quote").symlink_to(
            (self.left / "packages/quote").resolve(), target_is_directory=True)
        git(self.left, "add", "package.json", "entry.js", "direct.js", "packages/quote")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Pin workspace export baseline")
        revision = subprocess.check_output(
            ["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()
        git(self.right, "reset", "--hard", revision)
        (self.right / "node_modules/@astrograph-fixture").mkdir(parents=True, exist_ok=True)
        quote_link = self.right / "node_modules/@astrograph-fixture/quote"
        if quote_link.is_symlink():
            quote_link.unlink()
        elif quote_link.exists():
            shutil.rmtree(quote_link)
        quote_link.symlink_to((self.right / "packages/quote").resolve(), target_is_directory=True)
        (self.right / "packages/quote/package.json").write_text(
            archived["retargeted_manifest"], encoding="utf-8")

        node = subprocess.check_output([
            "node", "-e", "import('./entry.js').then(({submit}) => console.log(JSON.stringify(submit())))",
        ], cwd=self.right, text=True)
        self.assertIn("retargeted", node)

        args = {"repo": str(self.right), "path": "entry.js", "entry": "submit"}
        cli = json.loads(subprocess.check_output([
            self.binary, "compare-call-chain", "entry.js", "submit", "--root", self.right,
        ], timeout=15))
        with Stdio(self.binary, self.right) as server:
            value = server.call("compare_call_chain", args)
        self.assertEqual(value, cli)
        self.assertEqual(value["before_revision"], revision)
        self.assertEqual(value["change_count"], 1, value)
        row = value["changes"][0]
        self.assertEqual(row["kind"], "redirected")
        self.assertEqual(row["before"]["destination"]["path"], "packages/quote/src/base.js")
        self.assertEqual(row["after"]["destination"]["path"], "packages/quote/src/retargeted.js")
        self.assertEqual(row["before"]["package_export"]["excerpt"], sources["packages/quote/package.json"].rstrip())
        self.assertEqual(row["after"]["package_export"]["excerpt"], archived["retargeted_manifest"].rstrip())
        self.assertEqual(row["before"]["call_site"]["path"], "entry.js")
        self.assertEqual(row["after"]["call_site"]["path"], "entry.js")

        def exact(proof, root, expected_path, expected_excerpt):
            self.assertEqual(proof["path"], expected_path)
            raw = (root / expected_path).read_bytes()
            expected_bytes = expected_excerpt.encode()
            start = raw.index(expected_bytes)
            end = start + len(expected_bytes)
            self.assertEqual((proof["start_byte"], proof["end_byte"]), (start, end))
            self.assertEqual(proof["excerpt"], expected_excerpt)
            self.assertEqual(proof["start_line"], 1 + raw[:start].count(b"\n"))
            self.assertEqual(proof["end_line"], 1 + raw[:end - 1].count(b"\n"))

        for version, root, leaf, manifest_source in (
                ("before", self.left, "base", sources["packages/quote/package.json"]),
                ("after", self.right, "retargeted", archived["retargeted_manifest"])):
            evidence = row[version]
            self.assertEqual(evidence["version"], version)
            self.assertEqual((evidence["caller"], evidence["target"], evidence["role"]),
                             ("submit", "calculateQuote", "return"))
            exact(evidence["call_site"], root, "entry.js", "quote(2.5)")
            destination = f"packages/quote/src/{leaf}.js"
            exact(evidence["destination"], root, destination,
                  sources[destination].removeprefix("export ").rstrip())
            self.assertEqual(evidence["destination_id"], f"{destination}::calculateQuote#function")
            export = evidence["package_export"]
            exact(export, root, "packages/quote/package.json", manifest_source.rstrip())
            self.assertEqual(json.loads(export["excerpt"])["exports"]["./pricing"],
                             f"./src/{leaf}.js")

        # The unedited linked checkout and the relative call in the edited
        # checkout keep their own bindings.
        for root, path in ((self.left, "entry.js"), (self.right, "direct.js")):
            unchanged_args = {"repo": str(root), "path": path, "entry": "submit"}
            unchanged_cli = json.loads(subprocess.check_output([
                self.binary, "compare-call-chain", path, "submit", "--root", root,
            ], timeout=15))
            with Stdio(self.binary, root) as unchanged_server:
                unchanged_mcp = unchanged_server.call("compare_call_chain", unchanged_args)
            self.assertEqual(unchanged_mcp, unchanged_cli)
            self.assertEqual(unchanged_mcp["before_revision"], revision)
            self.assertEqual(unchanged_mcp["changes"], [])
            self.assertEqual(unchanged_mcp["coverage"], "supported_subset")

        limited_cli = subprocess.check_output([
            self.binary, "compare-call-chain", "entry.js", "submit", "--root", self.right,
            "--max-result-bytes", "320",
        ], timeout=15).rstrip(b"\n")
        with Stdio(self.binary, self.right) as server:
            limited_mcp = server.result("compare_call_chain", dict(args, max_result_bytes=320))
        limited_mcp_bytes = json.dumps(limited_mcp, ensure_ascii=False, separators=(",", ":")).encode()
        for wire, bounded in (
                (limited_cli, json.loads(limited_cli)),
                (limited_mcp_bytes, json.loads(limited_mcp["content"][0]["text"]))):
            self.assertLessEqual(len(wire), 320)
            self.assertTrue(bounded["budget_truncated"])
            self.assertEqual(bounded["coverage"], "partial")
            self.assertEqual(bounded["changes"], [])

        (self.right / "packages/quote/src/base.js").write_text(
            sources["packages/quote/src/base.js"].replace("source: 'base'", "source: 'stale-edit'"),
            encoding="utf-8")
        stale = subprocess.check_output([
            "node", "-e", "import('./entry.js').then(({submit}) => console.log(JSON.stringify(submit())))",
        ], cwd=self.right, text=True)
        self.assertIn("retargeted", stale)
        (self.right / "packages/quote/src/retargeted.js").write_text(
            sources["packages/quote/src/retargeted.js"].replace("Math.floor(quantity)", "Math.floor(quantity) + 1"),
            encoding="utf-8")
        correct = subprocess.check_output([
            "node", "-e", "import('./entry.js').then(({submit}) => console.log(JSON.stringify(submit())))",
        ], cwd=self.right, text=True)
        self.assertIn('"total":3', correct)

        git(self.right, "reset", "--hard", revision)
        entry = self.right / "entry.js"
        entry.write_text(
            'import { unused } from "@astrograph-fixture/other/unused";\n' + sources["entry.js"],
            encoding="utf-8")
        git(self.right, "add", "entry.js")
        git(self.right, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Include an unrelated package-shaped binding")
        (self.right / "packages/quote/package.json").write_text(
            archived["retargeted_manifest"], encoding="utf-8")
        with Stdio(self.binary, self.right) as server:
            selected = server.call("compare_call_chain", args)
        self.assertEqual(selected["change_count"], 1, selected)
        self.assertEqual(selected["changes"][0]["after"]["destination"]["path"],
                         "packages/quote/src/retargeted.js")

        # A body-only edit and an unrelated export do not redirect this binding.
        git(self.right, "reset", "--hard", revision)
        (self.right / "packages/quote/package.json").write_text(
            json.dumps({"name": "@astrograph-fixture/quote", "version": "1.0.0",
                        "type": "module", "exports": {
                            "./pricing": "./src/base.js", "./unrelated": "./src/retargeted.js"}}),
            encoding="utf-8")
        (self.right / "packages/quote/src/base.js").write_text(
            sources["packages/quote/src/base.js"].replace("source: 'base'", "source: 'body-only'"),
            encoding="utf-8")
        with Stdio(self.binary, self.right) as server:
            unchanged = server.call("compare_call_chain", args)
        self.assertEqual(unchanged["changes"], [], unchanged)
        self.assertEqual(unchanged["coverage"], "supported_subset")

        # Conditional exports are outside the verified literal-export subset.
        (self.right / "packages/quote/package.json").write_text(
            json.dumps({"name": "@astrograph-fixture/quote", "version": "1.0.0",
                        "type": "module", "exports": {
                            "./pricing": {"import": "./src/retargeted.js",
                                          "default": "./src/base.js"}}}),
            encoding="utf-8")
        with Stdio(self.binary, self.right) as server:
            conditional = server.call("compare_call_chain", args)
        self.assertEqual(conditional["changes"], [], conditional)
        self.assertEqual(conditional["coverage"], "partial", conditional)

        owner = json.loads(sources["package.json"])
        owner["name"] = "@astrograph-fixture/quote"
        owner["exports"] = {"./pricing": "./packages/quote/src/retargeted.js"}
        for path, contents in (
            ("package.json", json.dumps(owner)),
            ("packages/duplicate/package.json", sources["packages/quote/package.json"]),
        ):
            with self.subTest(historical_manifest=path):
                git(self.right, "reset", "--hard", revision)
                manifest = self.right / path
                manifest.parent.mkdir(parents=True, exist_ok=True)
                manifest.write_text(contents, encoding="utf-8")
                git(self.right, "add", path)
                git(self.right, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "commit", "-qm", "Pin ambiguous historical workspace")
                if path == "package.json":
                    manifest.write_text(sources[path], encoding="utf-8")
                else:
                    manifest.unlink()
                (self.right / "packages/quote/package.json").write_text(
                    archived["retargeted_manifest"], encoding="utf-8")
                with Stdio(self.binary, self.right) as server:
                    unsupported = server.call("compare_call_chain", args)
                self.assertEqual(unsupported["coverage"], "partial", unsupported)
                self.assertEqual(unsupported["changes"], [], unsupported)

    def test_call_chain_withholds_link_ancestor_and_ts_overrides(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes"
        archived = json.loads((changes / "archive/2026-12-07-verify-local-workspace-package-export/baseline.json").read_text(encoding="utf-8"))
        sources = archived["sources"]
        package = "@astrograph-fixture/quote"
        manifest = "packages/quote/package.json"
        for path in ("package.json", "entry.js", "entry.ts", manifest,
                     "packages/quote/src/base.js", "packages/quote/src/retargeted.js"):
            target = self.left / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(sources["entry.js" if path == "entry.ts" else path], encoding="utf-8")
        (self.left / "override.js").write_text(
            "export function calculateQuote(quantity) { return quantity + 42; }", encoding="utf-8")
        enabled = {"module": "ESNext", "moduleResolution": "bundler", "allowJs": True,
                   "noEmit": True, "resolvePackageJsonExports": True}

        def write_config(root, options):
            (root / "tsconfig.json").write_text(json.dumps({"compilerOptions": options}), encoding="utf-8")

        write_config(self.left, enabled)
        git(self.left, "add", "package.json", "entry.js", "entry.ts", "override.js",
            "packages/quote", "tsconfig.json")

        def commit(message):
            git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-qm", message)
            return subprocess.check_output(["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()

        original = commit("Pin the unchanged workspace fixture")
        scope = self.right / "node_modules/@astrograph-fixture"

        def edit_checkout(revision):
            git(self.right, "reset", "--hard", revision)
            if scope.is_symlink():
                scope.unlink()
            scope.mkdir(parents=True, exist_ok=True)
            quote_link = scope / "quote"
            if quote_link.is_symlink():
                quote_link.unlink()
            quote_link.symlink_to((self.right / "packages/quote").resolve(), target_is_directory=True)
            (self.right / manifest).write_text(archived["retargeted_manifest"], encoding="utf-8")

        def compare(entry, expected_coverage, expected_count):
            args = {"repo": str(self.right), "path": entry, "entry": "submit"}
            cli = json.loads(subprocess.check_output([
                self.binary, "compare-call-chain", entry, "submit", "--root", self.right,
            ], timeout=15))
            with Stdio(self.binary, self.right) as server:
                mcp = server.call("compare_call_chain", args)
            self.assertEqual(mcp, cli)
            self.assertEqual((mcp["coverage"], len(mcp["changes"])),
                             (expected_coverage, expected_count), mcp)

        vendor_scope = self.left / "vendor_modules/@astrograph-fixture"
        vendor = vendor_scope / "quote"
        vendor.mkdir(parents=True)
        (vendor / "package.json").write_text(json.dumps({
            "name": package, "type": "module", "exports": {"./pricing": "./index.js"},
        }), encoding="utf-8")
        (vendor / "index.js").write_text(
            "export function calculateQuote() { return {source:'vendor',total:42}; }", encoding="utf-8")
        tracked_scope = self.left / "node_modules/@astrograph-fixture"
        tracked_scope.parent.mkdir(parents=True)
        tracked_scope.symlink_to("../vendor_modules/@astrograph-fixture", target_is_directory=True)
        git(self.left, "add", "-f", "node_modules/@astrograph-fixture", "vendor_modules")
        vendor_revision = commit("Pin a tracked installation ancestor selecting a vendor package")

        def node_result(root):
            return json.loads(subprocess.check_output([
                "node", "--input-type=module", "-e",
                "import {submit} from './entry.js'; console.log(JSON.stringify(submit()))",
            ], cwd=root, text=True, timeout=15))

        self.assertEqual(node_result(self.left), {"source": "vendor", "total": 42})
        edit_checkout(vendor_revision)
        self.assertEqual(node_result(self.right), {"source": "retargeted", "total": 2})
        compare("entry.js", "partial", 0)

        # The TypeScript cases have a separate baseline with ordinary placement.
        git(self.left, "reset", "--hard", original)
        override = dict(enabled, paths={f"{package}/pricing": ["./override.js"]})
        write_config(self.left, override)
        git(self.left, "add", "tsconfig.json")
        historical_override = commit("Pin a TypeScript path override")
        edit_checkout(historical_override)
        write_config(self.right, enabled)
        compare("entry.ts", "partial", 0)

        edit_checkout(original)
        write_config(self.right, override)
        compare("entry.ts", "partial", 0)

        write_config(self.right, dict(enabled, paths={"@/*": ["./src/*"]}))
        compare("entry.ts", "supported_subset", 1)

        # Verify disabled export resolution independently in each version.
        disabled = dict(enabled, resolvePackageJsonExports=False)
        git(self.left, "reset", "--hard", original)
        write_config(self.left, disabled)
        git(self.left, "add", "tsconfig.json")
        disabled_historical = commit("Pin disabled package exports")
        edit_checkout(disabled_historical)
        compare("entry.ts", "partial", 0)
        write_config(self.right, enabled)
        compare("entry.ts", "partial", 0)

        edit_checkout(original)
        write_config(self.right, disabled)
        compare("entry.ts", "partial", 0)
        compare("entry.js", "partial", 0)

        # Compiler defaults that bypass package exports cannot verify the
        # redirect. Preserve defaults to the supported bundler resolver.
        for module, coverage, count in (("CommonJS", "partial", 0), ("ESNext", "partial", 0),
                                        ("Preserve", "supported_subset", 1)):
            with self.subTest(module=module):
                write_config(self.right, {"module": module})
                compare("entry.ts", coverage, count)
        (self.right / "tsconfig.json").unlink()
        compare("entry.ts", "partial", 0)

    def test_changed_symbols_are_versioned_and_owner_matched(self):
        changes = Path(__file__).resolve().parents[2] / "openspec" / "changes"
        fixture_path = changes / "compare-changed-symbols" / "baseline.json"
        if not fixture_path.is_file():
            fixture_path, = (changes / "archive").glob("*-compare-changed-symbols/baseline.json")
        frozen = json.loads(fixture_path.read_text(encoding="utf-8"))
        fixture = frozen["files"]["quote.py"]
        path = "quote.py"
        (self.left / path).write_text(fixture["before"], encoding="utf-8")
        git(self.left, "add", ".")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "-qm", "Pin changed-symbol baseline")
        revision = subprocess.check_output(["git", "-C", self.left, "rev-parse", "HEAD"], text=True).strip()
        git(self.right, "reset", "--hard", revision)
        (self.right / path).write_text(fixture["after"], encoding="utf-8")

        def cli(root):
            return json.loads(subprocess.check_output(
                [self.binary, "changed-symbols", path, "--root", root], timeout=15))

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            args = dict(repo=str(self.right), path=path)
            value = right.call("compare_changed_symbols", args)
            self.assertEqual(value, cli(self.right))
            self.assertEqual(value["before_revision"], revision)
            self.assertNotEqual(value["before_source_identity"], value["after_source_identity"])
            self.assertEqual(left.call("compare_changed_symbols", dict(args, repo=str(self.left)))["changes"], [])
            observed = {(row["kind"], row["owner"], row["name"]): row for row in value["changes"]}
            self.assertEqual(set(observed), {
                ("modified", "LiveQuote", "amount"),
                ("removed", None, "legacy_total"),
                ("added", None, "current_total"),
            })
            for row in value["changes"]:
                for version in ("before", "after"):
                    evidence = row.get(version)
                    if evidence is not None:
                        source = fixture[version]
                        self.assertEqual(source.encode()[evidence["start_byte"]:evidence["end_byte"]],
                                         evidence["excerpt"].encode())
            for limit in (320, 1000):
                bounded = right.result("compare_changed_symbols", dict(args, max_result_bytes=limit))
                self.assertLessEqual(len(json.dumps(bounded, separators=(",", ":")).encode()), limit)
                limited = json.loads(bounded["content"][0]["text"])
                self.assertTrue(limited["budget_truncated"])
                self.assertEqual(limited["source_coverage"], "partial")
                self.assertEqual(limited["changes"], value["changes"][:len(limited["changes"])])
            (self.right / path).write_text("# shift\n" + fixture["before"], encoding="utf-8")
            self.assertEqual(right.call("compare_changed_symbols", args)["changes"], [])

    def test_relative_candidates_live_competitor_and_dotted_policy(self):
        root = self.left
        entry = root / "entry.ts"
        (root / ".ignore").write_text("widget.tsx\n")

        def write_target(path, value):
            body = f"function finish() {{ return {value}; }}"
            prefix = "// café 🍐\r\nexport ".encode()
            (root / path).write_bytes(prefix + body.encode() + b"\r\n")
            return dict(path=path, start_line=2, end_line=2, start_byte=len(prefix),
                        end_byte=len(prefix) + len(body.encode()), excerpt=body)

        def select(specifier):
            entry.write_text(f"import {{ finish }} from '{specifier}';\n"
                             "export function submit() { return finish(); }\n")

        def query(server):
            imported = server.call("follow_import", dict(path="entry.ts", name="finish"))
            calls = server.call("get_call_hierarchy", dict(
                repo=str(root), symbol_id="entry.ts::submit#function", direction="callees"))
            call, = calls["callees"]
            return imported, call

        select("./widget")
        expected = write_target("widget.ts", 7)
        with Stdio(self.binary, root) as server:
            for row in query(server):
                self.assertEqual(row["destination"], expected)

            write_target("widget.tsx", 8)
            for row in query(server):
                self.assertEqual(row["status"], "unresolved")
                self.assertNotIn("destination", row)

            (root / "widget.tsx").unlink()
            expected = write_target("widget.ts", 9)
            for row in query(server):
                self.assertEqual(row["destination"], expected)

            # A dotted stem resolves consistently for browsing and calls.
            select("./widget.part")
            expected = write_target("widget.part.ts", 5)
            imported, call = query(server)
            self.assertEqual(imported["destination"], expected)
            self.assertEqual(call["destination"], expected)

            select("./widget.part.ts")
            for row in query(server):
                self.assertEqual(row["destination"], expected)

    def test_named_reexport_keeps_versioned_call_evidence(self):
        changes = Path(__file__).resolve().parents[2] / "openspec" / "changes"
        fixture = changes / "follow-explicit-named-reexports" / "baseline.json"
        if not fixture.is_file():
            fixture, = (changes / "archive").glob("*-follow-explicit-named-reexports/baseline.json")
        sources = json.loads(fixture.read_text(encoding="utf-8"))["sources"]
        for root in (self.left, self.right):
            for path, source in sources.items():
                (root / path).write_bytes(source.encode())
            (root / "direct-module.ts").write_text(
                "import { computeTotal as finish } from './legacy.mts';\n"
                "export function submit() { return finish(); }\n", encoding="utf-8")
            (root / "legacy.mts").write_bytes(sources["core.ts"].encode())

        def exact(row, root, path):
            self.assertEqual(row["path"], path)
            raw = (root / path).read_bytes()
            self.assertEqual(raw[row["start_byte"]:row["end_byte"]], row["excerpt"].encode())

        def check(server, root, expected):
            imported = server.call("follow_import", {"path":"entry.ts", "name":"finish"})
            from_cli = subprocess.check_output(
                [self.binary, "follow-import", "entry.ts", "finish", "--root", root], timeout=15)
            self.assertEqual(imported, json.loads(from_cli))
            self.assertEqual(imported["status"], "resolved")
            exact(imported["import"], root, "entry.ts")
            exact(imported["reexport"], root, "billing.ts")
            exact(imported["destination"], root, expected)
            graph = server.call("get_call_hierarchy", {
                "repo":str(root), "symbol_id":"entry.ts::submit#function", "direction":"callees",
            })
            hit, = graph["callees"]
            self.assertEqual(hit["status"], "resolved")
            exact(hit["call_site"], root, "entry.ts")
            exact(hit["reexport"], root, "billing.ts")
            exact(hit["destination"], root, expected)

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            check(left, self.left, "core.ts")
            check(right, self.right, "core.ts")
            (self.right / "billing.ts").write_bytes(sources["billing.ts"].replace("./core", "./replacement").encode())
            check(right, self.right, "replacement.ts")
            check(left, self.left, "core.ts")
            direct = right.call("get_call_hierarchy", {
                "repo":str(self.right), "symbol_id":"direct-module.ts::submit#function", "direction":"callees",
            })
            hit, = direct["callees"]
            self.assertEqual(hit["status"], "resolved")
            exact(hit["destination"], self.right, "legacy.mts")

    def test_exact_callee_selection_freshness_in_linked_worktrees(self):
        receiver_write = 'eval("ui.act = replacement");'
        padding = '/*' + ' ' * (len(receiver_write) - 4) + '*/'
        panel = ("import { controls } from './active';\n"
                 "function Panel() { const ui = controls(); const replacement = () => 'changed'; "
                 + padding + "\n"
                 "return <button onClick={() => ui.act()}>Restart</button>; }\n")
        marker = " // reserved for a member write\r\n"
        source = ("// ø 🎛\r\nfunction execute() { return 'outer'; }\r\n"
                  "export function controls() {\r\n"
                  " function release() { return 'actual'; }\r\n"
                  " function revised() { return 'edited'; }\r\n"
                  " function execute() { return release(); }\r\n"
                  + marker + " return { act: execute };\r\n}\r\n")
        for root in (self.left, self.right):
            (root / 'active.ts').write_bytes(source.encode())
            (root / 'panel.tsx').write_bytes(panel.encode())

        def evidence(server):
            target = server.call('read_source', dict(path='panel.tsx', start_line=3,
                end_line=3, max_result_bytes=4000))['verified_handlers'][0]['member_target']
            reopened = server.call('read_source', dict(path=target['path'],
                start_line=target['start_line'], end_line=target['end_line']))
            self.assertIn('function execute()', reopened['excerpt'])
            return target

        def outgoing(server, root, selection, call, declaration):
            result = server.call('get_call_hierarchy', dict(repo=str(root),
                symbol_id=selection['symbol_id'], direction='callees'))
            cli = json.loads(subprocess.check_output([
                self.binary, 'direct-callees', selection['symbol_id'], '--root', root,
            ], timeout=15))
            self.assertEqual(cli, result)
            self.assertEqual(result['call_count'], 1)
            row = result['callees'][0]
            self.assertEqual(row['status'], 'resolved')
            self.assertEqual(row['call_site']['excerpt'], call)
            self.assertEqual(row['destination']['excerpt'], declaration)
            raw = (root / 'active.ts').read_bytes()
            for site in (result['source'], row['call_site'], row['destination']):
                self.assertEqual(raw[site['start_byte']:site['end_byte']], site['excerpt'].encode())
            return result

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            original = evidence(left)
            old = evidence(right)
            self.assertNotEqual(original['symbol_id'], old['symbol_id'])
            # Edit the receiver's property in one checkout without changing its size or mtime.
            receiver_path = self.right / 'panel.tsx'
            receiver_stat = receiver_path.stat()
            changed_panel = panel.replace(padding, receiver_write)
            self.assertEqual(len(changed_panel.encode()), len(panel.encode()))
            receiver_path.write_bytes(changed_panel.encode())
            os.utime(receiver_path, ns=(receiver_stat.st_atime_ns, receiver_stat.st_mtime_ns))
            row = right.call('read_source', dict(path='panel.tsx', start_line=3, end_line=3, max_result_bytes=4000))
            self.assertEqual(row['excerpt'], changed_panel.splitlines(keepends=True)[2])
            self.assertFalse(any('member_target' in x for x in row.get('verified_handlers', [])))
            self.assertEqual(evidence(left), original)
            receiver_path.write_bytes(panel.encode())
            os.utime(receiver_path, ns=(receiver_stat.st_atime_ns, receiver_stat.st_mtime_ns))
            self.assertEqual(evidence(right), old)

            args = dict(repo=str(self.right), direction='callees')
            with self.assertRaisesRegex(ValueError, 'stale declaration selection'):
                right.call('get_call_hierarchy', dict(args, symbol_id=original['symbol_id']))
            baseline = outgoing(left, self.left, original, 'release()', "function release() { return 'actual'; }")
            outgoing(right, self.right, old, 'release()', "function release() { return 'actual'; }")
            bounded = subprocess.check_output([
                self.binary, 'direct-callees', original['symbol_id'], '--root', self.left,
                '--max-result-bytes', '320',
            ], timeout=15)
            self.assertLessEqual(len(bounded.rstrip(b'\n')), 320)
            self.assertTrue(json.loads(bounded)['budget_truncated'])
            edited = source.replace('return release();', 'return revised();')
            self.assertEqual(len(source.encode()), len(edited.encode()))
            (self.right / 'active.ts').write_bytes(edited.encode())
            with self.assertRaisesRegex(ValueError, 'stale declaration selection'):
                right.call('get_call_hierarchy', dict(args, symbol_id=old['symbol_id']))
            fresh = evidence(right)
            self.assertEqual((fresh['start_byte'], fresh['end_byte']), (old['start_byte'], old['end_byte']))
            self.assertNotEqual(fresh['symbol_id'], old['symbol_id'])
            outgoing(right, self.right, fresh, 'revised()', "function revised() { return 'edited'; }")
            self.assertEqual(outgoing(left, self.left, original, 'release()',
                "function release() { return 'actual'; }"), baseline)
            # Full source identity also rejects an edit outside the selected span.
            (self.right / 'active.ts').write_bytes(edited.replace("'edited'", "'change'").encode())
            with self.assertRaisesRegex(ValueError, 'stale declaration selection'):
                right.call('get_call_hierarchy', dict(args, symbol_id=fresh['symbol_id']))

            # A same-size write to the selected member removes only the callable link.
            params = dict(path='panel.tsx', start_line=3, end_line=3, max_result_bytes=4000)
            before, = right.call('read_source', params)['verified_handlers']
            state = (self.right / 'active.ts').stat()
            raw = (self.right / 'active.ts').read_bytes()
            replacement = ' execute = revised;'.ljust(len(marker) - 2) + '\r\n'
            changed = raw.replace(marker.encode(), replacement.encode())
            self.assertNotEqual(changed, raw)
            self.assertEqual(len(changed), len(raw))
            (self.right / 'active.ts').write_bytes(changed)
            os.utime(self.right / 'active.ts', ns=(state.st_atime_ns, state.st_mtime_ns))
            after, = right.call('read_source', params)['verified_handlers']
            self.assertEqual(after['return'], before['return'])
            self.assertEqual(after['return']['excerpt'], 'return { act: execute };')
            self.assertNotIn('member_target', after)
            self.assertEqual(evidence(left), original)

    def test_verified_callee_destination_continues_exactly(self):
        source = ("export function controls() {\n"
                  "  function resetPointer() { return \"released\"; }\n"
                  "  function releaseHeldInputs() { return resetPointer(); }\n"
                  "  function restart() { return releaseHeldInputs(); }\n"
                  "  return { restart };\n"
                  "}\n\n"
                  "function outgoingDecoy() { function releaseHeldInputs() { return \"unused\"; } "
                  "return releaseHeldInputs(); }\n")
        for root in (self.left, self.right):
            (root / "ui" / "hooks").mkdir(parents=True)
            (root / "ui" / "hooks" / "active.ts").write_text(source, encoding="utf-8")

        def outgoing(server, root, symbol):
            mcp = server.call("get_call_hierarchy", {
                "repo": str(root), "symbol_id": symbol, "direction": "callees",
            })
            cli = json.loads(subprocess.check_output([
                self.binary, "direct-callees", symbol, "--root", root,
            ], timeout=15))
            self.assertEqual(cli, mcp)
            return mcp

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            first = outgoing(left, self.left, "ui/hooks/active.ts::restart#function")
            row = first["callees"][0]
            self.assertEqual(row["destination"]["excerpt"],
                             "function releaseHeldInputs() { return resetPointer(); }")
            selected = row["selection"]
            second = outgoing(left, self.left, selected)
            self.assertEqual(second["callees"][0]["call_site"]["excerpt"], "resetPointer()")
            self.assertEqual(second["callees"][0]["destination"]["excerpt"],
                             'function resetPointer() { return "released"; }')
            with self.assertRaisesRegex(ValueError, "absent or ambiguous"):
                left.call("get_call_hierarchy", {
                    "repo": str(self.left),
                    "symbol_id": "ui/hooks/active.ts::releaseHeldInputs#function",
                    "direction": "callees",
                })
            right_first = outgoing(right, self.right,
                                   "ui/hooks/active.ts::restart#function")
            right_selected = right_first["callees"][0]["selection"]
            outgoing(right, self.right, right_selected)
            (self.right / "ui" / "hooks" / "active.ts").write_text(
                source.replace("resetPointer()", "resetPointeR()"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "stale declaration selection"):
                right.call("get_call_hierarchy", {
                    "repo": str(self.right), "symbol_id": right_selected,
                    "direction": "callees",
                })
            fresh = outgoing(right, self.right,
                             "ui/hooks/active.ts::restart#function")
            fresh_selected = fresh["callees"][0]["selection"]
            self.assertNotEqual(fresh_selected, right_selected)
            self.assertEqual(outgoing(right, self.right, fresh_selected)["callees"][0]
                             ["call_site"]["excerpt"], "resetPointeR()")
            start = row["destination"]["start_byte"]
            end = row["destination"]["end_byte"]
            identity = selected.rsplit(":", 1)[1]
            shifted = (f"ui/hooks/active.ts::releaseHeldInputs#function@"
                       f"{start + 1}:{end}:{identity}")
            with self.assertRaisesRegex(ValueError, "absent or ambiguous"):
                left.call("get_call_hierarchy", {
                    "repo": str(self.left), "symbol_id": shifted,
                    "direction": "callees",
                })
            self.assertIn("selection", second["callees"][0])
            del second["callees"][0]["selection"]
            compact = json.dumps(second, ensure_ascii=False, separators=(",", ":")).encode()
            command = [self.binary, "direct-callees", selected, "--root", self.left]
            bounded = subprocess.check_output(command + [
                "--max-result-bytes", str(len(compact)),
            ], timeout=15)
            self.assertEqual(json.loads(bounded), second)
            self.assertLessEqual(len(bounded.rstrip(b"\n")), len(compact))
            rejected = subprocess.check_output(command + [
                "--max-result-bytes", str(len(compact) - 1),
            ], timeout=15)
            self.assertTrue(json.loads(rejected)["budget_truncated"])

    def test_callee_selection_preserves_the_existing_mcp_envelope_limit(self):
        fixture = self.left / "fixture.ts"
        symbol = "fixture.ts::entry#function"
        cap = 1024 * 1024

        def write(padding):
            payload = '"' * 300 + "x" * padding
            fixture.write_text(
                "function helper() { return '" + payload + "'; }\n"
                "function entry() { " + "helper(); " * 12 + "}\n"
                "function decoy() { function helper() { return 'unused'; } return helper(); }\n",
                encoding="utf-8",
            )

        def encode(value):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

        def sizes():
            raw = subprocess.check_output([
                self.binary, "direct-callees", symbol, "--root", self.left,
            ], timeout=15)
            result = json.loads(raw)
            self.assertEqual(len(result["callees"]), 12)
            rich = encode({"content": [{"type": "text", "text": encode(result)}]})
            for row in result["callees"]:
                self.assertEqual(row["status"], "resolved")
                self.assertTrue(row.pop("selection"))
            small = encode({"content": [{"type": "text", "text": encode(result)}]})
            return len(rich.encode()), len(small.encode()), result

        seed = 85600
        write(seed)
        _, size, _ = sizes()
        # One ASCII padding byte appears once in each destination.
        padding = seed + (cap - size) // 12
        write(padding)
        enriched, compact, expected = sizes()
        self.assertLessEqual(compact, cap)
        self.assertGreater(enriched, cap)
        args = {"repo": str(self.left), "symbol_id": symbol, "direction": "callees"}
        with Stdio(self.binary, self.left) as server:
            framed = server.result("get_call_hierarchy", args)
            self.assertLessEqual(len(encode(framed).encode()), cap)
            actual = json.loads(framed["content"][0]["text"])
            self.assertTrue(actual == expected, "The compact reply must keep all exact evidence")
            write(padding + 1)
            with self.assertRaisesRegex(ValueError, "exceeds 1 MiB"):
                server.call("get_call_hierarchy", args)

    @unittest.skipIf(os.name == "nt", "Windows filenames cannot contain colons")
    def test_direct_callee_preserves_evidence_when_its_path_cannot_be_selected(self):
        (self.left / "entry.ts").write_text(
            "import { helper } from './edge::target';\n"
            "function entry() { return helper(); }\n", encoding="utf-8")
        (self.left / "edge::target.ts").write_text(
            "export function helper() { return 1; }\n", encoding="utf-8")
        run = subprocess.check_output([
            self.binary, "direct-callees", "entry.ts::entry#function", "--root", self.left,
        ], timeout=15)
        row, = json.loads(run)["callees"]
        self.assertEqual(row["status"], "resolved")
        self.assertEqual(row["destination"]["path"], "edge::target.ts")
        self.assertEqual(row["destination"]["excerpt"], "function helper() { return 1; }")
        self.assertNotIn("selection", row)

    def test_javascript_shadowing_keeps_exact_callers_and_references_in_linked_worktrees(self):
        target = b"export function chosen() { return 'original'; }\n"
        importer = (b"import { chosen } from './target.js';\n"
                    b"function direct() { chosen(); }\n"
                    b"function parameter(chosen) { chosen(); }\n"
                    b"function destructured({ chosen }) { chosen(); }\n"
                    b"function defaulted(chosen = () => {}) { chosen(); }\n"
                    b"function block() { { const chosen = () => {}; chosen(); } chosen(); }\n")
        for root in (self.left, self.right):
            (root / 'target.js').write_bytes(target)
            (root / 'second.js').write_bytes(target.replace(b'original', b'new sink'))
            (root / 'entry.js').write_bytes(importer)

        def check(server, root, filename, present):
            args = dict(repo=str(root), symbol_id=f'{filename}::chosen#function')
            refs = server.call('find_references', args)['references']
            callers = server.call('get_call_hierarchy', args)['callers']
            self.assertEqual({caller['name'] for caller in callers}, {'direct', 'block'} if present else set())
            self.assertEqual([row['site']['start_line'] for row in refs], [2, 6] if present else [])
            source = (root / 'entry.js').read_bytes()
            for row in refs:
                site = row['site']
                self.assertEqual(site['path'], 'entry.js')
                self.assertEqual(source[site['start_byte']:site['end_byte']], b'chosen')
            for caller in callers:
                site, = caller['call_sites']
                self.assertEqual(site['path'], 'entry.js')
                self.assertEqual(source[site['start_byte']:site['end_byte']], b'chosen()')

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for server, root in ((left, self.left), (right, self.right)):
                check(server, root, 'target.js', True)
                check(server, root, 'second.js', False)
            path = self.right / 'entry.js'
            state = path.stat()
            changed = importer.replace(b'./target.js', b'./second.js')
            self.assertEqual(len(changed), len(importer))
            path.write_bytes(changed)
            os.utime(path, ns=(state.st_atime_ns, state.st_mtime_ns))
            self.assertEqual(path.stat().st_mtime_ns, state.st_mtime_ns)
            check(right, self.right, 'target.js', False)
            check(right, self.right, 'second.js', True)
            check(left, self.left, 'target.js', True)
            check(left, self.left, 'second.js', False)

    def test_direct_callees_shadows_ambiguity_and_limits(self):
        (self.left / "ambiguous.ts").write_text("export function target() {}")
        (self.left / "ambiguous.js").write_text("export function target() {}")
        path = self.left / "ui.ts"
        source = ("import { target } from './ambiguous';\n"
                  "function local() { return 'outer'; }\n"
                  "function selected() {\n"
                  "  local(); target();\n"
                  "  { const local = unknown; local(); }\n"
                  "  { function local() { return 'shadow'; } local(); }\n"
                  "  function nested() { local(); }\n"
                  "}\n")
        path.write_text(source)
        with Stdio(self.binary, self.left) as server:
            args = dict(repo=str(self.left), symbol_id="ui.ts::selected#function", direction="callees")
            result = server.call("get_call_hierarchy", args)
            rows = result["callees"]
            self.assertEqual([row["status"] for row in rows],
                             ["resolved", "unresolved", "unresolved", "resolved"])
            self.assertEqual(rows[0]["destination"]["excerpt"], "function local() { return 'outer'; }")
            self.assertEqual(rows[3]["destination"]["excerpt"], "function local() { return 'shadow'; }")
            self.assertNotEqual(rows[0]["destination"]["start_byte"], rows[3]["destination"]["start_byte"])
            self.assertTrue(rows[1]["reason"])
            self.assertTrue(rows[2]["reason"])
            for invalid in [dict(direction="sideways"), dict(depth=2), dict(depth=True), dict(extra=1)]:
                with self.assertRaises(ValueError):
                    server.call("get_call_hierarchy", args | invalid)
            path.write_text("function selected() {" + "missing();" * 1001 + "}")
            with self.assertRaisesRegex(ValueError, "1000 call sites"):
                server.call("get_call_hierarchy", args)
            path.write_text("function selected() {}")
            self.assertEqual(server.call("get_call_hierarchy", args)["callees"], [])
            # Raw source and inner JSON fit, but the escaped MCP envelope does not.
            path.write_text('function large() { return "' + '\\\\' * 160_000 +
                            '"; } function selected() { large(); }')
            with self.assertRaisesRegex(ValueError, "JSON result exceeds 1 MiB"):
                server.call("get_call_hierarchy", args)
            path.write_text("function selected() {}")
            self.assertEqual(server.call("get_call_hierarchy", args)["callees"], [])

    def test_direct_callees_exact_source_and_checkout_isolation(self):
        # Labels come from fixture bytes, independently of parser coordinates.
        from copy import deepcopy
        prefix = "// café 梨 🍐\r\n".encode()
        selected = (b"function selected() { local(); alias(); imported(); obj.local(); missing(); "
                    b"function nested() { local(); } }")
        local = b"function local() { return 1; }"
        original = b"function remote() { return 'original'; }"
        redirected = b"function remote() { return 'redirected'; }"
        source = (prefix + b"import { remote as imported } from './old';\r\n" + local +
                  b"\r\nconst alias = local;\r\n" + selected +
                  b"\r\nfunction other() { function local() {} local(); }\r\n")
        for root in (self.left, self.right):
            (root / "ui.ts").write_bytes(source)
            (root / "old.ts").write_bytes(prefix + b"export " + original)
            (root / "new.ts").write_bytes(prefix + b"export " + redirected)

        def endpoint(row, root, path, text):
            data = (root / path).read_bytes()
            start = data.index(text)
            self.assertEqual(row, dict(path=path, start_byte=start, end_byte=start + len(text),
                start_line=1 + data[:start].count(b"\n"),
                end_line=1 + data[:start + len(text) - 1].count(b"\n"), excerpt=text.decode()))

        def check(server, root, destination, declaration):
            result = server.call("get_call_hierarchy", dict(repo=str(root),
                symbol_id="ui.ts::selected#function", direction="callees", depth=1))
            cli = json.loads(subprocess.check_output([
                self.binary, "direct-callees", "ui.ts::selected#function",
                "--root", root,
            ], timeout=15))
            self.assertEqual(cli, result)
            self.assertEqual(result["coverage"], "supported_subset")
            endpoint(result["source"], root, "ui.ts", selected)
            rows = result["callees"]
            self.assertEqual(len(rows), 5)
            for row, call, path, text in zip(rows[:3], [b"local()", b"alias()", b"imported()"],
                    ["ui.ts", "ui.ts", destination], [local, local, declaration], strict=True):
                self.assertEqual(row["status"], "resolved")
                # local() appears first in its declaration, so label the call in the selected span.
                data = (root / "ui.ts").read_bytes()
                start = data.index(call, data.index(selected))
                site = row["call_site"]
                self.assertEqual(site["start_byte"], start)
                self.assertEqual(site["end_byte"], start + len(call))
                self.assertEqual(site["excerpt"], call.decode())
                self.assertEqual(site["path"], "ui.ts")
                self.assertEqual(site["start_line"], 1 + data[:start].count(b"\n"))
                self.assertEqual(site["end_line"], site["start_line"])
                endpoint(row["destination"], root, path, text)
            for row in rows[3:]:
                self.assertEqual(row["status"], "unresolved")
                self.assertTrue(row["reason"])
                self.assertNotIn("destination", row)
            return rows

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            rows = check(left, self.left, "old.ts", original)
            wrong = deepcopy(rows[2]["destination"])
            wrong["path"] = "new.ts"
            with self.assertRaises(AssertionError):
                endpoint(wrong, self.left, "old.ts", original)
            print("PASS exact-source oracle rejects disposable wrong destination")
            (self.left / "ui.ts").write_bytes(source.replace(b"'./old'", b"'./new'"))
            check(left, self.left, "new.ts", redirected)
            check(right, self.right, "old.ts", original)
            # Outgoing analysis reads the selected source and its destinations only.
            # Unrelated source may exceed the incoming scan budget.
            unrelated = b"//" + b" " * (512 * 1024 - 2)
            for i in range(34):
                (self.left / f"unrelated-{i:02}.ts").write_bytes(unrelated)
            check(left, self.left, "new.ts", redirected)

    def setUp(self):
        self.binary = Path(sys.argv[1]).resolve()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.left = Path(tmp.name).resolve() / "left"
        self.right = self.left.with_name("right")
        self.left.mkdir()
        git(self.left, "init", "--template=", "-q")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--allow-empty", "-qm", "fixture")
        git(self.left, "worktree", "add", "--detach", str(self.right), "HEAD")

    def test_python_symbol_search(self):
        from copy import deepcopy

        changes = Path(__file__).resolve().parents[2] / 'openspec' / 'changes'
        fixture = changes / 'python-symbol-search' / 'cases.json'
        if not fixture.is_file():
            fixture, = (changes / 'archive').glob('*-python-symbol-search/cases.json')
        labels = json.loads(fixture.read_text(encoding='utf-8'))
        raw = labels['fixture'].encode()
        path = labels['path']
        for root in (self.left, self.right):
            (root / path).write_bytes(raw)
            (root / 'calls.py').write_text('settle_order()\n')
            (root / 'ignored.py').write_bytes(raw)
            (root / '.ignore').write_text('ignored.py\n')

        def cli(root, name='settle_order', known=False, **args):
            command = ([self.binary, 'find-declaration', path, name] if known else
                       [self.binary, 'search', name, '--mode', 'declarations'])
            command += ['--root', str(root)]
            for key, value in args.items():
                command += ['--' + key.replace('_', '-'), str(value)]
            result = subprocess.run(command, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            if 'max_result_bytes' in args:
                self.assertLessEqual(len(result.stdout.rstrip(b'\n')), args['max_result_bytes'])
            return json.loads(result.stdout)

        def oracle(rows, data, expected):
            self.assertEqual(len(rows), len(expected))
            for row, (owner, start, end, first, last) in zip(rows, expected, strict=True):
                self.assertEqual((row['path'], row.get('parent'), row['start_byte'], row['end_byte'],
                                  row['start_line'], row['end_line']),
                                 (path, owner, start, end, first, last))
                self.assertEqual(row['excerpt'].encode(), data[start:end])

        expected = [(owner, item['start_byte'], item['end_byte'], item['start_line'], item['end_line'])
                    for owner, item in labels['labelled_methods'].items()]
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            def check(server, root, data=raw, rows=expected, name='settle_order', known=False, **args):
                direct = cli(root, name, known=known, **args)
                wire = server.result('find_declaration' if known else 'search_code',
                                     (dict(path=path, name=name) if known else
                                      dict(query=name, mode='declarations')) | args)
                value = json.loads(wire['content'][0]['text']) if known else wire['structuredContent']
                self.assertEqual(direct, value)
                self.assertEqual(value['source_coverage'], 'complete')
                self.assertEqual(value['match_count'], len(rows))
                oracle(value['hits'], data, rows)
                for row in value['hits']:
                    opened = server.call('read_source', dict(path=path, start_line=row['start_line'],
                                                             end_line=row['end_line']))
                    self.assertIn(row['excerpt'], opened['excerpt'])
                    direct_opened = json.loads(subprocess.check_output([self.binary, 'read-source', path,
                        str(row['start_line']), str(row['end_line']), '--root', str(root)]))
                    self.assertEqual(opened, direct_opened)
                return value

            for known in (False, True):
                full = check(left, self.left, known=known)
                check(right, self.right, known=known)
                check(left, self.left, rows=[], name='Settle_order', known=known)
                for key in ('parent', 'start_byte'):
                    wrong = deepcopy(full['hits'])
                    wrong[1][key] = 'Alpha' if key == 'parent' else wrong[1][key] + 1
                    with self.assertRaises(AssertionError):
                        oracle(wrong, raw, expected)
                for adapter in ('cli', 'mcp'):
                    for budget in (320,):
                        if adapter == 'cli':
                            bounded = cli(self.left, known=known, max_result_bytes=budget)
                        else:
                            wire = left.result('find_declaration' if known else 'search_code',
                                (dict(path=path, name='settle_order') if known else
                                 dict(query='settle_order', mode='declarations')) | dict(max_result_bytes=budget))
                            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                                               separators=(',', ':')).encode()), budget)
                            bounded = json.loads(wire['content'][0]['text']) if known else wire['structuredContent']
                        self.assertEqual(bounded['match_count'], 2)
                        self.assertTrue(bounded['hits_omitted'])
                        self.assertTrue(bounded['budget_truncated'])
                moved = b'# moved\r\n' + raw
                (self.left / path).write_bytes(moved)
                shifted = [(owner, start + 9, end + 9, first + 1, last + 1)
                           for owner, start, end, first, last in expected]
                check(left, self.left, moved, shifted, known=known)
                renamed = moved.replace(b'def settle_order(self)', b'def finish_order(self)')
                (self.left / path).write_bytes(renamed)
                check(left, self.left, renamed, shifted[:1], known=known)
                beta = shifted[1]
                check(left, self.left, renamed, [(beta[0], beta[1], beta[2], beta[3], beta[4])],
                      name='finish_order', known=known)
                check(right, self.right, known=known)
                (self.left / path).write_bytes(raw)
            print('PASS Python owner/coordinate oracle rejects wrong-owner and shifted-coordinate replay')
            limited = cli(self.left, limit=1)
            self.assertEqual(limited['match_count'], 2)
            self.assertTrue(limited['hits_omitted'])
            self.assertEqual(limited, left.result('search_code', dict(query='settle_order',
                             mode='declarations', limit=1))['structuredContent'])
            # Scope includes decorated/async top-level definitions and direct methods.
            subset = ("# café 梨\r\n@decorate\r\nasync def café():\r\n    pass\r\n"
                      "@decorate\r\nclass Scope:\r\n    @classmethod\r\n"
                      "    async def direct(cls):\r\n        def nested(): pass\r\n"
                      "        return 1\r\n    class Inner:\r\n        def hidden(self): pass\r\n"
                      "if True:\r\n    def conditional(): pass\r\n").encode()
            (self.left / 'scope.PY').write_bytes(subset)
            snippets = {'café': 'async def café():\r\n    pass'.encode(),
                        'Scope': subset[subset.index(b'class Scope:'):subset.index(b'\r\nif True:')],
                        'direct': b'async def direct(cls):\r\n        def nested(): pass\r\n        return 1'}
            for name in ('café', 'Scope', 'direct', 'nested', 'Inner', 'hidden', 'conditional'):
                for known in (False, True):
                    arguments = (dict(path='scope.PY', name=name) if known else
                                 dict(query=name, mode='declarations', include='scope.PY'))
                    wire = left.result('find_declaration' if known else 'search_code', arguments)
                    value = json.loads(wire['content'][0]['text']) if known else wire['structuredContent']
                    command = ([self.binary, 'find-declaration', 'scope.PY', name] if known else
                               [self.binary, 'search', name, '--mode', 'declarations', '--include', 'scope.PY'])
                    direct = json.loads(subprocess.check_output(command + ['--root', str(self.left)]))
                    self.assertEqual(value, direct)
                    self.assertEqual(value['match_count'], int(name in snippets))
                    if name in snippets:
                        row, = value['hits']
                        snippet = snippets[name]
                        start = subset.index(snippet)
                        self.assertEqual((row['start_byte'], row['end_byte']), (start, start + len(snippet)))
                        self.assertEqual(row['excerpt'].encode(), snippet)
                        self.assertEqual(row.get('parent'), 'Scope' if name == 'direct' else None)
            for format in ('compact', 'auto'):
                wire = left.result('search_code', dict(query='settle_order', mode='declarations', format=format))
                oracle(wire['structuredContent']['hits'], raw, expected)
                self.assertEqual(json.loads(wire['content'][0]['text']), wire['structuredContent']['hits'])
            selected = left.result('search_code', dict(query='settle_order', mode='selections'))
            chosen = selected['structuredContent']['hits'][1]
            self.assertEqual(chosen['parent'], 'Beta')
            opened = left.call('read_selected', dict(handle=chosen['handle']))
            self.assertEqual(opened['excerpt'].encode(), raw[111:157])
            (self.left / path).write_bytes(b'# shifted\n' + raw)
            self.assertEqual(left.call('read_selected', dict(handle=chosen['handle']))['status'], 'stale')
            (self.left / path).write_bytes(raw)
            # A literal filename must not be interpreted as a glob.
            (self.left / '[id].py').write_bytes(raw)
            literal = left.call('find_declaration', dict(path='[id].py', name='settle_order'))
            self.assertEqual(literal['match_count'], 2)
            self.assertEqual({r['path'] for r in literal['hits']}, {'[id].py'})
            literal_cli = json.loads(subprocess.check_output([self.binary, 'find-declaration',
                                     '[id].py', 'settle_order', '--root', self.left]))
            self.assertEqual(literal, literal_cli)
            (self.left / '[id].py').unlink()
            for source in (b'def broken(:\n', b'\xff'):
                (self.left / 'broken.py').write_bytes(source)
                for value in (cli(self.left), left.result('search_code', dict(query='settle_order',
                                mode='declarations'))['structuredContent']):
                    self.assertEqual(value['source_coverage'], 'partial')
                    self.assertNotIn('match_count', value)
                    oracle(value['hits'], raw, expected)
                for value in (json.loads(subprocess.check_output([self.binary, 'find-declaration',
                                   'broken.py', 'absent', '--root', self.left])),
                              left.call('find_declaration', dict(path='broken.py', name='absent'))):
                    self.assertEqual(value['status'], 'unresolved')
                    self.assertEqual(value['source_coverage'], 'partial')
                (self.left / 'broken.py').unlink()
            many = b''.join(f'class C{i}:\n    def settle_order(self): pass\n'.encode() for i in range(12))
            (self.left / path).write_bytes(many)
            for value in (cli(self.left, known=True),
                          left.call('find_declaration', dict(path=path, name='settle_order'))):
                self.assertEqual(value['match_count'], 12)
                self.assertEqual(len(value['hits']), 10)
                self.assertTrue(value['hits_omitted'])
            (self.left / path).write_bytes(b'def settle_order():\n    pass\n' + b'    # large\n' * 500)
            for value in (cli(self.left), left.result('search_code', dict(query='settle_order',
                             mode='declarations'))['structuredContent']):
                self.assertEqual(value['source_coverage'], 'partial')
                self.assertTrue(value['hits_omitted'])
            (self.left / path).write_bytes(raw)
            # Lexical search continues to include calls and nested source.
            lexical = json.loads(subprocess.check_output([self.binary, 'search', 'settle_order',
                                                          '--root', self.left, '--limit', '10']))
            self.assertIn('calls.py', [r['path'] for r in lexical['hits']])

    def test_ranked_symbol_search(self):
        changes = Path(__file__).resolve().parents[2] / 'openspec' / 'changes'
        fixture = changes / 'rank-symbol-names/cases.json'
        if not fixture.is_file():
            fixture, = (changes / 'archive').glob('*-rank-symbol-names/cases.json')
        labels = json.loads(fixture.read_text(encoding='utf-8'))
        sources = {path: value['source'].encode() for path, value in labels['sources'].items()}
        expected = labels['expected']
        for root in (self.left, self.right):
            for path, source in sources.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes(source)

        def cli(root, query):
            result = subprocess.run(
                [self.binary, 'search', query, '--mode', 'symbols', '--root', str(root)],
                capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        with Stdio(self.binary, self.left) as server:
            for query in ('invoice exporter', 'InvoiceExporter', 'invoi expo'):
                direct = cli(self.left, query)
                wire = server.result('search_code', dict(query=query, mode='symbols'))['structuredContent']
                self.assertEqual(direct, wire)
                labelled = sorted(expected, key=lambda row: (row['path'], row['start_byte']))
                self.assertEqual([(row['path'], row.get('parent')) for row in wire['hits']],
                                 [(row['path'], row.get('owner')) for row in labelled])
                for row, label in zip(wire['hits'], labelled, strict=True):
                    source = sources[label['path']]
                    self.assertEqual(row['excerpt'].encode(), source[label['start_byte']:label['end_byte']])
                    self.assertEqual((row['start_byte'], row['end_byte'], row['start_line'], row['end_line']),
                                     (label['start_byte'], label['end_byte'], label['start_line'], label['end_line']))
            self.assertEqual([row['path'] for row in cli(self.left, 'createInvoiceExporter')['hits'][:2]],
                             ['accounts/export.ts', 'billing/export.ts'])
            self.assertEqual(cli(self.left, 'create_invoice_exporter')['hits'][0]['path'],
                             'accounting/export.py')
            limited = server.result('search_code', dict(query='invoice exporter', mode='symbols', limit=2))
            self.assertEqual(limited['structuredContent']['match_count'], 3)
            self.assertTrue(limited['structuredContent']['hits_omitted'])
            best = server.result('search_code', dict(query='createInvoiceExporter', mode='symbols', limit=1))
            self.assertEqual([row['path'] for row in best['structuredContent']['hits']],
                             ['accounts/export.ts'])
            (self.left / 'billing/export.ts').write_bytes(
                sources['billing/export.ts'].replace(b'createInvoiceExporter', b'createStatementExporter'))
            self.assertNotIn('billing/export.ts',
                             [row['path'] for row in cli(self.left, 'invoice exporter')['hits']])
            self.assertIn('billing/export.ts',
                          [row['path'] for row in cli(self.right, 'invoice exporter')['hits']])
            (self.left / 'broken.ts').write_bytes(b'function broken(:\n')
            partial = server.result('search_code', dict(query='invoice exporter', mode='symbols'))['structuredContent']
            self.assertEqual(partial['source_coverage'], 'partial')
            self.assertNotIn('match_count', partial)

    def test_ranked_symbols_prefer_whole_words_and_break_ties_by_byte(self):
        first = b'function buildInvoiceExporter() { return "first"; }'
        second = b'function makeInvoiceExporter() { return "second"; }'
        (self.left / 'a-prefix.ts').write_bytes(b'export function InvoicesExporter() {}\n')
        (self.left / 'b-whole.ts').write_bytes(b'// caf\xc3\xa9\r\nexport ' + first + b'\r\n\r\nexport ' + second + b'\r\n')
        (self.left / 'c-reversed.ts').write_bytes(b'export function ExporterInvoice() {}\n')
        query = 'invoice exporter'
        expected = ['b-whole.ts', 'b-whole.ts', 'a-prefix.ts']

        def cli(budget):
            raw = subprocess.check_output([self.binary, 'search', query, '--mode', 'symbols',
                                           '--root', self.left, '--max-result-bytes', str(budget)])
            self.assertLessEqual(len(raw.rstrip(b'\n')), budget)
            return json.loads(raw)

        def mcp(server, budget):
            wire = server.result('search_code', dict(query=query, mode='symbols', max_result_bytes=budget))
            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                                separators=(',', ':')).encode()), budget)
            return wire['structuredContent']

        with Stdio(self.binary, self.left) as server:
            for result in (cli(4000), mcp(server, 4000)):
                self.assertEqual([hit['path'] for hit in result['hits']], expected)
                self.assertEqual([hit['excerpt'].encode() for hit in result['hits'][:2]], [first, second])
                raw = (self.left / 'b-whole.ts').read_bytes()
                self.assertEqual([hit['start_byte'] for hit in result['hits'][:2]],
                                 [raw.index(first), raw.index(second)])
            for result in (cli(320), mcp(server, 320)):
                self.assertTrue(result['budget_truncated'])
                self.assertTrue(result['hits_omitted'])
                self.assertEqual(result['source_coverage'], 'complete')

    def test_checkout_symbol_search(self):
        from copy import deepcopy

        # Independent labels: source bytes and offsets, not parser-derived expectations.
        first = b'function settleOrder() { return "first"; }'
        second = b'function settleOrder() {\r\n  return "second";\r\n}'
        sources = {'[id].ts': ('// café 梨 🍐\r\n'.encode() + b'export ' + first + b'\r\n', first),
                   'z.tsx': (b'// second\r\nexport ' + second + b'\r\n', second)}
        for root in (self.left, self.right):
            for path, (raw, _) in reversed(list(sources.items())):
                (root / path).write_bytes(raw)
            (root / 'call.ts').write_text('settleOrder();\n')
            (root / 'case.ts').write_text('function SettleOrder() {}\n')
            (root / 'ignored.ts').write_text('function settleOrder() {}\n')
            (root / '.ignore').write_text('ignored.ts\n')

        def cli(root, name='settleOrder', **args):
            command = [self.binary, 'search', name, '--mode', 'declarations', '--root', root]
            for key, value in args.items():
                command += ['--' + key.replace('_', '-'), str(value)]
            result = subprocess.run(command, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            if 'max_result_bytes' in args:
                self.assertLessEqual(len(result.stdout.rstrip(b'\n')), args['max_result_bytes'])
            return json.loads(result.stdout)

        def oracle(rows, labels):
            self.assertEqual([r['path'] for r in rows], sorted(labels))
            for row in rows:
                raw, snippet = labels[row['path']]
                start = raw.index(snippet)
                self.assertEqual((row['start_byte'], row['end_byte']), (start, start + len(snippet)))
                self.assertEqual((row['start_line'], row['end_line']),
                                 (1 + raw[:start].count(b'\n'), 1 + raw[:start + len(snippet) - 1].count(b'\n')))
                self.assertEqual(row['excerpt'].encode(), snippet)
                self.assertEqual(raw[row['start_byte']:row['end_byte']], snippet)

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            def check(server, root, labels, name='settleOrder', **args):
                direct = cli(root, name, **args)
                wire = server.result('search_code', dict(query=name, mode='declarations', **args))
                self.assertEqual(direct, wire['structuredContent'])
                self.assertEqual(direct['source_coverage'], 'complete')
                self.assertEqual(direct['match_count'], len(labels))
                oracle(direct['hits'], labels)
                for row in direct['hits']:
                    opened = server.call('read_source', dict(path=row['path'],
                                         start_line=row['start_line'], end_line=row['end_line']))
                    self.assertIn(row['excerpt'], opened['excerpt'])
                return direct

            full = check(left, self.left, sources)
            check(right, self.right, sources)
            check(left, self.left, {'[id].ts': sources['[id].ts']}, include='[[]id].ts')
            check(left, self.left, {}, name='missingName')
            for mutation in ('path', 'start_byte'):
                wrong = deepcopy(full['hits'])
                wrong[0][mutation] = 'z.tsx' if mutation == 'path' else wrong[0][mutation] + 1
                with self.assertRaises(AssertionError):
                    oracle(wrong, sources)
            print('PASS symbol oracle rejects wrong-file and shifted-coordinate replay')
            for adapter in ('cli', 'mcp'):
                def lookup(**args):
                    if adapter == 'cli':
                        return cli(self.left, **args), None
                    wire = left.result('search_code', dict(query='settleOrder', mode='declarations', **args))
                    return wire['structuredContent'], wire
                limited, _ = lookup(limit=1)
                self.assertEqual(limited['match_count'], 2)
                self.assertTrue(limited['hits_omitted'])
                oracle(limited['hits'], {'[id].ts': sources['[id].ts']})
                value, wire = lookup()
                exact = len(json.dumps(wire or value, ensure_ascii=False, separators=(',', ':')).encode())
                self.assertEqual(lookup(max_result_bytes=exact)[0], value)
                for budget in (320, exact - 1):
                    bounded, wire = lookup(max_result_bytes=budget)
                    self.assertTrue(bounded['hits_omitted'])
                    self.assertTrue(bounded['budget_truncated'])
                    self.assertEqual(bounded['match_count'], 2)
                    self.assertEqual(bounded['source_coverage'], 'complete')
                    self.assertLessEqual(len(json.dumps(wire or bounded, ensure_ascii=False,
                                                       separators=(',', ':')).encode()), budget)
                (self.left / 'broken.ts').write_bytes(b'\xff')
                partial, wire = lookup(limit=1, max_result_bytes=320)
                self.assertEqual(partial['source_coverage'], 'partial')
                self.assertNotIn('match_count', partial)
                self.assertTrue(partial['hits_omitted'])
                self.assertLessEqual(len(json.dumps(wire or partial, ensure_ascii=False,
                                                   separators=(',', ':')).encode()), 320)
                (self.left / 'broken.ts').unlink()
            renamed = sources['z.tsx'][0].replace(b'settleOrder', b'finishOrder')
            (self.left / 'z.tsx').write_bytes(renamed)
            check(left, self.left, {'[id].ts': sources['[id].ts']})
            check(left, self.left, {'z.tsx': (renamed, second.replace(b'settleOrder', b'finishOrder'))},
                  name='finishOrder')
            check(right, self.right, sources)
            # Distinct same-name declarations in one file must survive in byte order.
            (self.left / 'same.ts').write_bytes(b'class A { settleOrder() {} }\n'
                                                b'class B { settleOrder() {} }\n')
            same = cli(self.left, include='same.ts')
            wire = left.result('search_code', dict(query='settleOrder', mode='declarations',
                                                   include='same.ts'))
            self.assertEqual(same, wire['structuredContent'])
            self.assertEqual(same['match_count'], 2)
            self.assertEqual([row['start_byte'] for row in same['hits']], [10, 39])
            self.assertEqual([row['excerpt'] for row in same['hits']], ['settleOrder() {}'] * 2)
            # A known but unquotable declaration discloses a source omission.
            (self.left / 'large.ts').write_bytes(b'function settleOrder() { /*' + b'x' * 4096 + b'*/ }')
            for result in (cli(self.left, include='large.ts'),
                           left.result('search_code', dict(query='settleOrder', mode='declarations',
                                                           include='large.ts'))['structuredContent']):
                self.assertEqual(result['hits'], [])
                self.assertTrue(result['hits_omitted'])
                self.assertEqual(result['source_coverage'], 'partial')
                self.assertNotIn('match_count', result)
            (self.left / 'large.ts').unlink()
            # Selection mode retains its frozen payload and current-source handles.
            selected = left.result('search_code', dict(query='settleOrder', mode='selections', limit=1))
            self.assertNotIn('match_count', selected['structuredContent'])
            self.assertNotIn('hits_omitted', selected['structuredContent'])
            row, = selected['structuredContent']['hits']
            opened = left.call('read_selected', dict(handle=row['handle']))
            self.assertEqual(opened['status'], 'current')
            self.assertEqual(opened['excerpt'].encode(), first)
            # The lexical caller still sees a call site; known-file lookup is unchanged.
            lexical = json.loads(subprocess.check_output([self.binary, 'search', 'settleOrder',
                                                          '--root', self.left, '--limit', '10']))
            self.assertIn('call.ts', [row['path'] for row in lexical['hits']])
            self.assertEqual(left.call('find_declaration', dict(path='[id].ts', name='settleOrder'))['status'],
                             'resolved')

    def test_checkout_layout_reports_visible_paths_and_coverage(self):
        changes = Path(__file__).resolve().parents[2] / 'openspec' / 'changes'
        fixture = changes / 'outline-repository-layout' / 'baseline.json'
        if not fixture.is_file():
            fixture, = (changes / 'archive').glob('*-outline-repository-layout/baseline.json')
        labels = json.loads(fixture.read_text(encoding='utf-8'))
        for root in (self.left, self.right):
            for name, contents in labels['sources'].items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(contents.encode())
        old, new = labels['linked_edit']['rename']
        (self.right / old).rename(self.right / new)
        (self.left / 'escape').symlink_to(self.right / new, target_is_directory=True)

        def cli(root, path='.', view='layout', limit=None, budget=None):
            command = [self.binary, 'outline-directory', path, '--root', root]
            if view is not None:
                command += ['--view', view]
            if limit is not None:
                command += ['--limit', str(limit)]
            if budget is not None:
                command += ['--max-result-bytes', str(budget)]
            raw = subprocess.check_output(command, timeout=15)
            if budget is not None:
                self.assertLessEqual(len(raw.rstrip(b'\n')), budget)
            return json.loads(raw)

        args = dict(path='.', view='layout')
        expected = labels['expected_layout']['.']
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for path, rows in labels['expected_layout'].items():
                layout = cli(self.left, path)
                self.assertEqual(layout, left.call('outline_directory', dict(args, path=path)))
                self.assertEqual(layout['entries'], rows)
                self.assertEqual(layout['entry_count'], len(rows))
                self.assertEqual(layout['source_coverage'], 'complete')
            # Keep the frozen layout and existing declaration rows exact. The
            # Rust source already in that snapshot now adds one labelled row.
            self.assertEqual(labels['sources']['crates/worker/src/lib.rs'], 'pub fn deliver() {}\n')
            rust_row = dict(path='crates/worker/src/lib.rs', name='deliver', kind='function',
                            parent=None, start_line=1, end_line=1, start_byte=0, end_byte=19)
            cli_declarations = labels['cli'] | dict(
                entries=[rust_row, *labels['cli']['entries']], entry_count=3)
            mcp_declarations = labels['mcp'] | dict(
                entries=[rust_row, *labels['mcp']['entries']], entry_count=3)
            self.assertEqual(cli(self.left, view=None), cli_declarations)
            self.assertEqual(left.call('outline_directory', dict(path='.')), mcp_declarations)
            for path in ('escape', 'vendor'):
                rejected = cli(self.left, path)
                self.assertEqual(rejected['status'], 'unavailable')
                self.assertEqual(rejected, left.call('outline_directory', dict(args, path=path)))
            self.assertEqual(right.call('outline_directory', dict(args, path=old))['status'], 'unavailable')
            renamed = sorted([row | {'path': new} if row['path'] == old else row for row in expected],
                             key=lambda row: row['path'])
            self.assertEqual(cli(self.right)['entries'], renamed)
            self.assertEqual(right.call('outline_directory', args)['entries'], renamed)

            limited = cli(self.left, limit=2)
            self.assertEqual(limited, left.call('outline_directory', dict(args, limit=2)))
            self.assertEqual(limited['entries'], expected[:2])
            self.assertEqual(limited['entry_count'], len(expected))
            self.assertEqual(limited['source_coverage'], 'complete')
            self.assertTrue(limited['entries_omitted'])
            for view in (7, None, 'unknown'):
                with self.assertRaises(ValueError):
                    left.call('outline_directory', dict(args, view=view))

            blocked = self.left / old / 'blocked'
            blocked.mkdir()
            (blocked / 'source.rs').write_text('pub fn hidden() {}')
            blocked.chmod(0)
            try:
                if not os.access(blocked, os.R_OK | os.X_OK):
                    partial = cli(self.left, old)
                    self.assertEqual(partial, left.call('outline_directory', dict(args, path=old)))
                    self.assertEqual(partial['source_coverage'], 'partial')
                    self.assertNotIn('entry_count', partial)
                    self.assertFalse(partial['entries_omitted'])
                    self.assertEqual(partial['entries'], [{'path': old + '/worker', 'kind': 'directory'}])
            finally:
                blocked.chmod(0o700)

    def test_module_importers_resolve_current_destination_and_quote_exact_specifier(self):
        changes = Path(__file__).resolve().parents[2] / 'openspec' / 'changes'
        fixture = changes / 'find-verified-module-importers' / 'baseline.json'
        if not fixture.is_file():
            fixture, = (changes / 'archive').glob('*-find-verified-module-importers/baseline.json')
        labels = json.loads(fixture.read_text(encoding='utf-8'))
        edit = labels['linked_edit']
        for root in (self.left, self.right):
            for name, text in labels['sources'].items():
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(text.encode())
            (root / '.gitignore').write_text('clients/ignored.ts\n')
            (root / 'clients/ignored.ts').write_text(labels['sources'][edit['path']])
            (root / 'clients/comment.ts').write_text('// import { tax } from "../billing/pricing";\n')
            (root / 'clients/side-effect.ts').write_text("import './unrelated.ts';\n")
            (root / 'clients/unrelated.ts').write_text('export const unrelated = true;\n')
        (self.right / edit['path']).write_text(labels['sources'][edit['path']].replace(edit['before'], edit['after']))
        (self.left / 'clients/escape.ts').symlink_to(self.right / 'clients/checkout.ts')
        target = labels['target']
        expected = labels['expected_original_edges']

        def cli(root, budget=None):
            command = [self.binary, 'find-module-importers', target, '--root', root]
            if budget is not None:
                command += ['--max-result-bytes', str(budget)]
            raw = subprocess.check_output(command, timeout=15)
            if budget is not None:
                self.assertLessEqual(len(raw.rstrip(b'\n')), budget)
            return json.loads(raw)

        args = dict(path=target)
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            for root, server, paths in ((self.left, left, list(expected)),
                                        (self.right, right, labels['expected_after_retarget']),
                                        (self.left, left, list(expected))):
                value = cli(root)
                self.assertEqual(value, server.call('find_module_importers', args))
                self.assertEqual(value['status'], 'resolved')
                self.assertEqual(value['coverage'], 'supported_subset')
                self.assertEqual(value['importer_count'], len(paths))
                sites = [row['specifier'] for row in value['importers']]
                self.assertEqual([site['path'] for site in sites], paths)
                for site in sites:
                    self.assertEqual({key: site[key] for key in expected[site['path']]},
                                     expected[site['path']])
                    raw = (root / site['path']).read_bytes()
                    self.assertEqual(raw[site['start_byte']:site['end_byte']], site['excerpt'].encode())
                    self.assertEqual(site['start_line'], 1)

            (self.left / 'clients/default-only.ts').write_text('import item from "../billing/pricing";')
            unsupported = left.call('find_module_importers', args)
            self.assertEqual(unsupported['coverage'], 'partial')
            self.assertIn('clients/default-only.ts', unsupported['unresolved_import_files'])
            (self.left / 'billing/pricing.tsx').write_text(labels['sources'][target])
            ambiguous = cli(self.left)
            self.assertEqual(ambiguous, left.call('find_module_importers', args))
            self.assertEqual(ambiguous['coverage'], 'partial')
            self.assertEqual(ambiguous['importers'], [])
            self.assertTrue(set(expected) <= set(ambiguous['unresolved_import_files']))

            bounded = right.result('find_module_importers', dict(args, max_result_bytes=320))
            size = len(json.dumps(bounded, ensure_ascii=False, separators=(',', ':')).encode())
            self.assertLessEqual(size, 320)
            bounded_value = json.loads(bounded['content'][0]['text'])
            self.assertTrue(bounded_value['budget_truncated'])
            self.assertEqual(bounded_value['coverage'], 'partial')
            cli_bounded = cli(self.right, budget=320)
            self.assertTrue(cli_bounded['budget_truncated'])
            self.assertEqual(cli_bounded['coverage'], 'partial')
            for budget in (False, 319, 4294967296):
                with self.assertRaises(ValueError):
                    right.call('find_module_importers', dict(args, max_result_bytes=budget))
            with self.assertRaises(ValueError):
                right.call('find_module_importers', dict(path='../billing/pricing.ts'))

    def test_module_importers_follow_verified_workspace_export(self):
        changes = Path(__file__).resolve().parents[2] / 'openspec' / 'changes'
        fixture, = (changes / 'archive').glob('*-verify-local-workspace-package-export/baseline.json')
        labels = json.loads(fixture.read_text(encoding='utf-8'))
        package = '@astrograph-fixture/quote'
        manifest = 'packages/quote/package.json'
        specifier = "'@astrograph-fixture/quote/pricing'"
        original_target = labels['observations']['original']['expected_path']
        edited_target = labels['observations']['edited']['expected_path']
        for root in (self.left, self.right):
            for name, source in labels['sources'].items():
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(source.encode())
            link = root / 'node_modules' / package
            link.parent.mkdir(parents=True)
            link.symlink_to(root / 'packages/quote', target_is_directory=True)
            (root / 'unused.js').write_text(f'import {{ calculateQuote as unused }} from {specifier};\n')

        def lookup(root, server, target, budget=16000):
            cli = subprocess.check_output(
                [self.binary, 'find-module-importers', target, '--root', root,
                 '--max-result-bytes', str(budget)], timeout=15)
            wire = server.result('find_module_importers', dict(path=target, max_result_bytes=budget))
            self.assertLessEqual(len(cli.rstrip(b'\n')), budget)
            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                                separators=(',', ':')).encode()), budget)
            result = json.loads(cli)
            mcp = json.loads(wire['content'][0]['text'])
            if budget == 16000:
                self.assertEqual(result, mcp)
            return result, mcp

        def check(root, server, target, expected_paths):
            result, _ = lookup(root, server, target)
            package_rows = [row for row in result['importers'] if 'package_export' in row]
            self.assertEqual([row['specifier']['path'] for row in package_rows], expected_paths)
            for row in package_rows:
                self.assertEqual(row['specifier']['excerpt'], specifier)
                export = row['package_export']
                self.assertEqual(export['path'], manifest)
                self.assertEqual(json.loads(export['excerpt'])['exports']['./pricing'],
                                 './src/' + Path(target).name)
                for endpoint in (row['specifier'], export):
                    source = (root / endpoint['path']).read_bytes()
                    first, last = endpoint['start_byte'], endpoint['end_byte']
                    self.assertEqual(source[first:last], endpoint['excerpt'].encode())
                    self.assertEqual(endpoint['start_line'], 1 + source[:first].count(b'\n'))
                    self.assertEqual(endpoint['end_line'], 1 + source[:last - 1].count(b'\n'))
            return result

        users = ['entry.js', 'unused.js']
        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            original = check(self.left, left, original_target, users)['importers']
            check(self.right, right, original_target, users)
            for bounded in lookup(self.left, left, original_target, budget=768):
                self.assertTrue(bounded['importers_omitted'])
                self.assertEqual(bounded['importers'], original[:len(bounded['importers'])])
            (self.right / manifest).write_bytes(labels['retargeted_manifest'].encode())
            check(self.right, right, edited_target, users)
            check(self.right, right, original_target, [])
            check(self.left, left, original_target, users)
            (self.right / 'node_modules' / package).unlink()
            absent = check(self.right, right, edited_target, [])
            self.assertEqual(absent['importers'], [])
            self.assertEqual(absent['coverage'], 'partial')

            link = self.right / 'node_modules' / package
            link.symlink_to(self.right / 'packages/quote', target_is_directory=True)
            (self.right / manifest).write_bytes(labels['retargeted_manifest'].replace(
                './src/retargeted.js', './src/missing.js').encode())
            unresolved = check(self.right, right, edited_target, [])
            self.assertEqual(unresolved['importers'], [])
            self.assertEqual(unresolved['coverage'], 'partial')

    def test_references_follow_verified_workspace_export(self):
        changes = Path(__file__).resolve().parents[2] / 'openspec' / 'changes'
        fixture, = (changes / 'archive').glob('*-verify-local-workspace-package-export/baseline.json')
        labels = json.loads(fixture.read_text(encoding='utf-8'))
        package = '@astrograph-fixture/quote'
        manifest = 'packages/quote/package.json'
        original_target = labels['observations']['original']['expected_path']
        edited_target = labels['observations']['edited']['expected_path']
        package_manifest = labels['sources']['packages/quote/package.json']
        workspace_manifest = labels['sources']['package.json']
        package_source = labels['sources']['packages/quote/src/base.js']
        retargeted_source = package_source.replace("source: 'base'", "source: 'retargeted'")
        entry = ("import { calculateQuote as quote } from '@astrograph-fixture/quote/pricing';\n"
                 "export function submit() { return quote(2.5); }\n"
                 "export function register(addHandler) { addHandler(quote); }\n"
                 "const value = quote;\n"
                 "function shadow(quote) { quote(); }\n")
        unused = "import { calculateQuote as unused } from '@astrograph-fixture/quote/pricing';\n"
        for root in (self.left, self.right):
            for path, source in {
                'package.json': workspace_manifest,
                manifest: package_manifest,
                original_target: package_source,
                edited_target: retargeted_source,
                'entry.js': entry,
                'unused.js': unused,
            }.items():
                path = root / path
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding='utf-8')
            (root / '00-unrelated.js').write_text(''.join(
                f"import {{ value as dep{i} }} from '@irrelevant/package{i}/value';\n"
                for i in range(65)))
            link = root / 'node_modules' / package
            link.parent.mkdir(parents=True)
            link.symlink_to(root / 'packages/quote', target_is_directory=True)

        def exact(endpoint, root):
            raw = (root / endpoint['path']).read_bytes()
            first, last = endpoint['start_byte'], endpoint['end_byte']
            self.assertEqual(raw[first:last], endpoint['excerpt'].encode())
            self.assertEqual(endpoint['start_line'], 1 + raw[:first].count(b'\n'))
            self.assertEqual(endpoint['end_line'], 1 + raw[:last - 1].count(b'\n'))

        def lookup(root, server, target):
            args = dict(repo=str(root), symbol_id=f'{target}::calculateQuote#function')
            cli = json.loads(subprocess.check_output([
                self.binary, 'find-references', target, 'calculateQuote', '--root', str(root)],
                timeout=15))
            mcp = server.call('find_references', args)
            self.assertEqual(cli, mcp)
            for row in cli['references']:
                exact(row['site'], root)
                exact(row['import'], root)
                exact(row['package_export'], root)
            return cli

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            original = lookup(self.left, left, original_target)
            self.assertEqual(original['reference_count'], 3)
            self.assertEqual([row['site']['path'] for row in original['references']],
                             ['entry.js', 'entry.js', 'entry.js'])
            self.assertEqual([row['site']['start_line'] for row in original['references']], [2, 3, 4])
            self.assertEqual(lookup(self.right, right, original_target), original)

            (self.right / manifest).write_text(labels['retargeted_manifest'], encoding='utf-8')
            retargeted = lookup(self.right, right, edited_target)
            self.assertEqual([row['site']['start_line'] for row in retargeted['references']], [2, 3, 4])
            bounded = right.result('find_references', dict(
                repo=str(self.right),
                symbol_id=f'{edited_target}::calculateQuote#function',
                max_result_bytes=768))
            value = json.loads(bounded['content'][0]['text'])
            self.assertLessEqual(len(json.dumps(bounded, ensure_ascii=False,
                                                 separators=(',', ':')).encode()), 768)
            self.assertTrue(value['budget_truncated'])
            self.assertEqual(value['references'], retargeted['references'][:len(value['references'])])
            self.assertEqual(lookup(self.right, right, original_target)['references'], [])
            self.assertEqual(lookup(self.left, left, original_target), original)

            (self.right / 'node_modules' / package).unlink()
            absent = lookup(self.right, right, edited_target)
            self.assertEqual(absent['references'], [])
            self.assertEqual(absent['coverage'], 'partial')

    def test_exact_declaration_navigation(self):
        declaration = b"function load() {\r\n  return 'route';\r\n}"
        original = "// café 梨 🍐\r\n".encode() + b"export " + declaration + b"\r\n"
        for root in (self.left, self.right):
            (root / "[id].ts").write_bytes(original)
            (root / "i.ts").write_text("function load() { return 'wrong file'; }\n")
            (root / "mention.ts").write_text("// load is only mentioned\n")
            (root / "unrelated.ts").write_text("function (")

        def cli(root, path, name, budget=None):
            args = [self.binary, "find-declaration", path, name, "--root", root]
            if budget is not None:
                args += ["--max-result-bytes", str(budget)]
            raw = subprocess.check_output(args, timeout=15)
            if budget is not None:
                self.assertLessEqual(len(raw.rstrip(b"\n")), budget)
            return json.loads(raw)

        def check(root, server, name, data, text):
            actual = cli(root, "[id].ts", name)
            self.assertEqual(actual, server.call("find_declaration", dict(path="[id].ts", name=name)))
            start = data.index(text)
            expected = dict(path="[id].ts", start_byte=start, end_byte=start + len(text),
                            start_line=data[:start].count(b"\n") + 1,
                            end_line=data[:start + len(text)].count(b"\n") + 1,
                            excerpt=text.decode())
            self.assertEqual(actual["status"], "resolved")
            self.assertEqual(actual["source_coverage"], "complete")
            self.assertEqual(actual["match_count"], 1)
            self.assertEqual(actual["hits"], [expected])
            hit = actual["hits"][0]
            self.assertEqual((root / hit["path"]).read_bytes()[hit["start_byte"]:hit["end_byte"]], text)
            return actual

        with Stdio(self.binary, self.left) as left, Stdio(self.binary, self.right) as right:
            before = check(self.left, left, "load", original, declaration)
            check(self.right, right, "load", original, declaration)
            moved = b"// inserted\r\n" + original
            (self.left / "[id].ts").write_bytes(moved)
            shifted = check(self.left, left, "load", moved, declaration)
            self.assertNotEqual(before["hits"], shifted["hits"])
            renamed = moved.replace(b"load", b"fetchRoute")
            (self.left / "[id].ts").write_bytes(renamed)
            check(self.left, left, "fetchRoute", renamed, declaration.replace(b"load", b"fetchRoute"))
            check(self.right, right, "load", original, declaration)
            right_missing = right.call("find_declaration", dict(path="[id].ts", name="fetchRoute"))
            self.assertEqual(right_missing, cli(self.right, "[id].ts", "fetchRoute"))
            self.assertEqual(right_missing["status"], "missing")
            for path, name in (("[id].ts", "load"), ("mention.ts", "load"), ("i.ts", "Load")):
                missing = left.call("find_declaration", dict(path=path, name=name))
                self.assertEqual(missing, cli(self.left, path, name))
                self.assertEqual(missing, dict(status="missing", source_coverage="complete", match_count=0, hits=[]))
            ambiguous_source = b"function load() {}\nfunction nested() { function load() {} }\n"
            (self.left / "many.ts").write_bytes(ambiguous_source)
            multiple = left.call("find_declaration", dict(path="many.ts", name="load"))
            self.assertEqual(multiple, cli(self.left, "many.ts", "load"))
            self.assertEqual(multiple["status"], "ambiguous")
            self.assertEqual(multiple["match_count"], 2)
            self.assertEqual([h["start_byte"] for h in multiple["hits"]], [0, 39])
            for hit in multiple["hits"]:
                self.assertEqual(ambiguous_source[hit["start_byte"]:hit["end_byte"]], hit["excerpt"].encode())
            tight = left.call("find_declaration", dict(path="many.ts", name="load", max_result_bytes=320))
            self.assertEqual(tight["status"], "ambiguous")
            self.assertEqual(tight["match_count"], 2)
            self.assertTrue(tight["budget_truncated"])
            (self.left / "broken.ts").write_text("function (")
            (self.left / "invalid.ts").write_bytes(b"\xff")
            (self.left / "other.py").write_text("load = 1\n")
            # Python is now supported; assignment-only files prove a subset miss.
            missing_python = left.call("find_declaration", dict(path="other.py", name="load"))
            self.assertEqual(missing_python, cli(self.left, "other.py", "load"))
            self.assertEqual(missing_python, dict(status="missing", source_coverage="complete", match_count=0, hits=[]))
            (self.left / "other.go").write_text("fn load() {}\n")
            (self.left / "ignored.ts").write_bytes(original)
            (self.left / ".ignore").write_text("ignored.ts\n")
            (self.left / "link.ts").symlink_to(self.right / "[id].ts")
            for path in ("broken.ts", "invalid.ts", "other.go", "ignored.ts", "link.ts", "absent.ts",
                         "../right/[id].ts", str(self.right / "[id].ts")):
                value = left.call("find_declaration", dict(path=path, name="load"))
                self.assertEqual(value, cli(self.left, path, "load"))
                self.assertEqual(value["status"], "unresolved", path)
                self.assertEqual(value["source_coverage"], "partial")
                self.assertNotIn("match_count", value)
                self.assertEqual(value["hits"], [])
                self.assertNotIn("excerpt", json.dumps(value))
            # A parse error must remain unresolved even when the name is absent.
            self.assertEqual(left.call("find_declaration", dict(path="broken.ts", name="absent"))["status"], "unresolved")
            (self.left / "large.ts").write_text('function load() { return "' + '🍐\\"' * 100 + '"; }')
            full = cli(self.left, "large.ts", "load")
            self.assertEqual(full["status"], "resolved")
            exact = len(json.dumps(full, ensure_ascii=False, separators=(",", ":")).encode())
            self.assertEqual(cli(self.left, "large.ts", "load", exact), full)
            for budget in (320, exact - 1):
                bounded = cli(self.left, "large.ts", "load", budget)
                self.assertTrue(bounded["budget_truncated"])
                wire = left.result("find_declaration", dict(path="large.ts", name="load", max_result_bytes=budget))
                self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False, separators=(",", ":")).encode()), budget)
                self.assertTrue(json.loads(wire["content"][0]["text"])["budget_truncated"])
            full_wire = left.result("find_declaration", dict(path="large.ts", name="load"))
            exact_wire = len(json.dumps(full_wire, ensure_ascii=False, separators=(",", ":")).encode())
            self.assertEqual(left.result("find_declaration", dict(
                path="large.ts", name="load", max_result_bytes=exact_wire)), full_wire)
            shorter = left.result("find_declaration", dict(
                path="large.ts", name="load", max_result_bytes=exact_wire - 1))
            self.assertTrue(json.loads(shorter["content"][0]["text"])["budget_truncated"])
            self.assertLessEqual(len(json.dumps(shorter, ensure_ascii=False, separators=(",", ":")).encode()),
                                 exact_wire - 1)

    def test_prepared_method_rediscovery(self):
        # Paired Parcel inputs. Byte offsets include UTF-8 and CRLF.
        fixtures = {
            'Parcel.ts': (
                '// åbning 🚲\n'
                'class Envelope {\n'
                '  MeasureParcel(): string {\n'
                '    return "blå";\n'
                '  }\n'
                '}\n'
                'class Crate {\n'
                '  MeasureParcel(): string {\n'
                '    return "gul";\n'
                '  }\n'
                '}\n'
            ),
            'Parcel.cs': (
                '// vægt 📦\n'
                'class Satchel {\n'
                '    public string MeasureParcel() {\n'
                '        return "rød";\n'
                '    }\n'
                '}\n'
                'class Pallet {\n'
                '    public string MeasureParcel() {\n'
                '        return "grøn";\n'
                '    }\n'
                '}\n'
            ),
            'parcel.rs': (
                '// rute 🚲\n'
                'struct Bundle;\n'
                'impl Bundle {\n'
                '    fn capacity(&self) -> u8 { 4 }\n'
                '}\n'
                'fn load() { fn local() {} }\n'
            ),
            'parcel.zig': (
                '// fragt 📦\n'
                'const Tray = struct {\n'
                '    fn capacity() u8 { return 7; }\n'
                '};\n'
                'fn load() void {}\n'
                'test "excluded" {}\n'
            ),
        }
        sources = {name: text.replace('\n', '\r\n').encode() for name, text in fixtures.items()}
        original = sources['Parcel.ts']
        edited = original.replace('blå'.encode(), 'grå'.encode())
        expected_original = 'MeasureParcel(): string {\r\n    return "blå";\r\n  }'.encode()
        expected_edited = 'MeasureParcel(): string {\r\n    return "grå";\r\n  }'.encode()
        self.assertEqual(original[37:87], expected_original)
        self.assertEqual(edited[37:87], expected_edited)
        cache = self.left.with_name('method-cache')
        env = dict(os.environ, ASTROGRAPH_NO_CACHE='0', ASTROGRAPH_CACHE_DIR=str(cache))
        for root in (self.left, self.right):
            for name, source in sources.items():
                (root / name).write_bytes(source)
            result = subprocess.check_output([self.binary, 'prepare-index', '--root', root], env=env, timeout=15)
            self.assertEqual(json.loads(result)['status'], 'complete')

        def discovery(server):
            return server.result('search_code', {'query': 'MeasureParcel', 'mode': 'selections',
                                                 'limit': 5})['structuredContent']

        def chosen(rows):
            matches = [row for row in rows if row['path'] == 'Parcel.ts' and row['start_line'] == 3]
            self.assertEqual(len(matches), 1)
            return matches[0]

        def declarations(root):
            return json.loads(subprocess.check_output([
                self.binary, 'search', 'MeasureParcel', '--mode', 'declarations', '--limit', '5',
                '--root', root], env=env, timeout=15))

        def check(root, server, excerpt):
            direct = declarations(root)
            selections = discovery(server)
            self.assertEqual(direct['source_coverage'], 'complete')
            self.assertEqual(selections['source_coverage'], 'complete')
            expected = dict(path='Parcel.ts', start_byte=37, end_byte=87,
                            start_line=3, end_line=5, excerpt=excerpt.decode())
            self.assertEqual(chosen(direct['hits']), expected)
            selected = chosen(selections['hits'])
            self.assertEqual((selected['start_byte'], selected['end_byte'], selected['end_line']), (37, 87, 5))
            self.assertEqual(server.call('read_selected', {'handle': selected['handle']}),
                             dict(status='current', **expected))
            self.assertEqual((root / 'Parcel.ts').read_bytes()[37:87], excerpt)
            return selected

        with Stdio(self.binary, self.left, env=env) as left, Stdio(self.binary, self.right, env=env) as right:
            selection = check(self.left, left, expected_original)
            check(self.right, right, expected_original)
            path = self.left / 'Parcel.ts'
            before = path.stat()
            path.write_bytes(edited)
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertEqual((path.stat().st_size, path.stat().st_mtime_ns),
                             (before.st_size, before.st_mtime_ns))
            stale = left.call('read_selected', {'handle': selection['handle']})
            self.assertEqual(stale['status'], 'stale')
            self.assertNotIn('excerpt', stale)
            check(self.left, left, expected_edited)
            check(self.right, right, expected_original)

        with Stdio(self.binary, self.left, env=env) as left, Stdio(self.binary, self.right, env=env) as right:
            check(self.left, left, expected_edited)
            check(self.right, right, expected_original)
            path.write_bytes(edited + b'class Broken {\r\n')
            self.assertEqual(declarations(self.left)['source_coverage'], 'partial')
            self.assertEqual(discovery(left)['source_coverage'], 'partial')
            check(self.right, right, expected_original)

    def test_prepared_named_lookup_observes_same_size_edits(self):
        original = '// café\r\nexport function load() { return "pear"; }\r\n'.encode()
        edited = original.replace(b'pear', b'plum')
        cache = self.left.with_name('lookup-cache')
        env = dict(os.environ, ASTROGRAPH_NO_CACHE='0', ASTROGRAPH_CACHE_DIR=str(cache))
        for root in (self.left, self.right):
            (root / 'prepared.ts').write_bytes(original)
            prepared = subprocess.run([self.binary, 'prepare-index', '--root', root], env=env,
                                      check=True, capture_output=True, timeout=15)
            self.assertEqual(json.loads(prepared.stdout)['status'], 'complete')

        def lookup(root, server, source):
            args = ['find-declaration', 'prepared.ts', 'load', '--root', root]
            cli = json.loads(subprocess.check_output([self.binary, *args], env=env, timeout=15))
            self.assertEqual(cli, server.call('find_declaration', {'path': 'prepared.ts', 'name': 'load'}))
            hit, = cli['hits']
            excerpt = b'function load() { return "' + (b'pear' if source == original else b'plum') + b'"; }'
            start = source.index(excerpt)
            self.assertEqual(hit, dict(path='prepared.ts', start_byte=start, end_byte=start + len(excerpt),
                                       start_line=2, end_line=2, excerpt=excerpt.decode()))

        with Stdio(self.binary, self.left, env=env) as left, Stdio(self.binary, self.right, env=env) as right:
            discovery = left.result('search_code', {'query': 'load', 'mode': 'declarations'})['structuredContent']
            self.assertEqual([hit['path'] for hit in discovery['hits']], ['prepared.ts'])
            selection = left.result('search_code', {'query': 'load', 'mode': 'selections'})['structuredContent']['hits'][0]
            lookup(self.left, left, original)
            lookup(self.right, right, original)
            path = self.left / 'prepared.ts'
            before = path.stat()
            path.write_bytes(edited)
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
            stale = left.call('read_selected', {'handle': selection['handle']})
            self.assertEqual(stale['status'], 'stale')
            self.assertNotIn('excerpt', stale)
            lookup(self.left, left, edited)
            lookup(self.right, right, original)

    def test_javascript_declaration_discovery(self):
        source = b"// caf\xc3\xa9\nexport function renderPreview(flags) {\n  return flags.preview;\n}\n"
        for root in (self.left, self.right):
            (root / "preview.js").write_bytes(source)
            (root / "caller.ts").write_text("renderPreview({ preview: true });\n")

        def cli(root, name, mode="declarations"):
            return json.loads(subprocess.check_output([
                self.binary, "search", name, "--mode", mode, "--root", root,
            ], timeout=15))

        with Stdio(self.binary, self.left) as server:
            exact = cli(self.left, "renderPreview")
            wire = server.result("search_code", {
                "query": "renderPreview", "mode": "declarations",
            })["structuredContent"]
            self.assertEqual(exact, wire)
            self.assertEqual(exact["match_count"], 1)
            hit, = exact["hits"]
            self.assertEqual(hit["path"], "preview.js")
            self.assertEqual(source[hit["start_byte"]:hit["end_byte"]],
                             hit["excerpt"].encode())
            ranked = cli(self.left, "preview", mode="symbols")
            self.assertEqual([row["path"] for row in ranked["hits"]], ["preview.js"])
            lookup = json.loads(subprocess.check_output([
                self.binary, "find-declaration", "preview.js", "renderPreview",
                "--root", self.left,
            ], timeout=15))
            self.assertEqual(lookup["status"], "resolved")
            self.assertEqual(lookup["hits"], [hit])
            mcp_lookup = server.call("find_declaration", {
                "path": "preview.js", "name": "renderPreview",
            })
            self.assertEqual(mcp_lookup, lookup)

            selected = server.result("search_code", {
                "query": "renderPreview", "mode": "selections", "limit": 1,
            })["structuredContent"]["hits"][0]
            self.assertEqual(server.call("read_selected", {"handle": selected["handle"]})["status"],
                             "current")
            (self.left / "decoy.js").write_text("function renderPreview() { return false; }\n")
            (self.left / "preview.js").rename(self.left / "moved.js")
            moved = (self.left / "moved.js").read_bytes().replace(b"renderPreview", b"renderWorkspacePreview")
            (self.left / "moved.js").write_bytes(moved)
            self.assertEqual(server.call("read_selected", {"handle": selected["handle"]})["status"],
                             "stale")
            old = server.result("search_code", {
                "query": "renderPreview", "mode": "declarations",
            })["structuredContent"]
            self.assertEqual([row["path"] for row in old["hits"]], ["decoy.js"])
            fresh = server.call("find_declaration", {
                "path": "moved.js", "name": "renderWorkspacePreview",
            })
            self.assertEqual(fresh["status"], "resolved")
            self.assertEqual(fresh["hits"][0]["excerpt"].encode(),
                             moved[fresh["hits"][0]["start_byte"]:fresh["hits"][0]["end_byte"]])

        self.assertEqual(cli(self.right, "renderPreview")["hits"][0]["path"], "preview.js")

    def test_javascript_index_uses_grammar_specific_cache_records(self):
        root = self.left / "grammar-cache"
        root.mkdir()
        identical = b"interface Config {}\n"
        (root / "same.js").write_bytes(identical)
        (root / "same.ts").write_bytes(identical)
        cache = self.left.with_name("javascript-grammar-cache")
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache),
                   ASTROGRAPH_INDEX_STATS="1")
        prepared = subprocess.run([self.binary, "prepare-index", "--root", root],
                                  capture_output=True, text=True, check=True, env=env, timeout=15)
        value = json.loads(prepared.stdout)
        self.assertEqual((value["written"], value["unprepared"]), (1, 1))
        with closing(sqlite3.connect(cache / "declarations-v1.sqlite3")) as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM declarations").fetchone(), (1,))
        result = subprocess.run([self.binary, "search", "Config", "--mode", "declarations",
                                 "--root", root], capture_output=True, text=True, check=True, env=env)
        self.assertIn("parsed=1 reused=1", result.stderr)
        hits = json.loads(result.stdout)["hits"]
        self.assertEqual([hit["path"] for hit in hits], ["same.ts"])

        roots = {}
        for suffix, extension in (("js", "js"), ("ts", "ts")):
            path = self.left / f"grammar-cache-{suffix}"
            path.mkdir()
            (path / f"same.{extension}").write_bytes(identical)
            roots[suffix] = path
        for order in (("js", "ts"), ("ts", "js")):
            ordered_cache = self.left.with_name("grammar-order-" + "-".join(order))
            for suffix in order:
                prepared = subprocess.run(
                    [self.binary, "prepare-index", "--root", roots[suffix]],
                    capture_output=True, text=True, check=True,
                    env=dict(env, ASTROGRAPH_CACHE_DIR=str(ordered_cache)), timeout=15)
                value = json.loads(prepared.stdout)
                expected = (0, 1) if suffix == "js" else (1, 0)
                self.assertEqual((value["written"], value["unprepared"]), expected)
            with closing(sqlite3.connect(ordered_cache / "declarations-v1.sqlite3")) as connection:
                self.assertEqual(connection.execute("SELECT count(*) FROM declarations").fetchone(), (1,))

    def test_filtered_partial_search_never_claims_absence(self):
        large = self.left / "large.cs"
        large.write_text("class Catalog { void MapCatalogApi() {" + " " * 5600 + "} }")
        broken = self.left / "broken.cs"
        broken.write_text("class Broken { void RepairMe( { }")
        for name, path in (("MapCatalogApi", "large.cs"), ("RepairMe", "broken.cs")):
            cli = json.loads(subprocess.check_output([
                self.binary, "search", name, "--mode", "declarations", "--include", path,
                "--root", self.left], timeout=15))
            self.assertEqual(cli["source_coverage"], "partial")
            self.assertEqual(cli["hits"], [])
        for control in (False, True):
            cache = self.left.with_name(f"filtered-cache-{control}")
            env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))
            env.pop("ASTROGRAPH_CONTROL_SOURCE", None)
            if control:
                env["ASTROGRAPH_CONTROL_SOURCE"] = "1"
            with Stdio(self.binary, self.left, env=env) as server:
                for prepared in (False, True):
                    if prepared:
                        subprocess.run([self.binary, "prepare-index", "--root", self.left],
                                       env=env, check=True, capture_output=True, timeout=15)
                    for name, path in (("MapCatalogApi", "large.cs"), ("RepairMe", "broken.cs")):
                        for mode in ("declarations", "selections"):
                            for budget in (None, 320, 4000):
                                args = dict(query=name, mode=mode, include=path, limit=3)
                                if budget is not None:
                                    args["max_result_bytes"] = budget
                                result = server.result("search_code", args)
                                self.assertEqual(result["structuredContent"]["source_coverage"], "partial", result)
                                self.assertNotIn("no matches", json.dumps(result).lower())
                                self.assertNotIn("continuations", result["structuredContent"])
                                if budget:
                                    self.assertLessEqual(len(json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()), budget)
                small = self.left / "small.cs"
                small.write_text("class Small { void MapCatalogApi() {} }")
                mixed = server.result("search_code", dict(query="MapCatalogApi", mode="declarations", include="*.cs"))
                self.assertEqual(mixed["structuredContent"]["source_coverage"], "partial")
                self.assertTrue(mixed["structuredContent"]["hits_omitted"])
                hit, = mixed["structuredContent"]["hits"]
                self.assertEqual(hit["path"], "small.cs")
                self.assertEqual(small.read_bytes()[hit["start_byte"]:hit["end_byte"]], hit["excerpt"].encode())
                small.unlink()
                broken.write_text("class Broken { void RepairMe() {} }")
                repaired = server.result("search_code", dict(query="RepairMe", mode="declarations", include="broken.cs"))
                self.assertEqual(repaired["structuredContent"]["source_coverage"], "complete")
                hit, = repaired["structuredContent"]["hits"]
                raw = broken.read_bytes()
                self.assertEqual(raw[hit["start_byte"]:hit["end_byte"]], hit["excerpt"].encode())
                unfiltered = server.result("search_code", dict(query="Absent", mode="declarations"))
                self.assertNotIn("omit include", json.dumps(unfiltered))
                for budget in (320, 4000):
                    miss = server.result("search_code", dict(query="Absent", mode="declarations", include="broken.cs", limit=3, max_result_bytes=budget))
                    self.assertEqual(miss["structuredContent"]["source_coverage"], "complete")
                    self.assertEqual(miss["structuredContent"]["match_count"], 0)
                    if budget == 4000:
                        self.assertIn("omit include", json.dumps(miss))
                        action, = miss["structuredContent"]["continuations"]
                        self.assertEqual(action["call"]["arguments"]["query"], "Absent")
                        self.assertEqual(action["call"]["arguments"]["limit"], 3)
                        self.assertEqual(action["call"]["arguments"]["max_result_bytes"], budget)
                        self.assertNotIn("include", action["call"]["arguments"])
            broken.write_text("class Broken { void RepairMe( { }")

    def test_declaration_limits_and_read_denial(self):
        def both(server, path):
            mcp = server.call("find_declaration", dict(path=path, name="load"))
            raw = subprocess.check_output([self.binary, "find-declaration", path, "load",
                                           "--root", self.left], timeout=15)
            self.assertEqual(json.loads(raw), mcp)
            return mcp

        with Stdio(self.binary, self.left) as server:
            # Exact excerpt boundary, then one byte over it, with no shortened source.
            for size in (4096, 4097):
                data = b"function load() {" + b" " * (size - 18) + b"}"
                self.assertEqual(len(data), size)
                (self.left / "excerpt.ts").write_bytes(data)
                result = both(server, "excerpt.ts")
                self.assertEqual(result["match_count"], 1)
                self.assertEqual(result["source_coverage"], "complete" if size == 4096 else "partial")
                if size == 4096:
                    self.assertEqual(result["hits"][0]["excerpt"].encode(), data)
                else:
                    self.assertEqual(result["hits"], [])
                    self.assertTrue(result["hits_omitted"])
            for size in (512 * 1024, 512 * 1024 + 1):
                (self.left / "file.ts").write_bytes(b"//" + b" " * (size - 2))
                self.assertEqual(both(server, "file.ts")["status"],
                                 "missing" if size == 512 * 1024 else "unresolved")
            (self.left / "many.ts").write_text("".join(
                f"function scope{i}() {{ function load() {{}} }}\n" for i in range(12)))
            result = both(server, "many.ts")
            self.assertEqual(result["status"], "ambiguous")
            self.assertEqual(result["match_count"], 12)
            self.assertEqual(len(result["hits"]), 10)
            self.assertTrue(result["hits_omitted"])
            self.assertEqual([hit["start_line"] for hit in result["hits"]], list(range(1, 11)))
            blocked = self.left / "blocked.ts"
            blocked.write_text("function load() {}")
            try:
                blocked.chmod(0)
                try:
                    blocked.read_bytes()
                except PermissionError:
                    self.assertEqual(both(server, "blocked.ts")["status"], "unresolved")
                else:
                    self.fail("Declaration read-denial fixture requires nonprivileged credentials")
            finally:
                blocked.chmod(0o600)
            self.assertEqual(both(server, "blocked.ts")["status"], "resolved")

    def test_condition_selection_keeps_live_bytes_in_linked_worktrees(self):
        # Original fixtures: an edit splits a complete condition across blocks;
        # repeated documentation terms displace a notification implementation.
        condition = ("        if (\r\n"
                     "            (\r\n"
                     "                not private_safe\r\n"
                     "                or not isinstance(field, str)\r\n"
                     "                or not field.startswith('_private')\r\n"
                     "            )\r\n"
                     "            and (item is not None or not omit_none)\r\n"
                     "            and field in allowed_keys\r\n"
                     "        ):\r\n").encode()
        source = ("# café 梨 🎛\r\n".encode() +
                  b"def encode(values, private_safe, omit_none, allowed_keys):\r\n" +
                  b"    unused = 0\r\n" * 12 +
                  b"    for field, item in values.items():\r\n" + condition +
                  b"            result = forward(\r\n" +
                  b"                private_safe=private_safe, omit_none=omit_none,\r\n" * 8 +
                  b"            )\r\n    return values\r\n")
        query = "private safe omit none keys"
        budget = 4000

        def check(root, server, data, env, path, query, matching):
            output = subprocess.check_output(
                [self.binary, "search", query, "--root", root, "--limit", "3",
                 "--max-result-bytes", str(budget)], env=env, timeout=15)
            wire = server.result("search_code", dict(query=query, limit=3,
                                 max_result_bytes=budget, format="json"))
            self.assertLessEqual(len(output.rstrip(b"\n")), budget)
            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                               separators=(",", ":")).encode()), budget)
            for result in (json.loads(output), wire["structuredContent"]):
                self.assertEqual(result["source_coverage"], "complete")
                hit, = result["hits"]
                self.assertEqual(hit["path"], path)
                excerpt = data[hit["start_byte"]:hit["end_byte"]]
                self.assertEqual(hit["excerpt"].encode(), excerpt)
                self.assertIn(matching, excerpt)
                self.assertLessEqual(len(excerpt), 4096)
                self.assertLessEqual(len(excerpt.splitlines()), 12)
                self.assertEqual(hit["start_line"], 1 + data[:hit["start_byte"]].count(b"\n"))
                self.assertEqual(hit["end_line"], 1 + data[:hit["end_byte"] - 1].count(b"\n"))

        notification = (b"    state = current()\r\n"
                        b"    hydrated = true\r\n"
                        b"    finishHydrationListeners.forEach(cb => cb(state))\r\n")
        typed_source = ("// café 梨 🎛\r\n".encode() + b"type Options = {\r\n/**\r\n" +
                        b" * state hydration finish listeners options\r\n" * 6 +
                        b" */\r\n  enabled: boolean\r\n}\r\n" + b"\r\n" * 3 +
                        b"function notify() {\r\n" + notification + b"}\r\n")
        fixtures = (("encoder.py", source, query, condition),
                    ("notify.ts", typed_source, "state hydration finish listeners", notification))
        for path, data, query, matching in fixtures:
            with self.subTest(path=path):
                for root in (self.left, self.right):
                    for old in ("encoder.py", "notify.ts"):
                        (root / old).unlink(missing_ok=True)
                for cache in (None, self.left.parent / "cache"):
                    env = dict(os.environ, ASTROGRAPH_NO_CACHE="1" if cache is None else "0")
                    if cache is not None:
                        env["ASTROGRAPH_CACHE_DIR"] = str(cache)
                    for root in (self.left, self.right):
                        (root / path).write_bytes(data)
                    with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
                        check(self.left, left, data, env, path, query, matching)
                        check(self.right, right, data, env, path, query, matching)
                        edited = "# inserted løst\r\n".encode() + data if path.endswith("py") else (
                            "// inserted løst\r\n".encode() + data)
                        (self.left / path).write_bytes(edited)
                        check(self.left, left, edited, env, path, query, matching)
                        check(self.right, right, data, env, path, query, matching)
                    # Reopen the persistent index after the edit, as well as a cold run.
                    with Stdio(self.binary, self.left, env) as reopened:
                        check(self.left, reopened, edited, env, path, query, matching)

    def test_bounded_python_condition_agrees_across_cli_mcp_cache_and_edits(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes"
        fixture = changes / "complete-bounded-conditional-evidence/baseline.json"
        if not fixture.is_file():
            fixture, = (changes / "archive").glob("*-complete-bounded-conditional-evidence/baseline.json")
        frozen = json.loads(fixture.read_bytes())
        query = "cancelled delivery discard result"
        target = next(row for row in frozen["cases"] if row["query"] == query)
        literal = next(row for row in frozen["cases"] if row["query"] == "reason=")
        path = target["path"]
        original = frozen["sources"][path].encode()
        first_line, last_line = target["required_lines"]
        expected = b"".join(original.splitlines(keepends=True)[first_line - 1:last_line])
        budget = 4000

        for root in (self.left, self.right):
            for name, source in frozen["sources"].items():
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(source.encode())

        def hits(root, server, text):
            cli = subprocess.check_output(
                [self.binary, "search", text, "--root", root, "--limit", "3",
                 "--max-result-bytes", str(budget)], env=env, timeout=15)
            wire = server.result("search_code", dict(query=text, limit=3, max_result_bytes=budget))
            self.assertLessEqual(len(cli.rstrip(b"\n")), budget)
            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                                separators=(",", ":")).encode()), budget)
            result = json.loads(cli)["hits"]
            self.assertEqual(result, json.loads(wire["content"][0]["text"]))
            return result

        def check(root, server, data):
            result = hits(root, server, query)
            self.assertEqual([hit["path"] for hit in result], [hit["path"] for hit in target["mcp_hits"]])
            hit, = (item for item in result if item["path"] == path)
            first = data.index(expected)
            self.assertEqual((hit["start_byte"], hit["end_byte"]), (first, first + len(expected)))
            self.assertEqual(hit["excerpt"].encode(), expected)
            line = 1 + data[:first].count(b"\n")
            self.assertEqual((hit["start_line"], hit["end_line"]), (line, line + last_line - first_line))

        for cache in (None, self.left.parent / "conditional-cache"):
            env = dict(os.environ, ASTROGRAPH_NO_CACHE="1" if cache is None else "0")
            if cache is not None:
                env["ASTROGRAPH_CACHE_DIR"] = str(cache)
            (self.left / path).write_bytes(original)
            with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
                self.assertEqual(hits(self.left, left, literal["query"]), literal["mcp_hits"])
                check(self.left, left, original)
                check(self.right, right, original)
                edited = "# inserted løst\r\n".encode() + original
                (self.left / path).write_bytes(edited)
                check(self.left, left, edited)
                check(self.right, right, original)

    def test_test_intent_selects_owned_assertions_in_both_adapters(self):
        changes = Path(__file__).resolve().parents[2] / "openspec/changes"
        fixture = changes / "select-test-assertion-evidence/cases.json"
        if not fixture.is_file():
            fixture, = (changes / "archive").glob("*-select-test-assertion-evidence/cases.json")
        frozen = json.loads(fixture.read_bytes())["original_neighbor_control"]
        path = frozen["path"]
        source = (
            "import { expect, it, test } from 'vitest'\n"
            "\n"
            "test('totals a billing export', () => {\n"
            "    expect(total).toBe('unrelated title control')\n"
            "})\n"
            "\n"
            "it('reports a missing invoice converter', async () => {\n"
            "    const clock = makeClock('2026-02-01')\n"
            "    const store = createInvoiceStore()\n"
            "    const send = spy()\n"
            "    const warn = spy()\n"
            "    const input = { customer: 'Café', subtotal: 100 }\n"
            "    await store.put(input)\n"
            "    const exporter = makeExporter({ clock, store, send, warn })\n"
            "    await exporter.run()\n"
            "    // Keep setup longer than the ordinary lexical window.\n"
            "    expect(warn).toHaveBeenCalledWith('No converter installed')\n"
            "    await waitFor(() => {\n"
            "        expect(send).not.toHaveBeenCalled()\n"
            "    })\n"
            "    await waitFor(() => {\n"
            "        expect(invoice).toBeDefined()\n"
            "    })\n"
            "})\n"
            "\n"
            "test('reports an invalid currency', async () => {\n"
            "    const send = spy()\n"
            "    await runInvoiceExport({ currency: 'INVALID', send })\n"
            "    expect(send).toHaveBeenCalledWith('currency error')\n"
            "})\n"
        ).encode()
        query = "tests async missing invoice converter"
        budget = 4000
        expected = (b"    expect(warn).toHaveBeenCalledWith('No converter installed')\n"
                    b"    await waitFor(() => {\n"
                    b"        expect(send).not.toHaveBeenCalled()\n"
                    b"    })\n")

        def hits(root, server, query):
            raw_cli = subprocess.check_output(
                [self.binary, "search", query, "--root", root, "--limit", "3",
                 "--max-result-bytes", str(budget)], env=env, timeout=15)
            wire = server.result("search_code", dict(query=query, limit=3,
                                                     max_result_bytes=budget))
            self.assertLessEqual(len(raw_cli.rstrip(b"\n")), budget)
            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                                separators=(",", ":")).encode()), budget)
            cli = json.loads(raw_cli)
            mcp = wire["structuredContent"]
            self.assertEqual([hit["path"] for hit in cli["hits"]], [hit["path"] for hit in mcp["hits"]])
            return [next(hit for hit in result["hits"] if hit["path"] == path)
                    for result in (cli, mcp)]

        def check(root, server, data, query, expected):
            for hit in hits(root, server, query):
                first = data.index(expected)
                self.assertEqual((hit["start_byte"], hit["end_byte"]),
                                 (first, first + len(expected)))
                self.assertEqual(hit["excerpt"].encode(), expected)
                first_line = 1 + data[:first].count(b"\n")
                self.assertEqual(hit["start_line"], first_line)
                self.assertEqual(hit["end_line"], first_line + expected.count(b"\n") - 1)

        env = {**os.environ, "ASTROGRAPH_NO_CACHE": "1"}
        original = frozen["source"].encode()
        original_assertions = original[frozen["first_byte"]:frozen["last_byte_exclusive"]]
        (self.left / path).parent.mkdir(exist_ok=True)
        (self.right / path).parent.mkdir(exist_ok=True)
        (self.left / path).write_bytes(original)
        (self.right / path).write_bytes(source)
        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            check(self.left, left, original, frozen["query"], original_assertions)
            check(self.right, right, source, query, expected)
            edited = "// inserted løst\r\n".encode() + source
            (self.left / path).write_bytes(edited)
            check(self.left, left, edited, query, expected)
            check(self.right, right, source, query, expected)
            literal = "test('totals a billing export'"
            for hit in hits(self.right, right, literal):
                self.assertIn(literal, hit["excerpt"])
            nested = (b"    test('registers a nested currency case', () => {\n"
                      b"        expect(total).toBe('nested owner control')\n"
                      b"    })\n")
            separated = source.replace(b"    await waitFor", nested + b"    await waitFor")
            (self.left / path).write_bytes(separated)
            for hit in hits(self.left, left, query):
                self.assertIn("reports a missing invoice converter", hit["excerpt"])
                self.assertNotIn("nested owner control", hit["excerpt"])
                self.assertNotIn("No converter installed", hit["excerpt"])
            unsupported = (b"import { expect, test } from 'vitest'\n\n"
                           b"test('records converter telemetry', () => {\n"
                           b"    expect(total).toBe('low score owner control')\n"
                           b"})\n\n"
                           b"test('reports a missing invoice converter', invoiceScenario)\n")
            (self.left / path).write_bytes(unsupported)
            for hit in hits(self.left, left, query):
                self.assertEqual(hit["excerpt"].encode(), unsupported)
            wrapped = original.replace(
                original_assertions.splitlines(keepends=True)[0],
                b"    expect(() => {\n"
                b"        (test.only)('nested throw case', () => {\n"
                b"            expect(total).toBe('wrapped nested owner control')\n"
                b"        })\n"
                b"    }).toThrow()\n", 1)
            (self.left / path).write_bytes(wrapped)
            for hit in hits(self.left, left, frozen["query"]):
                self.assertIn("reports an error when the invoice converter is missing", hit["excerpt"])
                self.assertNotIn("wrapped nested owner control", hit["excerpt"])
            mixed_wait = source.replace(
                b"    await waitFor(() => {\n",
                b"    await waitFor(() => {\n        recordEvent('mixed setup')\n")
            (self.left / path).write_bytes(mixed_wait)
            for hit in hits(self.left, left, query):
                self.assertIn("reports a missing invoice converter", hit["excerpt"])
                self.assertNotIn("No converter installed", hit["excerpt"])
            mixed_assert = original.replace(
                original_assertions, original_assertions + b"    assert.equal(result.status, 'ready')\n")
            (self.left / path).write_bytes(mixed_assert)
            for hit in hits(self.left, left, frozen["query"]):
                self.assertIn("reports an error when the invoice converter is missing", hit["excerpt"])
                self.assertNotIn("No converter installed", hit["excerpt"])

    def test_python_handler_excerpt_agrees_across_adapters_and_worktrees(self):
        handler = ("def validation_handler(\r\n"
                   "    request,\r\n"
                   "):\r\n"
                   "    error = exception = 'løst'\r\n"
                   "    return {'error': error, 'exception': exception}\r\n").encode()
        source = (b'"""Module fixture.\r\nA docstring precedes the handler.\r\n"""\r\n'
                  + b"\r\n" * 6 + handler + b"\r\n" +
                  b"def adjacent():\r\n"
                  b"    return 'example error exception from a distinct implementation'\r\n" +
                  b"# surrounding source\r\n" * 8 +
                  b"def registry_view(exception_handlers, key):\r\n" +
                  b"    value = 0\r\n" * 13 +
                  b"    exception_handlers[key] = value\r\n"
                  b"    return value\r\n")
        budget = 10000
        env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(self.left.parent / "cache"))
        env.pop("ASTROGRAPH_NO_CACHE", None)

        def check(root, server, data, first):
            for query, matching in (("error exception", handler),
                                    ("example error exception", b"example error exception"),
                                    ("exception_handlers[key]", b"exception_handlers[key] = value")):
                with self.subTest(root=root.name, query=query, first=first):
                    output = subprocess.check_output(
                        [self.binary, "search", query, "--root", root, "--limit", "3",
                         "--max-result-bytes", str(budget)], env=env, timeout=15)
                    self.assertLessEqual(len(output.rstrip(b"\n")), budget)
                    cli = json.loads(output)
                    mcp = server.result("search_code", dict(
                        query=query, limit=3, format="json", max_result_bytes=budget))
                    self.assertLessEqual(len(json.dumps(mcp, ensure_ascii=False,
                                                       separators=(",", ":")).encode()), budget)
                    wire = mcp["structuredContent"]
                    self.assertEqual(cli["source_coverage"], "complete")
                    self.assertEqual(cli["source_coverage"], wire["source_coverage"])
                    self.assertEqual([hit["path"] for hit in cli["hits"]], ["handlers.py"])
                    self.assertEqual([hit["path"] for hit in cli["hits"]],
                                     [hit["path"] for hit in wire["hits"]])
                    hit, = cli["hits"]
                    peer, = wire["hits"]
                    for field in ("start_byte", "end_byte", "start_line", "end_line", "excerpt"):
                        self.assertEqual(hit[field], peer[field])
                    excerpt = data[hit["start_byte"]:hit["end_byte"]]
                    self.assertEqual(excerpt, hit["excerpt"].encode())
                    self.assertEqual(hit["start_line"], 1 + data[:hit["start_byte"]].count(b"\n"))
                    self.assertEqual(hit["end_line"], 1 + data[:hit["end_byte"] - 1].count(b"\n"))
                    self.assertIn(matching, excerpt)
                    if query == "error exception":
                        self.assertEqual(excerpt, handler)
                        self.assertEqual((hit["start_byte"], hit["end_byte"]),
                                         (data.index(handler), data.index(handler) + len(handler)))
                        self.assertEqual((hit["start_line"], hit["end_line"]), (first, first + 4))
                        self.assertNotIn(b"def adjacent", excerpt)
                        original = b"".join(data.splitlines(keepends=True)[12:24])
                        self.assertLessEqual(len(excerpt), len(original))
                        self.assertLessEqual(len(excerpt.splitlines()), len(original.splitlines()))
                        self.assertLessEqual(len(excerpt), 4096)
                    elif query == "example error exception":
                        self.assertEqual(excerpt, b"".join(data.splitlines(keepends=True)[12:24]))
                    else:
                        self.assertNotIn(b"def registry_view", excerpt)

        for root in (self.left, self.right):
            (root / "handlers.py").write_bytes(source)
        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            check(self.left, left, source, 10)
            check(self.right, right, source, 10)
            edited = "# inserted løst\r\n".encode() + source
            (self.left / "handlers.py").write_bytes(edited)
            check(self.left, left, edited, 11)
            check(self.right, right, source, 10)
            self.assertEqual((self.right / "handlers.py").read_bytes(), source)

    def test_python_excerpt_retains_ranked_terms_and_uncertain_template(self):
        # Original fixtures replay the two exact-head review failure shapes.
        cases = {
            "terms": (b"# padding\n" * 9 +
                      b"def setup():\n    value = 0\n    value = 1\n    return 'error'\n\n"
                      b"def dispatch():\n    return 'error exception'\n" +
                      b"# surrounding source\n" * 12),
            "template": (b"QUOTE = '\"\"\"'\nTEMPLATE = \"\"\"\n" + b"\n" * 7 +
                         b"def handler():\n    value = 0\n    value = 1\n"
                         b"    return 'error exception'\nother\n\"\"\"\n" +
                         b"# surrounding source\n" * 12),
            "invalid": (b"# padding\n" * 9 +
                        b"def handler():\n    value = 0\n    value = 1\n"
                        b"    return 'error exception'\n    unfinished = (\n" +
                        b"# surrounding source\n" * 12),
            "oversized": (b"# padding\n" * 9 +
                          b"def handler():\n    value = 0\n    value = 1\n"
                          b"    message = 'error exception'\n" +
                          b"    value += 1\n" * 20 + b"    return message\n"),
        }
        budget = 10000
        for name, source in cases.items():
            with self.subTest(case=name):
                path = self.left / "sample.py"
                path.write_bytes(source)
                expected = b"".join(source.splitlines(keepends=True)[12:24])
                output = subprocess.check_output(
                    [self.binary, "search", "error exception", "--root", self.left,
                     "--limit", "3", "--max-result-bytes", str(budget)], timeout=15)
                self.assertLessEqual(len(output.rstrip(b"\n")), budget)
                cli = json.loads(output)
                mcp, = search_results(self.binary, self.left, "error exception", [3],
                                      format="json", max_result_bytes=budget)
                self.assertLessEqual(len(json.dumps(mcp, ensure_ascii=False,
                                                   separators=(",", ":")).encode()), budget)
                for result in (cli, mcp["structuredContent"]):
                    self.assertEqual(result["source_coverage"], "complete")
                    hit, = result["hits"]
                    self.assertEqual(hit["path"], "sample.py")
                    self.assertEqual((hit["start_line"], hit["end_line"]), (13, 24))
                    start = sum(map(len, source.splitlines(keepends=True)[:12]))
                    self.assertEqual((hit["start_byte"], hit["end_byte"]),
                                     (start, start + len(expected)))
                    self.assertEqual(hit["excerpt"].encode(), expected)
                    self.assertEqual(source[hit["start_byte"]:hit["end_byte"]], expected)
                    self.assertIn(b"error exception", expected)

    def test_range_read_exact_lines_in_linked_worktrees(self):
        path = "sample.rs"
        source = '// 🍐\r\n"port"\r\n} '.encode()
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="1")
        for root in (self.left, self.right):
            (root / path).write_bytes(source)

        def read(root, server, start, end):
            cli = subprocess.check_output(
                [self.binary, "read-source", path, "2", "3", "--root", root],
                env=env, timeout=15)
            mcp = server.result("read_source", dict(path=path, start_line=2, end_line=3))
            selected = (root / path).read_bytes()[start:end]
            reply = dict(status="current", path=path, start_line=2, end_line=3,
                         start_byte=start, end_byte=end,
                         excerpt=selected.decode())
            self.assertEqual(json.loads(cli), reply)
            self.assertEqual(json.loads(mcp["content"][0]["text"]), reply)

        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            read(self.left, left, 9, 19)
            read(self.right, right, 9, 19)
            edited = b"// inserted\r\n" + source
            (self.left / path).write_bytes(edited)
            read(self.left, left, 13, 30)
            read(self.right, right, 9, 19)

    def test_range_retry_uses_live_linked_checkout(self):
        path = 'sample.rs'
        original = '// α\r\n// β\r\n// τέλος'.encode()
        edited = original + '\r\n// νέα γραμμή'.encode()
        for root in (self.left, self.right):
            (root / path).write_bytes(original)
        env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')

        def verify(root, server, raw, last):
            args = dict(path=path, start_line=2, end_line=20, max_result_bytes=320)
            direct = [self.binary, 'read-source', path, '2', '20', '--root', root,
                      '--max-result-bytes', '320']
            cli = subprocess.check_output(direct, env=env, timeout=15).rstrip(b'\n')
            wire = server.result('read_source', args)
            self.assertLessEqual(len(cli), 320)
            self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                               separators=(',', ':')).encode()), 320)
            hint = dict(start_line=2, end_line=last)
            expected = dict(status='unresolved', reason='line range exceeds source', retry_range=hint)
            self.assertEqual(json.loads(cli), expected)
            self.assertEqual(json.loads(wire['content'][0]['text']), expected)
            selected = raw[7:]
            expected = dict(status='current', path=path, **hint, start_byte=7,
                            end_byte=len(raw), excerpt=selected.decode())
            retry = [self.binary, 'read-source', path, '2', str(last), '--root', root,
                     '--max-result-bytes', '320']
            self.assertEqual(json.loads(subprocess.check_output(retry, env=env, timeout=15)), expected)
            self.assertEqual(server.call('read_source', dict(args, **hint)), expected)

        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            verify(self.left, left, original, 3)
            verify(self.right, right, original, 3)
            (self.left / path).write_bytes(edited)
            verify(self.left, left, edited, 4)
            verify(self.right, right, original, 3)

    def test_serialized_source_retry_in_edited_worktrees(self):
        path = 'quoted.ts'
        original = ('// ' + '\"\\é' * 14 + '\r\n').encode() * 6
        edited = ('// ' + '\"\\λ' * 10 + '\r\n').encode() * 6
        for root in (self.left, self.right):
            (root / path).write_bytes(original)
        env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')

        def verify(root, server, raw, budget):
            # Label every candidate from fixture bytes using an independent encoder.
            lines = raw.splitlines(keepends=True)
            first = 2
            start = len(lines[0])
            for adapter in ('cli', 'mcp'):
                def read(last):
                    if adapter == 'cli':
                        wire = subprocess.check_output([
                            self.binary, 'read-source', path, str(first), str(last),
                            '--root', root, '--max-result-bytes', str(budget)], env=env, timeout=15)
                        self.assertLessEqual(len(wire.rstrip(b'\n')), budget)
                        return json.loads(wire)
                    wire = server.result('read_source', dict(path=path, start_line=first,
                                         end_line=last, max_result_bytes=budget))
                    self.assertLessEqual(len(json.dumps(wire, ensure_ascii=False,
                                         separators=(',', ':')).encode()), budget)
                    return json.loads(wire['content'][0]['text'])

                candidates = []
                for last in range(first, 7):
                    end = sum(map(len, lines[:last]))
                    value = dict(status='current', path=path, start_line=first, end_line=last,
                                 start_byte=start, end_byte=end, excerpt=raw[start:end].decode())
                    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
                    if adapter == 'mcp':
                        encoded = json.dumps(dict(content=[dict(type='text', text=encoded)]),
                                             ensure_ascii=False, separators=(',', ':'))
                    if len(encoded.encode()) <= budget:
                        candidates.append(value)
                expected = candidates[-1]
                last = expected['end_line']
                self.assertLess(last, 6)
                rejected = dict(status='unresolved', reason='result exceeds byte budget',
                                budget_truncated=True, retry_range=dict(start_line=first, end_line=last))
                self.assertEqual(read(6), rejected)
                self.assertEqual(read(last), expected)
                self.assertEqual(read(last + 1), rejected)

        with Stdio(self.binary, self.left, env) as left, Stdio(self.binary, self.right, env) as right:
            verify(self.left, left, original, 430)
            verify(self.right, right, original, 500)
            (self.left / path).write_bytes(edited)
            verify(self.left, left, edited, 430)
            verify(self.right, right, original, 500)

    def test_range_read_keeps_source_boundaries_and_result_budget(self):
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="1")
        (self.left / "sample.py").write_bytes(b"first line\n" + b'\\' * 180 + b"\n" + b"a" * 4300)
        (self.left / "excluded.rs").write_text("excluded\n")
        (self.left / "notes.txt").write_text("unsupported\n")
        (self.left / "empty.rs").write_bytes(b"")
        (self.left / "invalid.rs").write_bytes(b"\xff")
        (self.left / "nul.rs").write_bytes(b"a\0b")
        (self.left / "large.rs").write_bytes(b"a" * (512 * 1024 + 1))
        (self.left / "exact.rs").write_bytes(b"a" * 4096)
        (self.left / "file-cap.rs").write_bytes(b"ok\n" + b"a" * (512 * 1024 - 3))
        (self.left / "git-ignored.rs").write_text("excluded\n")
        (self.left / ".gitignore").write_text("git-ignored.rs\n")
        (self.left / "alias").symlink_to(self.right, target_is_directory=True)
        (self.left / ".rgignore").write_text("excluded.rs\n")
        (self.left / "sub").mkdir()
        (self.left / "sub" / "hidden.py").write_text("excluded\n")
        (self.left / "sub" / ".ignore").write_text("hidden.py\n")
        (self.left / "link.rs").symlink_to(self.right / "sample.rs")
        (self.right / "sample.rs").write_text("outside\n")

        with Stdio(self.binary, self.left, env) as server:
            cli = subprocess.check_output(
                [self.binary, "read-source", "sample.py", "1", "1", "--root", self.left],
                env=env, timeout=15)
            mcp = server.result("read_source", dict(path="sample.py", start_line=1, end_line=1))
            expected = dict(status="current", path="sample.py", start_line=1, end_line=1,
                            start_byte=0, end_byte=11, excerpt="first line\n")
            self.assertEqual(json.loads(cli), expected)
            self.assertEqual(json.loads(mcp["content"][0]["text"]), expected)
            # LF Python ranges have independently pinned byte boundaries.
            for first, last, start, end in [(2, 2, 11, 192), (1, 2, 0, 192)]:
                disk = (self.left / "sample.py").read_bytes()
                expected = dict(status="current", path="sample.py", start_line=first,
                                end_line=last, start_byte=start, end_byte=end,
                                excerpt=disk[start:end].decode())
                args = dict(path="sample.py", start_line=first, end_line=last)
                direct = [self.binary, "read-source", "sample.py", str(first), str(last),
                          "--root", self.left]
                self.assertEqual(json.loads(subprocess.check_output(direct)), expected)
                wrapped = server.result("read_source", args)
                self.assertEqual(json.loads(wrapped["content"][0]["text"]), expected)
                # Exact serialized boundaries include quotes, backslashes and the MCP envelope.
                for adapter in ("cli", "mcp"):
                    exact = len((json.dumps(expected if adapter == "cli" else wrapped,
                                           ensure_ascii=False, separators=(",", ":"))).encode())
                    for budget in (exact, exact - 1):
                        if adapter == "cli":
                            raw = subprocess.check_output(direct + ["--max-result-bytes", str(budget)])
                            value = json.loads(raw)
                            size = len(raw.rstrip(b"\n"))
                        else:
                            reply = server.result("read_source", dict(args, max_result_bytes=budget))
                            size = len(json.dumps(reply, ensure_ascii=False, separators=(",", ":")).encode())
                            value = json.loads(reply["content"][0]["text"])
                        self.assertLessEqual(size, budget)
                        if budget == exact:
                            self.assertEqual(value, expected)
                        else:
                            self.assertEqual(value["status"], "unresolved")
                            self.assertNotIn("excerpt", value)
            # The excerpt limit is inclusive and independent of the serialized budget.
            for path, expected_bytes in [("exact.rs", b"a" * 4096), ("file-cap.rs", b"ok\n")]:
                args = dict(path=path, start_line=1, end_line=1)
                direct = [self.binary, "read-source", path, "1", "1", "--root", self.left]
                for value in (json.loads(subprocess.check_output(direct)),
                              json.loads(server.result("read_source", args)["content"][0]["text"])):
                    self.assertEqual(value["excerpt"].encode(), expected_bytes)
                    self.assertEqual(value["start_byte"], 0)
                    self.assertEqual(value["end_byte"], len(expected_bytes))
                with (self.left / path).open("ab") as file:
                    file.write(b"a")
                for value in (json.loads(subprocess.check_output(direct)),
                              json.loads(server.result("read_source", args)["content"][0]["text"])):
                    self.assertEqual(value["status"], "unresolved")
                    self.assertNotIn("excerpt", value)
            for path, first, last in (
                ("sample.py", 0, 1), ("sample.py", 3, 2), ("sample.py", 2, 20),
                ("sample.py", 2, 2), ("sample.py", 3, 3), ("missing.rs", 1, 1),
                ("../right/sample.rs", 1, 1), ("link.rs", 1, 1),
                ("excluded.rs", 1, 1), ("sub/hidden.py", 1, 1), ("notes.txt", 1, 1),
                (str(self.right / "sample.rs"), 1, 1), ("alias/sample.rs", 1, 1),
                ("empty.rs", 1, 1), ("invalid.rs", 1, 1), ("nul.rs", 1, 1),
                ("large.rs", 1, 1), ("sample.py", 4, 4), ("git-ignored.rs", 1, 1),
            ):
                with self.subTest(path=path, first=first, last=last):
                    cli = subprocess.check_output(
                        [self.binary, "read-source", path, str(first), str(last), "--root",
                         self.left, "--max-result-bytes", "320"], env=env, timeout=15)
                    mcp = server.result(
                        "read_source", dict(path=path, start_line=first, end_line=last,
                                            max_result_bytes=320))
                    self.assertLessEqual(len(cli.rstrip(b"\n")), 320)
                    self.assertLessEqual(
                        len(json.dumps(mcp, ensure_ascii=False, separators=(",", ":")).encode()),
                        320)
                    for result in (json.loads(cli), json.loads(mcp["content"][0]["text"])):
                        self.assertEqual(result["status"], "unresolved")
                        self.assertNotIn("excerpt", result)

    def test_scoped_occurrences_in_divergent_worktrees(self):
        source = ('// café\r\nneedle first\r\n' + 'padding\r\n' * 20 + 'needle second\r\n').encode()
        (self.left / 'sample.ts').write_bytes(source)
        (self.right / 'sample.ts').write_text('needle other worktree\n')
        def lookup(root, **options):
            return search_results(self.binary, root, 'needle', [10], mode='occurrences',
                                  path='sample.ts', **options)[0]
        result = lookup(self.left)
        rows = json.loads(result['content'][0]['text'])
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(source[row['start_byte']:row['end_byte']], row['excerpt'].encode())
            self.assertEqual(row['start_line'], 1 + source[:row['start_byte']].count(b'\n'))
            self.assertEqual(row['end_line'], 1 + source[:row['end_byte'] - 1].count(b'\n'))
        self.assertIn('other worktree', lookup(self.right)['content'][0]['text'])
        (self.left / 'sample.ts').write_text('needle edited\n')
        self.assertIn('edited', lookup(self.left)['content'][0]['text'])
        self.assertIn('other worktree', lookup(self.right)['content'][0]['text'])
        (self.left / 'sample.ts').write_text('needle\n' * 12)
        limited, = search_results(self.binary, self.left, 'needle', [1], mode='occurrences',
                                  path='sample.ts', max_result_bytes=320)
        self.assertLessEqual(len(json.dumps(limited, ensure_ascii=False, separators=(',', ':')).encode()), 320)
        self.assertEqual(limited['structuredContent']['source_coverage'], 'complete')
        self.assertTrue(limited['structuredContent']['occurrences_omitted'])
        (self.left / 'sample.ts').write_text('needle' + 'x' * 5000 + '\n')
        self.assertTrue(lookup(self.left)['structuredContent']['occurrences_omitted'])
        (self.left / 'sample.ts').write_bytes(b'x' * (512 * 1024 + 1))
        self.assertEqual(lookup(self.left)['structuredContent']['source_coverage'], 'partial')
        (self.left / '.ignore').write_text('ignored.ts\n')
        (self.left / 'ignored.ts').write_text('needle\n')
        invalid_paths = ['../right/sample.ts', str(self.right / 'sample.ts'), 'ignored.ts']
        for path in invalid_paths:
            request = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {
                'name': 'search_code', 'arguments': {'query': 'needle', 'mode': 'occurrences', 'path': path}}}
            output = subprocess.run([self.binary, 'serve', '--root', self.left],
                                    input=batch_requests([request]), capture_output=True,
                                    text=True, check=True, env=dict(os.environ, ASTROGRAPH_NO_CACHE='1'))
            reply, = batch_replies(output.stdout)
            self.assertTrue('error' in reply or reply['result'].get('isError'))

    def assert_indexed_scan(self, root, cache, expected, coverage="complete"):
        def lookup(directory):
            result, = search_results(self.binary, root, "price", [10], mode="declarations",
                                     cache=directory)
            return result
        indexed = lookup(cache)
        self.assertEqual(indexed, lookup(None))
        self.assertEqual(indexed["structuredContent"]["source_coverage"], coverage)
        hits = json.loads(indexed["content"][0]["text"])
        self.assertEqual([hit["path"] for hit in hits], sorted(expected))
        for hit in hits:
            source = (root / hit["path"]).read_bytes()
            span = source[hit["start_byte"]:hit["end_byte"]]
            self.assertEqual(span, expected[hit["path"]])
            self.assertEqual(hit["excerpt"].encode(), span)

    def test_preparation_batch_retry(self):
        cache = self.left.with_name("batch-retry-cache")
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))

        def cli(*args):
            return json.loads(subprocess.check_output([self.binary, *args], env=env, timeout=15))

        cli("prepare-index", "--root", self.left)
        for i in range(18):
            (self.left / f"item{i}.ts").write_text(f'export function price{i}() {{ return "pear"; }}\n')
        (self.left / "duplicate.ts").write_bytes((self.left / "item0.ts").read_bytes())
        with closing(sqlite3.connect(cache / "declarations-v1.sqlite3")) as reader:
            reader.execute("BEGIN")
            reader.execute("SELECT count(*) FROM declarations").fetchone()
            failed = cli("prepare-index", "--root", self.left)
            self.assertEqual((failed["status"], failed["source_coverage"], failed["written"], failed["reused"], failed["unprepared"]),
                             ("partial", "partial", 0, 0, 19))
            inventory, = cli("list-prepared")["roots"]
            self.assertEqual((inventory["status"], inventory["source_coverage"], inventory["unprepared"]),
                             ("partial", "partial", 19))
            hit, = cli("search", "price1", "--mode", "declarations", "--root", self.left)["hits"]
            self.assertEqual((hit["path"], hit["excerpt"]), ("item1.ts", 'function price1() { return "pear"; }'))
            self.assertEqual((self.left / hit["path"]).read_bytes()[hit["start_byte"]:hit["end_byte"]], hit["excerpt"].encode())
        retried = cli("prepare-index", "--root", self.left)
        self.assertEqual((retried["status"], retried["written"], retried["reused"], retried["unprepared"]),
                         ("complete", 18, 1, 0))

    def test_reset_after_inventory_recreation_rebuilds(self):
        cache = self.left.with_name("recreated-inventory-cache")
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))

        def cli(*args):
            return json.loads(subprocess.check_output([self.binary, *args], env=env, timeout=15))

        (self.left / "reset-scope.ts").write_text('export function resetScope() { return 1; }\n')
        def prepare():
            return cli("prepare-index", "--root", self.left)

        prepare()
        self.assertEqual(cli("reset-index", "--root", self.left)["generation"], 1)
        first = prepare()
        self.assertGreater(first["written"], 0)
        (cache / "inventory-v1.sqlite3").unlink()
        prepare()
        self.assertEqual(cli("reset-index", "--root", self.left)["generation"], 1)
        second = prepare()
        self.assertEqual(second["written"], first["written"])
        self.assertEqual(second["reused"], 0)
        warm = prepare()
        self.assertEqual(warm["written"], 0)
        self.assertEqual(warm["reused"], second["written"])

    def test_inventory_reader_contention(self):
        cache = self.left.with_name("inventory-reader-cache")
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))
        command = [self.binary, "prepare-index", "--root", self.left]

        def cli(*args):
            return json.loads(subprocess.check_output([self.binary, *args], env=env, timeout=15))

        def prepare():
            return cli(*command[1:])

        def during_registration(reader, release):
            # A new content key proves the writer captured its generation and
            # identity before we change either. Keep the inventory locked until then.
            with closing(sqlite3.connect(cache / "declarations-v1.sqlite3")) as records:
                def count():
                    return records.execute("SELECT count(*) FROM declarations").fetchone()[0]

                before = count()
                (self.left / "item.ts").write_text(f"export function price() {{ return {before}; }}\n")
                with subprocess.Popen(command, env=env, stdout=subprocess.PIPE) as process:
                    try:
                        deadline = time.monotonic() + 10
                        while count() == before:
                            self.assertIsNone(process.poll())
                            self.assertLess(time.monotonic(), deadline)
                            time.sleep(0.001)
                        release()
                        reader.commit()
                        output, _ = process.communicate(timeout=15)
                    finally:
                        if process.poll() is None:
                            process.kill()
                    self.assertEqual(process.returncode, 0)
                    return json.loads(output)

        def hold_reader():
            inventory.execute("BEGIN")
            inventory.execute("SELECT count(*) FROM prepared_roots").fetchone()

        self.assertEqual(prepare()["inventory"], "recorded")
        with closing(sqlite3.connect(cache / "inventory-v1.sqlite3")) as inventory:
            hold_reader()
            blocked = prepare()
            self.assertEqual((blocked["status"], blocked["inventory"]), ("complete", "unavailable"))
            recovered = during_registration(inventory, lambda: None)
            self.assertEqual((recovered["written"], recovered["inventory"]), (1, "recorded"))

            self.assertEqual(cli("reset-index", "--root", self.left)["status"], "reset")
            inventory.execute("BEGIN IMMEDIATE")
            inventory.execute("UPDATE checkout_generations SET sequence = sequence + 1 WHERE root = ?",
                              (str(self.left),))
            stale = during_registration(inventory, lambda: None)
            self.assertEqual(stale["inventory"], "unavailable")
            root, = cli("list-prepared")["roots"]
            self.assertEqual((root["status"], root["written"], root["reused"]), ("partial", 0, 0))

            def replace():
                self.left.rename(self.left.with_name("old-inventory-root"))
                self.left.mkdir()

            hold_reader()
            replaced = during_registration(inventory, replace)
            self.assertEqual(replaced["inventory"], "unavailable")
            self.assertFalse(any(row["selectable"] for row in cli("list-prepared")["roots"]))

    def test_concurrent_index_preparation(self):
        from threading import Barrier

        third = self.left.with_name("third")
        git(self.left, "worktree", "add", "--detach", str(third), "HEAD")
        roots = (self.left, self.right, third)
        for root in roots:
            for i in range(24):
                (root / f"item{i}.ts").write_bytes(f'export function price{i}() {{ return "pear"; }}\n'.encode())

        for clients in (3, 6):
            cache = self.left.with_name(f"parallel-cache-{clients}")
            env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))
            barrier = Barrier(clients)

            def cli(*args):
                return json.loads(subprocess.check_output([self.binary, *args], env=env, timeout=15))

            def prepare(i):
                barrier.wait(timeout=10)
                return cli("prepare-index", "--root", roots[i % len(roots)])

            with ThreadPoolExecutor(max_workers=clients) as pool:
                results = list(pool.map(prepare, range(clients)))
            for result in results:
                self.assertEqual(result["status"], "complete", result)
                self.assertEqual((result["inventory"], result["unprepared"]), ("recorded", 0))
                self.assertEqual(result["written"] + result["reused"], 24)
            self.assertEqual(sum(result["written"] for result in results), 24)
            listed = cli("list-prepared")["roots"]
            self.assertCountEqual([row["root"] for row in listed if row["selectable"]], list(map(str, roots)))

            path = self.right / "item0.ts"
            original = path.read_bytes()
            before = path.stat()
            path.write_bytes(original.replace(b"pear", b"plum"))
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
            after = path.stat()
            self.assertEqual((before.st_size, before.st_mtime_ns), (after.st_size, after.st_mtime_ns))
            edited = cli("prepare-index", "--root", self.right)
            self.assertEqual((edited["written"], edited["reused"], edited["inventory"]), (1, 23, "recorded"))
            for root in roots:
                hit, = cli("search", "price0", "--mode", "declarations", "--root", root)["hits"]
                expected = b'function price0() { return "plum"; }' if root == self.right else original[7:-1]
                self.assertEqual((hit["path"], hit["start_line"], hit["end_line"]), ("item0.ts", 1, 1))
                self.assertEqual(hit["excerpt"].encode(), expected)
                self.assertEqual((root / "item0.ts").read_bytes()[hit["start_byte"]:hit["end_byte"]], expected)
            path.write_bytes(original)

    @unittest.skipUnless(os.name == "posix", "requires advisory locks")
    def test_preparation_lock_timeout_and_recovery(self):
        cache = self.left.with_name("locked-cache")
        cache.mkdir()
        source = b"function price() { return 4 }"
        (self.left / "item.ts").write_bytes(source)
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))

        def prepare():
            return json.loads(subprocess.check_output(
                [self.binary, "prepare-index", "--root", self.left], env=env, timeout=10))

        holder = """import fcntl, sys
with open(sys.argv[1], 'w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    print('locked', flush=True)
    sys.stdin.readline()
"""
        with subprocess.Popen([sys.executable, "-c", holder, cache / "prepare.lock"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
            try:
                self.assertEqual(child.stdout.readline().strip(), "locked")
                self.assertEqual(prepare()["status"], "unavailable")
                self.assert_indexed_scan(self.left, cache, {"item.ts": source})
                self.assertFalse((cache / "declarations-v1.sqlite3").exists())
            finally:
                child.kill()
                child.communicate(timeout=10)
        self.assertEqual(prepare()["status"], "complete")

    @unittest.skipUnless(os.name == "posix", "requires a named pipe")
    def test_preparation_rejects_unsafe_lock(self):
        cache = self.left.with_name("unsafe-cache")
        cache.mkdir()
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))
        lock = cache / "prepare.lock"
        target = self.left / "item.ts"
        target.write_bytes(b"function price() { return 4 }")
        lock.symlink_to(target)
        for kind in ("symlink", "fifo"):
            if kind == "fifo":
                lock.unlink()
                os.mkfifo(lock)
            result = json.loads(subprocess.check_output(
                [self.binary, "prepare-index", "--root", self.left], env=env, timeout=5))
            self.assertEqual(result["status"], "unavailable", kind)
        self.assertEqual(target.read_bytes(), b"function price() { return 4 }")

    def test_explicit_declaration_index_preparation(self):
        cache = self.left.with_name("prepared-cache")
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache),
                   ASTROGRAPH_INDEX_STATS="1")
        ts_excerpt = 'function price() { return "pære" }'.encode()
        python_excerpt = b'def price():\n    return "python"'
        for root in (self.left, self.right):
            (root / "handler.ts").write_bytes("// café\r\nexport ".encode() + ts_excerpt + b"\r\n")
            (root / "invoice.py").write_bytes(python_excerpt + b"\n")
            (root / ".ignore").write_text("decoy.py\n")
            (root / "decoy.py").write_text("def price(): return 'decoy'\n")

        def prepare(root, **overrides):
            result = subprocess.run([self.binary, "prepare-index", "--root", root], check=True,
                                    capture_output=True, timeout=15, env=dict(env, **overrides))
            return json.loads(result.stdout)

        def check(root, expected):
            cli = subprocess.run([self.binary, "search", "price", "--mode", "declarations",
                                  "--root", root], check=True, capture_output=True, timeout=15, env=env)
            self.assertIn(b"parsed=0 reused=2", cli.stderr)
            hits = json.loads(cli.stdout)["hits"]
            self.assertEqual({hit["path"]: hit["excerpt"].encode() for hit in hits}, expected)
            self.assert_indexed_scan(root, cache, expected)

        disabled = prepare(self.left, ASTROGRAPH_NO_CACHE="1")
        self.assertEqual((disabled["status"], disabled["written"]), ("unavailable", 0))
        self.assertFalse(cache.exists())
        original = prepare(self.left)
        self.assertEqual((original["status"], original["written"], original["reused"]),
                         ("complete", 2, 0))

        invoice = self.right / "invoice.py"
        before = invoice.stat()
        changed_excerpt = python_excerpt.replace(b"python", b"edited")
        invoice.write_bytes(changed_excerpt + b"\n")
        os.utime(invoice, ns=(before.st_atime_ns, before.st_mtime_ns))
        after = invoice.stat()
        self.assertEqual((before.st_size, before.st_mtime_ns), (after.st_size, after.st_mtime_ns))
        edited = prepare(self.right)
        self.assertEqual((edited["status"], edited["written"], edited["reused"]),
                         ("complete", 1, 1))
        check(self.right, {"handler.ts": ts_excerpt, "invoice.py": changed_excerpt})
        check(self.left, {"handler.ts": ts_excerpt, "invoice.py": python_excerpt})

    def test_default_cache_and_scan_only(self):
        profile = self.left.with_name("profile")
        profile.mkdir()
        env = dict(os.environ, HOME=str(profile), XDG_CACHE_HOME=str(profile / "xdg"),
                   ASTROGRAPH_INDEX_STATS="1")
        env.pop("ASTROGRAPH_CACHE_DIR", None)
        env.pop("ASTROGRAPH_NO_CACHE", None)
        base = profile / ("Library/Caches" if sys.platform == "darwin" else "xdg")
        directory = base / "astrograph"
        (self.left / "item.ts").write_text("function price() { return 4 }")
        for mode, cold, warm in [("declarations", "parsed=1 reused=0", "parsed=0 reused=1"),
                                 ("lexical", "scanned=1 reused=0", "scanned=0 reused=1")]:
            request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "search_code", "arguments": {"mode": mode, "query": "price"}}}

            def run(**overrides):
                return subprocess.run([self.binary, "serve", "--root", self.left],
                                      input=batch_requests([request]), capture_output=True,
                                      text=True, env=dict(env, **overrides), check=True, timeout=15)

            disabled = run(ASTROGRAPH_NO_CACHE="1")
            self.assertIn(cold, disabled.stderr)
            self.assertFalse((directory / f"{mode}-v1.sqlite3").exists())
            if os.name == "posix":
                directory.mkdir(parents=True, exist_ok=True)
                directory.chmod(0o755)
                before = set(directory.iterdir())
                shared = run()
                self.assertEqual(shared.stdout, disabled.stdout)
                self.assertIn(cold, shared.stderr)
                self.assertEqual(set(directory.iterdir()), before)
                if before:
                    directory.chmod(0o700)
                else:
                    directory.rmdir()
            first = run()
            self.assertIn(cold, first.stderr)
            if os.name == "posix":
                self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
            self.assertTrue((directory / f"{mode}-v1.sqlite3").is_file())
            second = run()
            self.assertIn(warm, second.stderr)
            if os.name == "posix":
                directory.chmod(0o755)
                self.assertIn(cold, run().stderr)
                directory.chmod(0o700)
            self.assertEqual(first.stdout, disabled.stdout)
            self.assertEqual(second.stdout, first.stdout)
            self.assertIn(cold, run(ASTROGRAPH_NO_CACHE="1").stderr)
            self.assertIn(cold, run(ASTROGRAPH_CACHE_DIR=str(self.left / "cache")).stderr)
            self.assertFalse((self.left / "cache").exists())
        if os.name == "posix":
            self.assertEqual(directory.stat().st_mode & 0o777, 0o700)

    def test_registered_declarations_rebuild_the_previous_parser_cache(self):
        cache = self.left.with_name("old-parser-cache")
        cache.mkdir(mode=0o700)
        db = cache / "declarations-v1.sqlite3"
        source = '// café 🎛\r\nexport function price() { return "pære" }\r\n'.encode()
        (self.left / "item.ts").write_bytes(source)
        # Exact row emitted by the merged Oxc build at d90dedd00b69.
        previous_key = bytes.fromhex("F22884A608E2430392934A76025664FAF09B792B1F651519F6CA3397304DD4BB")
        previous_payload = b'[{"name":{"start":31,"end":36},"span":{"start":22,"end":57},"first_line":2}]'
        previous_checksum = bytes.fromhex("7763BB16DF0A350214F6E059A70AC3F2D815D0C7FEDB871B4449A750BF499AC9")
        with closing(sqlite3.connect(db)) as connection, connection:
            connection.execute(
                "CREATE TABLE declarations (key BLOB PRIMARY KEY, payload BLOB NOT NULL, "
                "checksum BLOB NOT NULL) WITHOUT ROWID"
            )
            connection.execute("INSERT INTO declarations VALUES (?, ?, ?)",
                               (previous_key, previous_payload, previous_checksum))

        expected = {"item.ts": 'function price() { return "pære" }'.encode()}
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "search_code", "arguments": {"mode": "declarations", "query": "price"}}}
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache),
                   ASTROGRAPH_INDEX_STATS="1")

        def run():
            return subprocess.run([self.binary, "serve", "--root", self.left],
                                  input=batch_requests([request]), capture_output=True,
                                  text=True, env=env, check=True, timeout=15)

        upgraded = run()
        self.assertIn("parsed=1 reused=0", upgraded.stderr)
        warm = run()
        self.assertIn("parsed=0 reused=1", warm.stderr)
        self.assertEqual(upgraded.stdout, warm.stdout)
        self.assert_indexed_scan(self.left, cache, expected)
        with closing(sqlite3.connect(db)) as connection:
            rows = {key: (payload, checksum) for key, payload, checksum in
                    connection.execute("SELECT key, payload, checksum FROM declarations")}
        self.assertEqual(rows[previous_key], (previous_payload, previous_checksum))
        self.assertEqual(len(rows), 2)

    def test_declaration_warmup_refill(self):
        cache = self.left.with_name("refill-cache")
        cache.mkdir()
        path = self.left / "item.ts"
        original = b"function price() { return 1 }"
        sibling = original.replace(b"1", b"3")
        path.write_bytes(original)
        (self.right / path.name).write_bytes(sibling)
        args = dict(mode="declarations")
        control = search_results(self.binary, self.left, "price", [5], cache=cache, **args)
        db = cache / "declarations-v1.sqlite3"
        with sqlite3.connect(db) as conn:
            conn.execute("DELETE FROM declarations")
        with sqlite3.connect(db) as reader:
            reader.execute("BEGIN")
            reader.execute("SELECT * FROM declarations").fetchall()
            self.assertEqual(search_results(self.binary, self.left, "price", [5], cache=cache, **args), control)
            self.assertEqual(reader.execute("SELECT count(*) FROM declarations").fetchone()[0], 0)
        with sqlite3.connect(db) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM declarations").fetchone()[0], 0)
        self.assertEqual(search_results(self.binary, self.left, "price", [5], cache=cache, **args), control)
        with sqlite3.connect(db) as conn:
            self.assertGreater(conn.execute("SELECT count(*) FROM declarations").fetchone()[0], 0)
        self.assertEqual(search_results(self.binary, self.left, "price", [5], cache=cache, **args), control)
        stamp = path.stat()
        edited = original.replace(b"1", b"2")
        path.write_bytes(edited)
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assert_indexed_scan(self.left, cache, {path.name: edited})
        self.assert_indexed_scan(self.right, cache, {path.name: sibling})
        self.assertEqual(search_results(self.binary, self.left, "price", [5], **args),
                         search_results(self.binary, self.left, "price", [5], cache=cache, **args))

    def test_incremental_declarations_in_concurrent_worktrees(self):
        cache = self.left.with_name("cache")
        cache.mkdir()
        path = self.left / "item.ts"
        original = b"function price() { return 1 }"
        edited = original.replace(b"1", b"2")
        sibling = original.replace(b"1", b"3")
        self.assert_indexed_scan(self.left, cache, {})
        path.write_bytes(original)
        (self.right / path.name).write_bytes(sibling)
        with ThreadPoolExecutor(2) as pool:
            pending = [pool.submit(self.assert_indexed_scan, root, cache, {path.name: source})
                       for root, source in [(self.left, original), (self.right, sibling)]]
            for future in pending:
                future.result()
        stamp = path.stat()
        path.write_bytes(edited)
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assert_indexed_scan(self.left, cache, {path.name: edited})
        self.assert_indexed_scan(self.right, cache, {path.name: sibling})
        moved = path.rename(self.left / "moved.ts")
        self.assert_indexed_scan(self.left, cache, {moved.name: edited})
        ignore = self.left / ".gitignore"
        ignore.write_text("moved.ts\n")
        self.assert_indexed_scan(self.left, cache, {})
        ignore.unlink()
        moved.write_bytes(b"function (")
        self.assert_indexed_scan(self.left, cache, {}, "partial")
        moved.write_bytes(original)
        self.assert_indexed_scan(self.left, cache, {moved.name: original})
        moved.unlink()
        self.assert_indexed_scan(self.left, cache, {})

    @unittest.skipUnless(os.name == "posix", "requires Unix pipe failure semantics")
    def test_pipelined_undelivered_declarations_do_not_warm_the_cache(self):
        cache = self.left.with_name("cache")
        cache.mkdir()
        (self.left / "price.ts").write_text("export function price() { return 1 }")
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))
        with subprocess.Popen([self.binary, "serve", "--root", self.left],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=env) as server:
            def drive():
                initialize(server)
                # Fill stdout with replies that require no retrieval or cache work.
                for ident in range(1, 101):
                    request = dict(jsonrpc="2.0", id=ident, method="tools/list", params={})
                    server.stdin.write(json.dumps(request) + "\n")
                call = dict(jsonrpc="2.0", id=101, method="tools/call", params={
                    "name": "search_code", "arguments": {"query": "price", "mode": "declarations"}})
                server.stdin.write(json.dumps(call) + "\n")
                server.stdin.flush()
                time.sleep(0.5)
                for _ in range(12):
                    reply = json.loads(server.stdout.readline())
                    self.assertLess(reply["id"], 101)
                    self.assertIn("tools", reply["result"])
                # Leave the search response undelivered while allowing queued work to run.
                time.sleep(0.5)
                server.stdout.close()
                server.stdin.close()
                self.assertNotEqual(server.wait(timeout=5), 0)

            with ThreadPoolExecutor(max_workers=1) as pool:
                try:
                    pool.submit(drive).result(timeout=15)
                finally:
                    server.kill()
        self.assertEqual(list(cache.iterdir()), [])

    def test_index_writer_interruption_and_disposable_rebuild(self):
        cache = self.left.with_name("cache")
        cache.mkdir()
        source = b"function price() { return 4 }"
        (self.left / "item.ts").write_bytes(source)
        expected = {"item.ts": source}
        self.assert_indexed_scan(self.left, cache, expected)
        db = cache / "declarations-v1.sqlite3"
        self.assertTrue(db.is_file())
        # Hold an uncommitted exclusive SQLite transaction and terminate its owner.
        writer = """
import sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("BEGIN EXCLUSIVE")
db.execute("DELETE FROM declarations")
print("locked", flush=True)
sys.stdin.readline()
"""
        with subprocess.Popen([sys.executable, "-c", writer, db], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as child:
            try:
                self.assertEqual(child.stdout.readline().strip(), "locked")
                self.assert_indexed_scan(self.left, cache, expected)
            finally:
                child.kill()
                child.communicate(timeout=10)
        with closing(sqlite3.connect(db)) as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM declarations").fetchone(), (1,))
        self.assert_indexed_scan(self.left, cache, expected)
        db.write_bytes(b"unreadable database")
        self.assert_indexed_scan(self.left, cache, expected)
        db.unlink()
        self.assert_indexed_scan(self.left, cache, expected)
        with closing(sqlite3.connect(db)) as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM declarations").fetchone(), (1,))

    def test_killed_server_recovers_after_undelivered_cache_writes(self):
        cache = self.left.with_name("cache")
        cache.mkdir()
        path = self.left / "item.ts"
        old = b"function price() { return 1 }"
        new = old.replace(b"1", b"2")
        path.write_bytes(old)
        self.assert_indexed_scan(self.left, cache, {path.name: old})
        db = cache / "declarations-v1.sqlite3"
        with closing(sqlite3.connect(db)) as connection:
            connection.execute("BEGIN EXCLUSIVE")
            path.write_bytes(new)
            with subprocess.Popen([self.binary, "serve", "--root", self.left],
                                  env=dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache)),
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
                try:
                    initialize(child)
                    for request_id in (1, 2):
                        request = {"jsonrpc": "2.0", "id": request_id, "method": "tools/call",
                                   "params": {"name": "search_code", "arguments": {
                                       "mode": "declarations", "query": "price"}}}
                        child.stdin.write(json.dumps(request) + "\n")
                        child.stdin.flush()
                        reply = json.loads(child.stdout.readline())
                        self.assertEqual(reply["id"], request_id)
                        hit, = json.loads(reply["result"]["content"][0]["text"])
                        self.assertEqual(hit["excerpt"].encode(), new)
                finally:
                    child.kill()
                    child.communicate(timeout=10)
        self.assert_indexed_scan(self.left, cache, {path.name: new})
        with closing(sqlite3.connect(db)) as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM declarations").fetchone(), (2,))

    def test_partial_coverage_preserves_hits_and_recovers(self):
        source = self.left / "good.ts"
        gap = self.left / "gap.ts"
        for stage, expected_status, paths in [
            ("empty", "complete", []),
            ("gap", "partial", []),
            ("mixed", "partial", ["good.ts"]),
            ("repaired", "complete", ["good.ts"]),
        ]:
            with self.subTest(stage=stage):
                if stage == "gap":
                    gap.write_bytes(b"\xff")
                elif stage == "mixed":
                    source.write_text("needle")
                elif stage == "repaired":
                    gap.write_text("other")
                result, = search_results(self.binary, self.left, "needle", [10])
                self.assertEqual(result["structuredContent"]["source_coverage"], expected_status)
                content = result["content"]
                self.assertEqual([h["path"] for h in json.loads(content[0]["text"])], paths)
                if expected_status == "partial":
                    self.assertIn("partial", content[1]["text"])

    def test_permission_denied_preserves_hits_and_reports_partial(self):
        good = self.left / "good.ts"
        blocked = self.left / "blocked.ts"
        good.write_text("needle readable")
        blocked.write_text("needle restored")
        mode = blocked.stat().st_mode & 0o777
        try:
            blocked.chmod(0)
            try:
                blocked.read_bytes()
            except PermissionError:
                pass
            else:
                if os.environ.get("GITHUB_ACTIONS") == "true":
                    self.fail("Hosted runner must exercise an actual read denial")
                self.skipTest("Current filesystem credentials can read a mode-000 file")
            partial, = search_results(self.binary, self.left, "needle", [10])
            self.assertEqual(partial["structuredContent"]["source_coverage"], "partial")
            self.assertIn("partial", partial["content"][1]["text"])
            hits = json.loads(partial["content"][0]["text"])
            self.assertEqual([hit["path"] for hit in hits], ["good.ts"])
        finally:
            blocked.chmod(mode)

        repaired, = search_results(self.binary, self.left, "needle", [10])
        self.assertEqual(repaired["structuredContent"]["source_coverage"], "complete")
        hits = json.loads(repaired["content"][0]["text"])
        self.assertCountEqual([hit["path"] for hit in hits], ["good.ts", "blocked.ts"])

    def test_budget_validation_and_bounded_discovery_error(self):
        budgets = [319, True, "320", 3.5, None, 2**32, 320]
        requests = [
            {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {
                "name": "search_code", "arguments": {"query": "needle", "max_result_bytes": n}}}
            for i, n in enumerate(budgets)
        ]
        with subprocess.Popen(
            [self.binary, "serve", "--root", self.left], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, text=True, env=dict(os.environ, PATH=""),
        ) as server:
            initialize(server)
            server.stdin.write(json.dumps({"jsonrpc":"2.0","id":99,"method":"ping"}) + "\n")
            server.stdin.flush()
            self.assertEqual(json.loads(server.stdout.readline())["id"], 99)
            self.left.rename(self.left.with_name("moved"))
            output, _ = server.communicate(
                "".join(json.dumps(row) + "\n" for row in requests), timeout=15)
            self.assertEqual(server.returncode, 0)
        responses = [json.loads(line) for line in output.splitlines()]
        self.assertEqual([r["id"] for r in responses], list(range(len(budgets))))
        for response in responses[:-1]:
            self.assertEqual(response["error"]["code"], -32602)
        error = responses[-1]["result"]
        self.assertIs(error["isError"], True)
        self.assertLessEqual(len(json.dumps(error, separators=(",", ":")).encode()), 320)

    def test_serialized_result_budget(self):
        source = ('// needle 🍐 "quoted" \\ ' * 24 + '\r\n').encode()
        for name in ["a.ts", "b.ts"]:
            (self.left / name).write_bytes(source)
        (self.left / "gap.ts").write_bytes(b"\xff")

        def call(budget=None):
            args = {} if budget is None else {"max_result_bytes": budget}
            result, = search_results(self.binary, self.left, "needle", [10], **args)
            return result

        def size(result):
            return len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())

        full = call()
        total = size(full)
        self.assertEqual(call(total), full)
        self.assertEqual(call(total + 1), full)
        rows = json.loads(full["content"][0]["text"])
        self.assertEqual([hit["path"] for hit in rows], ["a.ts", "b.ts"])
        for ceiling, count in [(total - 1, 1), (320, 0)]:
            result = call(ceiling)
            self.assertLessEqual(size(result), ceiling)
            self.assertEqual(json.loads(result["content"][0]["text"]), rows[:count])
            self.assertEqual(result["structuredContent"]["source_coverage"], "partial")
            self.assertIs(result["structuredContent"]["budget_truncated"], True)
            self.assertGreater(len(result["content"]), 1)

    def test_byte_offsets_select_the_exact_excerpt(self):
        prefix = ("// før 🍐\r\n" * 12).encode()
        excerpt = "// unique 梨\r\n// café".encode()
        path = self.left / "range.ts"
        path.write_bytes(prefix + excerpt)
        hits, = searches(self.binary, self.left, "unique", [1])
        hit, = hits
        self.assertEqual((hit["start_line"], hit["end_line"]), (13, 14))
        start, end = hit["start_byte"], hit["end_byte"]
        self.assertEqual((start, end), (len(prefix), len(prefix + excerpt)))
        self.assertEqual(path.read_bytes()[start:end], hit["excerpt"].encode())
        self.assertEqual(hit["excerpt"].encode(), excerpt)

    def test_discovery_is_independent_of_project_layout_and_language(self):
        # Each input lives in a different layout; the server receives only the checkout root.
        layouts = [
            "packages/checkout UI/widgets/écran.TSX",
            "services/inventory/Web/Client/Components/panel.mts",
            "unusual folder/页.ts",
        ]
        for rel in layouts:
            file = self.left / rel
            file.parent.mkdir(parents=True)
            file.write_text("export function activateProbe() { return 42 }", encoding="utf-8")
        result, = search_results(self.binary, self.left, "activateProbe", [10], mode="declarations")
        hits = json.loads(result["content"][0]["text"])
        self.assertEqual({hit["path"] for hit in hits}, set(layouts))
        candidates = ["backend/audit/log.rs", "python/handlers.py", "ops/build/Dockerfile"]
        for rel in candidates:
            file = self.left / rel
            file.parent.mkdir(parents=True)
            file.write_text("auditsentinel", encoding="utf-8")
            result, = search_results(self.binary, self.left, "auditsentinel", [10],
                                     include="**/" + file.name)
            self.assertEqual([h["path"] for h in json.loads(result["content"][0]["text"])], [rel])

        result, = search_results(self.binary, self.left, "auditsentinel", [10])
        self.assertEqual({h["path"] for h in json.loads(result["content"][0]["text"])},
                         {"python/handlers.py", "backend/audit/log.rs"})

        (self.left / ".ignore").write_text("secret.rs\n", encoding="utf-8")
        (self.left / "secret.rs").write_text("auditsentinel", encoding="utf-8")
        (self.right / "outside.rs").write_text("auditsentinel", encoding="utf-8")
        (self.left / "linked.rs").symlink_to(self.right / "outside.rs")
        result, = search_results(self.binary, self.left, "auditsentinel", [10], include="**/*.rs")
        self.assertEqual([h["path"] for h in json.loads(result["content"][0]["text"])],
                         ["backend/audit/log.rs"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "requires a filesystem with byte filenames")
    def test_non_utf8_path_reports_partial(self):
        with open(os.fsencode(self.left) + b"/bad-\xff.ts", "wb") as source:
            source.write(b"export const needle = 1")
        result, = search_results(self.binary, self.left, "needle", [5])
        self.assertEqual(result["structuredContent"]["source_coverage"], "partial")

    def test_checkout_isolation_and_tied_hit_limits(self):
        names = [f"{letter}.ts" for letter in "abcdefghijk"]
        for root, order in [(self.left, reversed(names)), (self.right, names)]:
            for name in order:
                (root / name).write_bytes(f"// needle {root.name}\r\n".encode())
        (self.left / "0-outside.ts").symlink_to(self.right / "a.ts")
        outside_hits, = searches(self.binary, self.left, "right", [10])
        self.assertEqual(outside_hits, [])
        limits = [1, 2, 3, 10, 2]
        for root in [self.left, self.right]:
            for limit, hits in zip(limits, searches(self.binary, root, "needle", limits)):
                with self.subTest(root=root.name, limit=limit):
                    self.assertEqual([h["path"] for h in hits], names[:limit])
                    for hit in hits:
                        self.assertEqual(hit["excerpt"], f"// needle {root.name}\r\n")
        (self.left / "a.ts").unlink()
        for root, expected in [(self.left, names[1:]), (self.right, names[:10])]:
            hits, = searches(self.binary, root, "needle", [10])
            self.assertEqual([h["path"] for h in hits], expected)

    def test_long_native_paths_preserve_source_identity(self):
        relative = Path(*["module-" + "x" * 39] * 5, "子 component", "Case.ts")
        payloads = {self.left: "// café\r\nneedle left\r\n".encode(),
                    self.right: "// 梨\nneedle right\n".encode()}
        for root, payload in payloads.items():
            file = root / relative
            self.assertGreater(len(str(file)), 260)
            file.parent.mkdir(parents=True)
            file.write_bytes(payload)
            # On case-sensitive volumes this is a distinct eligible file.
            alternate = file.with_name("case.ts")
            if not alternate.exists():
                alternate.write_bytes(b"needle different case\n")
                self.assertFalse(alternate.samefile(file))
                self.assertNotEqual(alternate.read_bytes(), file.read_bytes())
                case_result, = search_results(self.binary, root, "needle", [1],
                                               mode="occurrences", path=str(relative.with_name("case.ts")))
                case_hit, = json.loads(case_result["content"][0]["text"])
                self.assertEqual(case_hit["excerpt"].encode(), alternate.read_bytes())
                print(f"case volume={root.name} distinct=true", flush=True)
            else:
                self.assertTrue(alternate.samefile(file))
                print(f"case volume={root.name} distinct=false", flush=True)
        for root, expected in payloads.items():
            with self.subTest(root=root.name):
                result, = search_results(self.binary, root, "needle", [1],
                                         mode="occurrences", path=relative.as_posix(), max_result_bytes=1200)
                self.assertEqual(result["structuredContent"]["source_coverage"], "complete")
                hit, = json.loads(result["content"][0]["text"])
                self.assertEqual(hit["path"], relative.as_posix())
                self.assertTrue((root / hit["path"]).samefile(root / relative))
                self.assertEqual((hit["start_byte"], hit["end_byte"]), (0, len(expected)))
                self.assertEqual(hit["excerpt"].encode(), expected)
                size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())
                self.assertLessEqual(size, 1200)
                print(f"long-path root={root.name} sha256={hashlib.sha256(expected).hexdigest()} "
                      f"offsets={hit['start_byte']}:{hit['end_byte']} "
                      f"coverage={result['structuredContent']['source_coverage']} "
                      f"bytes={size} budget=1200", flush=True)

    def test_excerpt_size_boundary_counts_utf8_bytes(self):
        prefix = "// boundary 🍐 ".encode()
        for size in [4095, 4096, 4097]:
            with self.subTest(size=size):
                payload = prefix + b"x" * (size - len(prefix))
                (self.left / "budget.ts").write_bytes(payload)
                hits, = searches(self.binary, self.left, "boundary", [1])
                expected = [payload] if size <= 4096 else []
                self.assertEqual([hit["excerpt"].encode() for hit in hits], expected)


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from retrieval_evidence import RetrievalEvidenceTests
from test_overloads import OverloadTests
from test_dotted_imports import DottedImportTests
from test_file_outline import FileOutlineTests
from test_directory_outline import DirectoryOutlineTests
from test_semantic_references import SemanticReferencesTests
from test_verified_call_path import VerifiedCallPathTests
from test_verified_call_impact import VerifiedCallImpactTests

if __name__ == "__main__":
    ZeroConfigTests.binary = Path(sys.argv[1]).resolve()
    RetrievalEvidenceTests.binary = Path(sys.argv[1]).resolve()
    OverloadTests.binary = Path(sys.argv[1]).resolve()
    DottedImportTests.binary = Path(sys.argv[1]).resolve()
    FileOutlineTests.binary = Path(sys.argv[1]).resolve()
    DirectoryOutlineTests.binary = FileOutlineTests.binary
    SemanticReferencesTests.binary = FileOutlineTests.binary
    VerifiedCallPathTests.binary = Path(sys.argv[1]).resolve()
    VerifiedCallImpactTests.binary = FileOutlineTests.binary
    unittest.main(argv=[sys.argv[0], *sys.argv[2:]])
