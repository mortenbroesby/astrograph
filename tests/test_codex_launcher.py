"""Run fast launcher tests, or use --live BINARY CODEX for the installed-client replay."""
import json
import os
from pathlib import Path
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest import mock


LAUNCHER = Path(__file__).resolve().parents[1] / "bin/astrograph-codex"


class LauncherTest(unittest.TestCase):
    def test_installed_launcher_config_and_forwarding(self):
        with tempfile.TemporaryDirectory(prefix="launcher test ") as directory:
            root = Path(directory)
            installed = root / "installed bin"
            checkout = root / "checkout space"
            installed.mkdir()
            checkout.mkdir()
            launcher = installed / "astrograph-codex"
            shutil.copy2(LAUNCHER, launcher)
            binary = installed / "astrograph-local"
            binary.write_text("#!/bin/sh\nexit 0\n")
            binary.chmod(0o755)
            for forwarded in (["-m", "model name"], ["exec", "--json", "prompt text"]):
                with self.subTest(forwarded=forwarded):
                    with mock.patch("sys.argv", [str(launcher), str(checkout), *forwarded]), \
                         mock.patch("os.chdir") as chdir, mock.patch("os.execvp") as execvp:
                        runpy.run_path(str(launcher), run_name="__main__")
                    chdir.assert_called_once_with(checkout.resolve())
                    executable, argv = execvp.call_args.args
                    self.assertEqual(executable, "codex")
                    self.assertEqual(argv[0], "codex")
                    args = argv[1:]
                    index = 1 if forwarded[0] == "exec" else 0
                    self.assertEqual(args[index], "-c")
                    config = tomllib.loads(args[index + 1])["mcp_servers"]["astrograph"]
                    self.assertEqual(config["command"], str(binary.resolve()))
                    self.assertEqual(config["args"], ["serve", "--root", str(checkout.resolve())])
                    self.assertEqual(config["enabled_tools"], ["search_code", "read_selected", "follow_import", "get_call_hierarchy", "read_source", "find_declaration", "outline_file", "outline_directory", "find_references", "trace_call_path", "find_call_impact"])
                    self.assertEqual(config["disabled_tools"], [])
                    self.assertEqual(args[:index] + args[index + 2:], forwarded)


IMPORT = b"import { target as local } from './game';"
DECLARATION = b"function target() { return 7; }"
BASE_TOOLS = {"search_code", "read_selected", "follow_import", "get_call_hierarchy", "read_source",
              "find_declaration", "outline_file", "find_references", "trace_call_path"}


def check_endpoint(row, checkout, path, snippet):
    data = (checkout / path).read_bytes()
    start = data.index(snippet)
    end = start + len(snippet)
    expected = (path, start, end, 1 + data[:start].count(b"\n"),
                1 + data[:end - 1].count(b"\n"), snippet.decode())
    observed = tuple(row[key] for key in
                     ("path", "start_byte", "end_byte", "start_line", "end_line", "excerpt"))
    if observed != expected:
        raise AssertionError((observed, expected))


