"""Replay the original rmcp comparison fixture against the shipped server.

The source and request fixture predates the SDK migration. Keep its source
bytes and request order stable to reveal protocol and source-evidence regressions.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading


LIB = "export function trialMarker() { return 'cedar'; }\r\n"
MAIN = "import { trialMarker as localMarker } from './lib';\nexport function evaluateTrial() { return localMarker(); }\n"
VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25", "2099-01-01")


def fixture(root):
    (root / "lib.ts").write_bytes(LIB.encode())
    (root / "main.ts").write_bytes(MAIN.encode())


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


class Session:
    def __init__(self, process):
        self.process = process
        self.responses = queue.Queue()
        self.lines = 0
        self.ident = 0
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.process.stdout:
            self.lines += 1
            self.responses.put(line)
        self.responses.put(None)

    def send(self, message):
        self.process.stdin.write(compact(dict(jsonrpc="2.0", **message)) + b"\n")
        self.process.stdin.flush()

    def call(self, method, params):
        self.ident += 1
        self.send(dict(id=self.ident, method=method, params=params))
        line = self.responses.get(timeout=10)
        assert line is not None, f"EOF before {method}"
        message = json.loads(line)
        assert message.pop("id") == self.ident and message.pop("jsonrpc") == "2.0"
        return message

    def tool(self, tool_name, **arguments):
        return self.call("tools/call", dict(name=tool_name, arguments=arguments))

    def initialize(self, version):
        reply = self.call("initialize", dict(protocolVersion=version, capabilities={},
                          clientInfo={"name": "trial", "version": "1"}))
        self.send(dict(method="notifications/initialized"))
        return reply["result"]


@contextmanager
def session(binary, root, cache=None):
    environment = dict(os.environ, ASTROGRAPH_NO_CACHE="1")
    if cache is not None:
        environment.update(ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))
    with tempfile.TemporaryFile() as stderr, subprocess.Popen(
        [binary, "serve", "--root", str(root)], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=stderr, env=environment,
    ) as process:
        client = Session(process)
        try:
            yield client
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            client.reader.join(timeout=5)
            stderr.seek(0)
            assert process.returncode == 0 and not stderr.read(), "unexpected exit or stderr"
            assert client.lines == client.ident, "unsolicited stdout"


def exercise(binary, root):
    fixture(root)
    out = {}
    for version in VERSIONS:
        with session(binary, root) as client:
            out[version] = client.initialize(version)["protocolVersion"]
    with session(binary, root) as client:
        client.initialize("2025-06-18")
        tools = client.call("tools/list", {})["result"]["tools"]
        out["schemas"] = {tool["name"]: tool for tool in tools}
        out["ping"] = client.call("ping", {})
        for label, arguments in {
            "default": {}, "compact": {"format": "compact"}, "tight": {"max_result_bytes": 320},
            "invalid-budget": {"max_result_bytes": 319}, "blank": {"query": " "},
            "extra": {"unexpected": True}, "overflow": {"limit": 11}, "empty": {"query": "zzzAbsent"},
            "occurrences": {"mode": "occurrences", "path": "lib.ts"},
            "explicit-null": {"max_result_bytes": None},
            "compact-budget": {"format": "compact", "max_result_bytes": 320},
            "bad-glob": {"include": "["}, "overlong-query": {"query": "x" * 513},
        }.items():
            out[label] = client.tool("search_code", **({"query": "trialMarker"} | arguments))
        boundary = len(compact(out["default"]["result"]))
        for label, budget in [("exact-fit", boundary), ("one-under", boundary - 1)]:
            out[label] = client.tool("search_code", query="trialMarker", max_result_bytes=budget)
        for label in ("default", "compact", "tight", "empty", "occurrences",
                      "compact-budget", "exact-fit", "one-under"):
            result = out[label]["result"]
            text = result["content"][0]["text"]
            structured = result["structuredContent"]
            if text.startswith("#MUNCH/1 "):
                assert structured["packed_hits"] == text and "hits" not in structured
            else:
                assert structured["hits"] == json.loads(text) and "packed_hits" not in structured
        assert out["exact-fit"]["result"] == out["default"]["result"]
        assert out["one-under"]["result"]["structuredContent"]["budget_truncated"] is True
        for label, budget in (("tight", 320), ("compact-budget", 320),
                              ("exact-fit", boundary), ("one-under", boundary - 1)):
            assert len(compact(out[label]["result"])) <= budget
        client.send(dict(method="notifications/cancelled", params={"requestId": 12345, "reason": "completed"}))
        out["after-cancellation"] = client.call("ping", {})
        for label, tool, args in [
            ("unknown", "unknown", {}), ("follow", "follow_import", {"name": "localMarker", "path": "main.ts"}),
            ("invalid-handle", "read_selected", {"handle": "unknown"}),
        ]:
            out[label] = client.tool(tool, **args)
        selection = client.tool("search_code", query="trialMarker", mode="selections")["result"]
        hits = json.loads(selection["content"][0]["text"])
        structured = selection["structuredContent"]
        assert structured["hits"] == hits, "structured selection rows differ from text"
        handle = hits[0].pop("handle")
        # Handles are fresh per session. Verify both renderings before excluding
        # them from the deterministic fixture.
        out["selected"] = dict(hits=hits, coverage={k: v for k, v in structured.items() if k != "hits"})
        out["read"] = client.tool("read_selected", handle=handle)
        (root / "lib.ts").write_bytes(LIB.replace("cedar", "elm").encode())
        out["stale"] = client.tool("read_selected", handle=handle)
    (root / "broken.ts").write_bytes(b"function (")
    with session(binary, root) as client:
        client.initialize("2025-06-18")
        out["partial"] = client.tool("search_code", query="trialMarker", mode="declarations")
    (root / "broken.ts").unlink()
    with tempfile.TemporaryDirectory() as cache:
        with session(binary, root, cache) as client:
            client.initialize("2025-06-18")
            client.tool("search_code", query="trialMarker", mode="declarations")
        out["warmup"] = (Path(cache) / "declarations-v1.sqlite3").is_file()
    return out


def check_csharp_declarations(binary, root):
    method = ("void Read() { /* " + "x" * 280 + " */ }").encode()
    source = b"// moon: " + "🌙".encode() + b"\r\nclass Outer { class Inner { " + method + (
        b" } }\r\nclass Other { " + method + b" }\r\n"
    )
    (root / "Catalog.cs").write_bytes(source)
    (root / "Broken.cs").write_text("class Broken { void Read( { }", encoding="utf-8")
    first = source.index(method)
    second = source.index(method, first + len(method))
    expected = [("Inner", first, first + len(method)), ("Other", second, second + len(method))]

    def inspect(lookup):
        full = lookup("Catalog.cs", "Read", 4000)
        assert full["status"] == "ambiguous" and full["match_count"] == 2, full
        hits = full["hits"]
        assert [(hit["parent"], hit["start_byte"], hit["end_byte"]) for hit in hits] == expected
        assert all(hit["excerpt"].encode() == method for hit in hits)
        limited = lookup("Catalog.cs", "Read", 320)
        assert limited["match_count"] == 2 and limited["hits_omitted"], limited
        assert not limited["hits"], limited
        assert lookup("Catalog.cs", "read", 4000)["status"] == "missing"
        invalid = lookup("Broken.cs", "Read", 4000)
        assert invalid["status"] == "unresolved" and invalid["source_coverage"] == "partial"

    def cli(path, name, budget):
        reply = subprocess.check_output(
            [binary, "find-declaration", path, name, "--root", str(root),
             "--max-result-bytes", str(budget)],
            env=dict(os.environ, ASTROGRAPH_NO_CACHE="1"),
        )
        assert len(reply.rstrip(b"\n")) <= budget
        return json.loads(reply)

    inspect(cli)
    with session(binary, root) as client:
        client.initialize("2025-06-18")

        def mcp(path, name, budget):
            reply = client.tool("find_declaration", path=path, name=name, max_result_bytes=budget)
            result = reply["result"]
            assert not result.get("isError"), result
            assert len(compact(result)) <= budget
            return json.loads(result["content"][0]["text"])

        inspect(mcp)


def check_contract(binary):
    checkout = Path(__file__).resolve().parents[2]
    oracle = checkout / "benchmarks/rmcp-trial/native-contract.json"
    expected = json.loads(oracle.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as directory:
        actual = exercise(binary.resolve(strict=True), Path(directory).resolve())
    # Check the new tool independently and keep the prior protocol observations frozen.
    range_tool = actual["schemas"].pop("read_source")
    assert range_tool["annotations"]["readOnlyHint"] is True
    assert range_tool["inputSchema"] == {
        "type": "object",
        "properties": {
            "path": {"type": "string", "minLength": 1, "maxLength": 512},
            "start_line": {"type": "integer", "minimum": 1},
            "end_line": {"type": "integer", "minimum": 1},
            "include": {
                "type": "string",
                "minLength": 1,
                "maxLength": 512,
                "description": "Optional checkout-relative glob selecting additional text formats; ignore and symlink rules still apply.",
            },
            "max_result_bytes": {"type": "integer", "minimum": 320, "maximum": 4294967295},
        },
        "required": ["path", "start_line", "end_line"],
        "additionalProperties": False,
    }
    declaration_tool = actual["schemas"].pop("find_declaration")
    assert declaration_tool["description"] == 'Find a case-sensitive declared source name in one literal checkout-relative JavaScript, TypeScript, C# or Python file within the registered extractor subset. C# supports classes and direct methods, including nested classes. Python supports top-level functions/classes and direct named class methods, and excludes nested definitions. Both report the owning class for methods. Returns current exact source, missing, ambiguous or unresolved within the existing declaration extractor scope. Counts survive bounded evidence omissions.'
    assert declaration_tool["annotations"] == range_tool["annotations"]
    assert declaration_tool["inputSchema"] == {
        "type": "object",
        "properties": {
            "path": {"type": "string", "minLength": 1, "maxLength": 512},
            "name": {"type": "string", "minLength": 1, "maxLength": 512},
            "max_result_bytes": {"type": "integer", "minimum": 320, "maximum": 4294967295},
        },
        "required": ["path", "name"],
        "additionalProperties": False,
    }
    # Both outline tools share the same exact input contract.
    for name in ("outline_file", "outline_directory"):
        outline_tool = actual["schemas"].pop(name)
        assert outline_tool["annotations"] == range_tool["annotations"]
        expected_outline_schema = {
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1, "maxLength": 512},
                "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
                "max_result_bytes": {
                    "type": "integer", "minimum": 320, "maximum": 4294967295, "default": 16384,
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        }
        if name == "outline_directory":
            expected_outline_schema["properties"]["view"] = {
                "type": "string", "enum": ["declarations", "layout"], "default": "declarations",
            }
        assert outline_tool["inputSchema"] == expected_outline_schema
    reference_tool = actual["schemas"].pop("find_references")
    assert reference_tool["annotations"] == range_tool["annotations"]
    assert reference_tool["description"] == "Find verified identifier uses of a selected current JS/TS function, including callback and value sites and supported imports. For C#, supply trusted prepared compiler evidence to find current references in the selected project. Open a returned site with read_source."
    assert reference_tool["inputSchema"] == {
        "type": "object",
        "properties": {
            "repo": {"type": "string", "minLength": 1, "maxLength": 4096},
            "symbol_id": {"type": "string", "minLength": 1, "maxLength": 1024,
                          "description": "relative/path::name#function"},
            "prepared": {"type": "string", "minLength": 1, "maxLength": 4096,
                          "description": "Absolute path to a trusted C# compiler preparation record outside the source snapshot"},
            "max_result_bytes": {"type": "integer", "minimum": 320,
                                 "maximum": 4294967295, "default": 16384},
        },
        "required": ["repo", "symbol_id"],
        "additionalProperties": False,
    }
    implementation_tool = actual["schemas"].pop("find_implementations")
    assert implementation_tool == {
        "name": "find_implementations",
        "annotations": range_tool["annotations"],
        "description": "Find verified direct class implementations of a selected current C# interface using one explicitly prepared compiler project. Returns exact interface, class declaration and direct base-list evidence, or an explicit unavailable or partial outcome. No build is run.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {"type": "string", "minLength": 1, "maxLength": 4096},
                "symbol_id": {"type": "string", "minLength": 1, "maxLength": 1024,
                              "description": "relative/path.cs::InterfaceName#interface"},
                "prepared": {"type": "string", "minLength": 1, "maxLength": 4096,
                             "description": "Absolute preparation record outside the source snapshot"},
                "max_result_bytes": {"type": "integer", "minimum": 320,
                                     "maximum": 4294967295, "default": 16384},
            },
            "required": ["repo", "symbol_id", "prepared"],
            "additionalProperties": False,
        },
    }
    path_tool = actual["schemas"].pop("trace_call_path")
    assert path_tool["annotations"] == range_tool["annotations"]
    assert path_tool["inputSchema"] == {
        "type": "object",
        "properties": {
            "repo": {"type": "string", "minLength": 1, "maxLength": 4096},
            "source_symbol_id": {"type": "string", "minLength": 1, "maxLength": 1024},
            "target_symbol_id": {"type": "string", "minLength": 1, "maxLength": 1024},
            "max_depth": {"type": "integer", "minimum": 1, "maximum": 8, "default": 4},
            "max_result_bytes": {"type": "integer", "minimum": 320,
                                 "maximum": 4294967295, "default": 16384},
        },
        "required": ["repo", "source_symbol_id", "target_symbol_id"],
        "additionalProperties": False,
    }
    impact_tool = actual["schemas"].pop("find_call_impact")
    assert impact_tool["annotations"] == range_tool["annotations"]
    assert impact_tool["description"] == "Discover upstream JS/TS callers within one or two calls of one exact current function symbol ID. Returns one deterministic shortest route per caller with exact current call-site, declaration and verified literal local workspace manifest evidence. Direct identifiers, immutable aliases, direct relative named imports and supported workspace exports only; no runtime execution proof. Unsupported relationships and analysis or response limits report partial coverage; returned routes remain whole. Open evidence with read_source."
    assert impact_tool["inputSchema"] == {
        "type": "object",
        "properties": {
            "repo": {"type": "string", "minLength": 1, "maxLength": 4096},
            "symbol_id": {"type": "string", "minLength": 1, "maxLength": 1024,
                          "description": "relative/path::name#function"},
            "max_depth": {"type": "integer", "minimum": 1, "maximum": 2, "default": 2},
            "max_result_bytes": {"type": "integer", "minimum": 320,
                                 "maximum": 4294967295, "default": 16384},
        },
        "required": ["repo", "symbol_id"],
        "additionalProperties": False,
    }
    importer_tool = actual["schemas"].pop("find_module_importers")
    assert importer_tool == {
        "name": "find_module_importers",
        "annotations": range_tool["annotations"],
        "description": "Find bounded direct named imports that resolve to a current checkout module. Supports relative TypeScript imports and verified literal installed local workspace exports, including unused bindings. Returns exact quoted import and workspace manifest evidence. Reports unresolved cases and bounded omissions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1, "maxLength": 512},
                "max_result_bytes": {"type": "integer", "minimum": 320, "maximum": 4294967295, "default": 16384},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    }
    comparison_tool = actual["schemas"].pop("compare_call_chain")
    assert comparison_tool == {
        "name": "compare_call_chain",
        "annotations": range_tool["annotations"],
        "description": "Compare one bounded, verified JS/TS call chain using same-file calls, one direct relative import, or one literal local workspace export from a uniquely selected entry between the committed local HEAD and current source. Reports exact versioned evidence for added, removed and unambiguous return redirects; coordinate-only shifts are unchanged. Baseline identity, current freshness, unsupported analysis and invalid evidence are explicit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {"type": "string", "minLength": 1, "maxLength": 4096},
                "path": {"type": "string", "minLength": 1, "maxLength": 512},
                "entry": {"type": "string", "minLength": 1, "maxLength": 512},
                "max_result_bytes": {"type": "integer", "minimum": 320, "maximum": 4294967295, "default": 16384},
            },
            "required": ["repo", "path", "entry"],
            "additionalProperties": False,
        },
    }
    changed_symbols_tool = actual["schemas"].pop("compare_changed_symbols")
    assert changed_symbols_tool == {
        "name": "compare_changed_symbols",
        "annotations": range_tool["annotations"],
        "description": "Compare supported named TypeScript and Python functions and direct Python methods in one tracked file between local HEAD and live bytes. Reports exact added, removed and modified declaration evidence, including owners, source identities, ambiguity and bounded omissions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {"type": "string", "minLength": 1, "maxLength": 4096},
                "path": {"type": "string", "minLength": 1, "maxLength": 512},
                "max_result_bytes": {"type": "integer", "minimum": 320, "maximum": 4294967295, "default": 16384},
            },
            "required": ["repo", "path"],
            "additionalProperties": False,
        },
    }
    change_impact_tool = actual["schemas"].pop("compare_change_impact")
    assert change_impact_tool == {
        "name": "compare_change_impact",
        "annotations": range_tool["annotations"],
        "description": (
            "Report changed named JS/TS functions since local HEAD with exact before/after declarations "
            "and verified caller routes up to two hops. Coverage may be partial."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {"type": "string", "minLength": 1, "maxLength": 4096},
                "max_depth": {"type": "integer", "minimum": 1, "maximum": 2, "default": 2},
                "max_result_bytes": {"type": "integer", "minimum": 320, "maximum": 4294967295, "default": 16384},
            },
            "required": ["repo"],
            "additionalProperties": False,
        },
    }
    # Freeze all incoming observations while checking the additive outgoing schema.
    hierarchy = actual["schemas"]["get_call_hierarchy"]
    prior = expected["schemas"]["get_call_hierarchy"]
    assert hierarchy["inputSchema"]["properties"]["direction"]["enum"] == ["callers", "callees"]
    assert "exact source and destination evidence" in hierarchy["description"]
    hierarchy["inputSchema"]["properties"]["direction"]["enum"] = ["callers"]
    hierarchy["description"] = prior["description"]
    # The direct import operation documents its return and omitted-body result.
    follow = expected["schemas"]["follow_import"]
    old_suffix = " together. Returns exact source or an unresolved reason."
    assert follow["description"].endswith(old_suffix)
    follow["description"] = (
        follow["description"].removesuffix(old_suffix)
        + " together, including an exact static object return when supported. "
        + "Under a byte budget, the destination excerpt may be explicitly omitted "
        + "while its location and return remain. Returns verified evidence or an unresolved reason."
    )
    # Pin the exact additive search descriptions and modes. All other schema
    # fields and frozen observations are compared below.
    search = expected["schemas"]["search_code"]
    search["description"] = 'Search source code in this checkout by keywords or identifiers. Returns ranked excerpts with relative paths, inclusive line numbers and half-open UTF-8 byte offsets. Declaration mode finds exact JavaScript, TypeScript, C# or Python declarations within the registered extractor subset; C# includes classes and their direct methods, including nested classes. Python excludes nested definitions. Both report the owning class for methods. If a result locates the component but misses the control, use occurrences in that path to find its label or handler.'
    search["inputSchema"]["properties"]["mode"]["description"] = 'Use declarations with an exact source name or symbols for ranked partial-name discovery over registered JavaScript, TypeScript and C# definitions plus Python top-level functions/classes and direct named class methods. C# includes nested classes and their direct methods. Python excludes nested definitions. Both report the owning class for methods. Selections returns compact handles for later read_selected verification. Lexical searches by keywords; occurrences finds case-sensitive literal sites in one path.'
    search["inputSchema"]["properties"]["mode"]["enum"] = ['lexical', 'declarations', 'symbols', 'selections', 'occurrences']
    search["inputSchema"]["properties"]["include"]["description"] = 'Optional checkout-relative glob, such as **/*.py or **/Dockerfile. Selects eligible text sources for lexical search or narrows supported JavaScript, TypeScript, C# and Python declaration sources. Ignore rules still apply.'
    differences = sorted(key for key in actual.keys() | expected.keys()
                         if key not in actual or key not in expected or actual[key] != expected[key])
    assert not differences, f"stdio contract differs at {differences}"
    print(f"Matched {len(expected)} frozen stdio observations")
    with tempfile.TemporaryDirectory() as directory:
        check_csharp_declarations(binary.resolve(strict=True), Path(directory).resolve())
    print("Verified bounded C# declarations through CLI and MCP")


def check_csharp_implementation_checkout(binary, root):
    active = root / "active"
    sibling = root / "sibling"
    active.mkdir()
    sibling.mkdir()
    alias = root / "alias"
    alias.symlink_to(active, target_is_directory=True)
    arguments = dict(
        symbol_id="Interface.cs::IExample#interface",
        prepared=str(root / "absent-preparation.json"),
    )
    with session(binary, active) as client:
        client.initialize("2025-06-18")
        for repo, reason in [
            ({}, "expected repo"),
            ({"repo": None}, "expected repo"),
            ({"repo": str(sibling)}, "repo must identify the active checkout by absolute path"),
            ({"repo": "active"}, "repo must identify the active checkout by absolute path"),
        ]:
            response = client.tool("find_implementations", **arguments, **repo)
            assert response["error"] == {"code": -32602, "message": reason}, response
        for repo in [active, alias]:
            response = client.tool("find_implementations", **arguments, repo=str(repo))
            result = json.loads(response["result"]["content"][0]["text"])
            assert result["coverage"] == "unavailable", result
            assert result["reason"] == "preparation record is unavailable", result


if __name__ == "__main__":
    binary = Path(sys.argv[1]).resolve(strict=True)
    check_contract(binary)
    with tempfile.TemporaryDirectory() as directory:
        check_csharp_implementation_checkout(binary, Path(directory).resolve())
    print("Verified C# implementation checkout routing through MCP")
