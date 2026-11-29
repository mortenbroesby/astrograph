"""Run the installed CLI clients against a generated checkout; record only MCP method metadata."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from compare import fixture


PROMPT = ("Use only Astrograph tools. Search declarations for trialMarker using selections mode, "
          "read that handle with read_selected, then follow_import for localMarker in main.ts. "
          "Report the returned literal.")


def relay(binary, receipt, root):
    with subprocess.Popen([binary, "serve", "--root", root], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as process:
        lock = threading.Lock()
        calls = {}
        handles = set()

        def copy(source, destination, direction):
            try:
                for line in source:
                    obj = json.loads(line)
                    params = obj.get("params", {})
                    entry = {"direction": direction, "id": obj.get("id"), "method": obj.get("method")}
                    metadata = params.get("_meta", {})
                    if "io.modelcontextprotocol/protocolVersion" in metadata:
                        entry["metadata_version"] = metadata["io.modelcontextprotocol/protocolVersion"]
                    if entry["method"] == "initialize":
                        entry.update(client=params.get("clientInfo"), version=params.get("protocolVersion"))
                    if entry["method"] == "tools/call":
                        entry["tool"] = params.get("name")
                        calls[obj["id"]] = entry["tool"]
                        args = params.get("arguments", {})
                        if entry["tool"] == "read_selected":
                            entry["uses_returned_handle"] = args.get("handle") in handles
                    if "result" in obj:
                        result = obj["result"]
                        name = calls.get(obj.get("id"))
                        if name and result.get("content"):
                            value = json.loads(result["content"][0]["text"])
                            if name == "search_code" and isinstance(value, list):
                                handles.update(hit["handle"] for hit in value if "handle" in hit)
                            if name == "read_selected":
                                entry["read_current_fixture"] = (value.get("status") == "current" and
                                    value.get("path") == "lib.ts" and "return 'cedar'" in value.get("excerpt", ""))
                            if name == "follow_import":
                                entry["resolved_fixture"] = (value.get("status") == "resolved" and
                                    value.get("import", {}).get("path") == "main.ts" and
                                    value.get("destination", {}).get("path") == "lib.ts" and
                                    "return 'cedar'" in value.get("destination", {}).get("excerpt", ""))
                        if "supportedVersions" in result:
                            entry["supported_versions"] = result["supportedVersions"]
                        entry.update(version=result.get("protocolVersion"), result_keys=list(result))
                    if "error" in obj:
                        entry["error"] = obj["error"].get("code")
                    with lock, receipt.open("a", encoding="utf-8") as out:
                        print(json.dumps(entry), file=out)
                    destination.write(line)
                    destination.flush()
            except BrokenPipeError:
                pass
            finally:
                destination.close()

        threading.Thread(target=copy, args=(sys.stdin.buffer, process.stdin, "request"), daemon=True).start()
        copy(process.stdout, sys.stdout.buffer, "response")
        return process.wait()


def run(client, binary, receipt):
    if receipt.exists():
        raise SystemExit("choose a fresh receipt path")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        fixture(root)
        args = [str(Path(__file__).resolve()), "--relay", str(binary), str(receipt), str(root)]
        if client == "codex":
            cmd = ["codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
                   "-s", "read-only", "--disable", "apps", "--disable", "plugins", "--disable", "hooks",
                   "-c", "mcp_servers.astrograph.command=" + json.dumps(sys.executable),
                   "-c", "mcp_servers.astrograph.args=" + json.dumps(args), "-o", str(root / "answer.txt"), PROMPT]
        else:
            server = {"type": "stdio", "command": sys.executable, "args": args, "tools": ["*"]}
            cmd = ["copilot", "--silent", "-p", PROMPT, "--disable-builtin-mcps", "--additional-mcp-config",
                   json.dumps({"mcpServers": {"astrograph": server}}), "--allow-tool", "astrograph"]
        result = subprocess.run(cmd, cwd=root, capture_output=True, timeout=180)
        rows = [json.loads(line) for line in receipt.read_text().splitlines()] if receipt.exists() else []
        answer = (root / "answer.txt").read_bytes() if client == "codex" and (root / "answer.txt").exists() else result.stdout
        summary = {"client": client, "exit": result.returncode, "calls": [r["tool"] for r in rows if "tool" in r],
                   "literal_in_answer": b"cedar" in answer,
                   "used_returned_handle": any(r.get("uses_returned_handle") for r in rows),
                   "read_current_fixture": any(r.get("read_current_fixture") for r in rows),
                   "resolved_fixture": any(r.get("resolved_fixture") for r in rows)}
        with receipt.open("a", encoding="utf-8") as out:
            print(json.dumps({"summary": summary}), file=out)
        print(json.dumps(summary))
        return int(result.returncode != 0 or not all(summary[k] for k in
                   ("literal_in_answer", "used_returned_handle", "read_current_fixture", "resolved_fixture")))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--relay"]:
        sys.exit(relay(sys.argv[2], Path(sys.argv[3]), sys.argv[4]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=["codex", "copilot"])
    parser.add_argument("binary", type=Path)
    parser.add_argument("receipt", type=Path)
    options = parser.parse_args()
    sys.exit(run(options.client, options.binary.resolve(strict=True), options.receipt.resolve()))