def probe(launcher, checkout, runtime, previous):
    runtime.mkdir()
    args = [launcher, checkout]
    if previous:
        # Replay the contract base's installed policy in a fresh client.
        args.extend(["-c", "mcp_servers.astrograph.enabled_tools=" + json.dumps(sorted(BASE_TOOLS))])
    args.extend(["app-server", "--stdio"])
    env = dict(PATH=os.pathsep.join([str(launcher.parent), os.environ["PATH"]]),
               HOME=str(runtime), CODEX_HOME=str(runtime), ASTROGRAPH_NO_CACHE="1")
    process = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                               env=env, start_new_session=True)

    def send(message):
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()

    def ask(number, method, params):
        send(dict(id=number, method=method, params=params))
        for line in process.stdout:
            reply = json.loads(line)
            if reply.get("id") == number:
                if "error" in reply:
                    raise RuntimeError(method, reply["error"])
                return reply["result"]
        raise RuntimeError(f"Codex exited while waiting for {method}")

    def deadline(*_):
        raise TimeoutError("Codex app-server replay exceeded 90 seconds")

    previous_handler = signal.signal(signal.SIGALRM, deadline)
    signal.alarm(90)
    try:
        ask(1, "initialize", dict(clientInfo=dict(name="astrograph-replay", version="1"),
                                  capabilities=dict(experimentalApi=True)))
        send(dict(method="initialized"))
        thread = ask(2, "thread/start", dict(cwd=str(checkout), sandbox="read-only",
                                             approvalPolicy="never", ephemeral=True))["thread"]["id"]
        inventory = ask(3, "mcpServerStatus/list", dict(threadId=thread, serverName="astrograph"))
        server, = [entry for entry in inventory["data"] if entry["name"] == "astrograph"]
        names = set(server["tools"])
        expected = BASE_TOOLS if previous else BASE_TOOLS | {"find_call_impact", "outline_directory"}
        if names != expected:
            raise AssertionError((names, expected))
        print("Codex discovered", sorted(names), flush=True)
        if previous:
            print("EXPECTED FAILURE: contract base launcher cannot discover find_call_impact")
            return
        reply = ask(30, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="outline_file", arguments=dict(path="ui.ts")))
        outline = json.loads(reply["content"][0]["text"])
        row, = outline["entries"]
        assert (outline["status"], row["name"], row["kind"], row["parent"]) == (
            "resolved", "caller", "function", None), outline
        data = (checkout / "ui.ts").read_bytes()
        declaration = b"function caller() { return local(); }"
        start = data.index(declaration)
        assert (row["start_byte"], row["end_byte"], row["start_line"], row["end_line"]) == (
            start, start + len(declaration), 3, 3), row
        reply = ask(31, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="read_source", arguments=dict(path=row["path"],
                        start_line=row["start_line"], end_line=row["end_line"])))
        opened = json.loads(reply["content"][0]["text"])
        check_endpoint(opened, checkout, "ui.ts", b"export " + declaration + b"\r\n")
        print("PASS installed Codex outline_file discovered caller and opened its exact source")
        if not previous:
            directory = checkout / "browse"
            directory.mkdir()
            declarations = {
                "browse/one.ts": ("// 梨\r\n".encode() + b'class Alpha { same() { return 1; } }\r\n',
                                  b'same() { return 1; }', "Alpha"),
                "browse/two.py": ("# café\r\n".encode() + b'class Beta:\r\n    def same(self): return 2\r\n',
                                  b'def same(self): return 2', "Beta"),
            }
            for path, (data, _, _) in declarations.items():
                (checkout / path).write_bytes(data)
            for number, selection in ((300, "browse"), (310, ".")):
                reply = ask(number, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                            tool="outline_directory", arguments=dict(path=selection)))
                outline = json.loads(reply["content"][0]["text"])
                assert outline["source_coverage"] == "complete", outline
                methods = [row for row in outline["entries"] if row["name"] == "same"]
                assert [row["path"] for row in methods] == list(declarations), outline
                for offset, row in enumerate(methods, 1):
                    data, text, parent = declarations[row["path"]]
                    start = data.index(text)
                    assert (row["kind"], row["parent"], row["start_byte"], row["end_byte"]) == (
                        "method", parent, start, start + len(text)), row
                    reply = ask(number + offset, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                                tool="read_source", arguments=dict(path=row["path"],
                                    start_line=row["start_line"], end_line=row["end_line"])))
                    opened = json.loads(reply["content"][0]["text"])
                    expected = b"".join(data.splitlines(keepends=True)[row["start_line"]-1:row["end_line"]])
                    assert opened["excerpt"].encode() == expected, opened
            print("PASS installed Codex outlined mixed-language directory and root, then opened both same-name methods")
        # Exercise installed-client discovery and retrieval through app-server,
        # without sending a provider inference request.
        labels = json.loads((LAUNCHER.parents[1] /
                             "openspec/changes/archive/2026-12-06-python-symbol-search/cases.json").read_text())
        data = labels["fixture"].encode()
        (checkout / "billing.py").write_bytes(data)
        for number, tool, arguments in (
                (400, "search_code", dict(query="settle_order", mode="declarations")),
                (410, "find_declaration", dict(path="billing.py", name="settle_order"))):
            reply = ask(number, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                        tool=tool, arguments=arguments))
            value = reply.get("structuredContent") if tool == "search_code" else None
            value = value or json.loads(reply["content"][0]["text"])
            assert value["match_count"] == 2 and value["source_coverage"] == "complete", value
            assert [row["parent"] for row in value["hits"]] == ["Alpha", "Beta"], value
            for row, owner in zip(value["hits"], ("Alpha", "Beta"), strict=True):
                label = labels["labelled_methods"][owner]
                assert row["path"] == "billing.py", row
                assert all(row[key] == expected for key, expected in label.items()), row
                assert row["excerpt"].encode() == data[label["start_byte"]:label["end_byte"]], row
            beta = value["hits"][1]
            reply = ask(number + 1, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                        tool="read_source", arguments=dict(path=beta["path"],
                            start_line=beta["start_line"], end_line=beta["end_line"])))
            opened = json.loads(reply["content"][0]["text"])
            check_endpoint(opened, checkout, "billing.py", b'    def settle_order(self):\r\n        return "beta"\r\n')
        print("PASS installed Codex found both Python owners by exact name and literal file, then reopened Beta")
        reply = ask(32, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="find_references", arguments=dict(repo=str(checkout),
                        symbol_id="game.ts::target#function")))
        references = json.loads(reply["content"][0]["text"])
        row, = references["references"]
        assert row["kind"] == "imported", row
        data = (checkout / "ui.ts").read_bytes()
        start = data.index(b"local();")
        assert row["site"] == dict(path="ui.ts", start_byte=start, end_byte=start + 5,
                                   start_line=3, end_line=3, excerpt="local"), row
        check_endpoint(row["import"], checkout, "ui.ts", IMPORT)
        check_endpoint(references["source"], checkout, "game.ts", DECLARATION)
        reply = ask(33, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="read_source", arguments=dict(path=row["site"]["path"],
                        start_line=row["site"]["start_line"], end_line=row["site"]["end_line"])))
        check_endpoint(json.loads(reply["content"][0]["text"]), checkout, "ui.ts", b"export " + declaration + b"\r\n")
        print("PASS installed Codex find_references discovered an imported use and opened its exact current source")
        reply = ask(4, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="follow_import", arguments=dict(path="ui.ts", name="local")))
        result = json.loads(reply["content"][0]["text"])
        if (result["status"], result["kind"]) != ("resolved", "import"):
            raise AssertionError(result)
        check_endpoint(result["import"], checkout, "ui.ts", IMPORT)
        check_endpoint(result["destination"], checkout, "game.ts", DECLARATION)
        print("PASS installed Codex follow_import resolved both exact source endpoints")
        def outgoing(number, path, text):
            reply = ask(number, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                        tool="find_declaration", arguments=dict(path="ui.ts", name="caller")))
            result = json.loads(reply["content"][0]["text"])
            hit, = result["hits"]
            check_endpoint(hit, checkout, "ui.ts", text)
            reply = ask(number + 1, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                        tool="get_call_hierarchy", arguments=dict(repo=str(checkout),
                        symbol_id="ui.ts::caller#function", direction="callees")))
            result = json.loads(reply["content"][0]["text"])
            check_endpoint(result["source"], checkout, "ui.ts", text)
            row, = result["callees"]
            assert row["status"] == "resolved", row
            check_endpoint(row["call_site"], checkout, "ui.ts", b"local()")
            check_endpoint(row["destination"], checkout, path, DECLARATION)

        # Exercise impact discovery without supplying an upstream endpoint.
        for number, peer in ((60, "game"), (80, "next")):
            source = checkout / "ui.ts"
            source.write_bytes(source.read_bytes().replace(b"'./game'", f"'./{peer}'".encode()))
            reply = ask(number, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                        tool="find_call_impact", arguments=dict(repo=str(checkout),
                            symbol_id=f"{peer}.ts::target#function")))
            impact = json.loads(reply["content"][0]["text"])
            assert impact["coverage"] == "supported_subset", impact
            assert [r["caller_id"] for r in impact["callers"]] == [
                "ui.ts::caller#function", "entry.ts::entry#function"], impact
            assert [r["hop_count"] for r in impact["callers"]] == [1, 2], impact
            endpoints = [e for route in impact["callers"] for hop in route["path"]
                         for e in (hop["source"], hop["call_site"], hop["destination"])]
            for offset, endpoint in enumerate(endpoints, 1):
                data = (checkout / endpoint["path"]).read_bytes()
                assert data[endpoint["start_byte"]:endpoint["end_byte"]] == endpoint["excerpt"].encode()
                opened = ask(number + offset, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="read_source", arguments=dict(path=endpoint["path"],
                        start_line=endpoint["start_line"], end_line=endpoint["end_line"])))
                expected = b"".join(data.splitlines(keepends=True)[endpoint["start_line"] - 1:endpoint["end_line"]])
                assert json.loads(opened["content"][0]["text"])["excerpt"].encode() == expected
            check_endpoint(impact["callers"][0]["path"][0]["destination"], checkout, f"{peer}.ts", DECLARATION)
            other = "next" if peer == "game" else "game"
            reply = ask(number + 10, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                        tool="find_call_impact", arguments=dict(repo=str(checkout),
                            symbol_id=f"{other}.ts::target#function")))
            assert json.loads(reply["content"][0]["text"])["callers"] == []
        source.write_bytes(source.read_bytes().replace(b"'./next'", b"'./game'"))
        print("PASS installed Codex find_call_impact discovered both upstream callers and opened exact evidence before and after retarget")
        # Exercise the installed client's new path and open every exact endpoint.
        for number, peer in ((40, "game"), (50, "next")):
            source = checkout / "ui.ts"
            source.write_bytes(source.read_bytes().replace(b"'./game'", f"'./{peer}'".encode()))
            reply = ask(number, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                        tool="trace_call_path", arguments=dict(repo=str(checkout),
                        source_symbol_id="entry.ts::entry#function", target_symbol_id=f"{peer}.ts::target#function")))
            value = json.loads(reply["content"][0]["text"])
            assert (value["status"], value["hop_count"]) == ("verified", 2), value
            first, row = value["path"]
            check_endpoint(first["source"], checkout, "entry.ts", b"function entry() { return caller(); }")
            check_endpoint(first["call_site"], checkout, "entry.ts", b"caller()")
            check_endpoint(row["call_site"], checkout, "ui.ts", b"local()")
            check_endpoint(row["destination"], checkout, f"{peer}.ts", DECLARATION)
            for offset, endpoint in enumerate([e for hop in value["path"] for e in (hop["source"], hop["call_site"], hop["destination"])], 1):
                opened = ask(number + offset, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="read_source", arguments=dict(path=endpoint["path"],
                        start_line=endpoint["start_line"], end_line=endpoint["end_line"])))
                data = (checkout / endpoint["path"]).read_bytes()
                expected = b"".join(data.splitlines(keepends=True)[endpoint["start_line"] - 1:endpoint["end_line"]])
                assert json.loads(opened["content"][0]["text"])["excerpt"].encode() == expected
        source.write_bytes(source.read_bytes().replace(b"'./next'", b"'./game'"))
        print("PASS installed Codex trace_call_path discovered and opened current path evidence before and after retarget")
        outgoing(20, "game.ts", b"function caller() { return local(); }")
        print("PASS installed Codex find_declaration and outgoing exact endpoints")
        source = checkout / "ui.ts"
        source.write_bytes(source.read_bytes().replace(b"'./game'", b"'./next'"))
        outgoing(22, "next.ts", b"function caller() { return local(); }")
        print("PASS installed Codex declaration and outgoing follow current edited source")
        source.write_bytes(source.read_bytes().replace(b"'./next'", b"'./game'"))
        reply = ask(5, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="get_call_hierarchy", arguments=dict(repo=str(checkout),
                    symbol_id="game.ts::target#function", direction="callers", depth=1, format="json")))
        result = json.loads(reply["content"][0]["text"])
        assert result["coverage"] == "supported_subset" and result["limits"], result
        caller, = result["callers"]
        assert (caller["id"], caller["name"], caller["file"], caller["call_lines"]) == (
            "ui.ts::caller#function", "caller", "ui.ts", [3]), caller
        site, = caller["call_sites"]
        check_endpoint(site, checkout, "ui.ts", b"local()")
        source = checkout / "ui.ts"
        source.write_bytes(source.read_bytes().replace(b"return local()", b"return 7"))
        reply = ask(6, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="get_call_hierarchy", arguments=dict(repo=str(checkout),
                    symbol_id="game.ts::target#function")))
        result = json.loads(reply["content"][0]["text"])
        assert result["callers"] == [] and result["direct_caller_count"] == 0, result
        reply = ask(34, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="find_references", arguments=dict(repo=str(checkout),
                        symbol_id="game.ts::target#function")))
        assert json.loads(reply["content"][0]["text"])["references"] == []
        print("PASS installed Codex caller lookup cited exact bytes and dropped a redirected call in the same server")
        reply = ask(7, "mcpServer/tool/call", dict(threadId=thread, server="astrograph",
                    tool="read_source", arguments=dict(path="ui.ts", start_line=2, end_line=3)))
        result = json.loads(reply["content"][0]["text"])
        assert result["status"] == "current", result
        check_endpoint(result, checkout, "ui.ts",
                       IMPORT + b"\r\nexport function caller() { return 7; }\r\n")
        print("PASS installed Codex range read cited the edited source bytes")
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_handler)
        try:
            process.stdin.close()
        except BrokenPipeError:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)
        finally:
            process.stdout.close()


def live(binary, codex):
    with tempfile.TemporaryDirectory(prefix="astrograph launcher ") as tmp:
        root = Path(tmp).resolve()
        installed = root / "bin"
        installed.mkdir()
        launcher = installed / "astrograph-codex"
        shutil.copy2(LAUNCHER, launcher)
        shutil.copy2(binary.resolve(strict=True), installed / "astrograph-local")
        (installed / "codex").symlink_to(codex.resolve(strict=True))
        checkout = root / "checkout"
        subprocess.run(["git", "init", "-q", str(checkout)], check=True)
        prefix = "// café\r\n".encode()
        (checkout / "ui.ts").write_bytes(prefix + IMPORT + b"\r\nexport function caller() { return local(); }\r\n")
        (checkout / "game.ts").write_bytes(prefix + b"export " + DECLARATION + b"\r\n")
        (checkout / "next.ts").write_bytes(prefix + b"// redirected destination\r\nexport " + DECLARATION + b"\r\n")
        (checkout / "entry.ts").write_bytes(b"import { caller } from './ui';\nexport function entry() { return caller(); }\n")
        probe(launcher, checkout, root / "previous", previous=True)
        probe(launcher, checkout, root / "current", previous=False)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--live"]:
        if len(sys.argv) != 4:
            sys.exit("usage: test_codex_launcher.py --live BINARY CODEX")
        live(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        unittest.main()
