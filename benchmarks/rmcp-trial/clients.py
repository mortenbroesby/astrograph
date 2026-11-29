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
                    if "result" in obj:
                        result = obj["result"]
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
                   "-c", "mcp_servers.astrograph.args=" + json.dumps(args), PROMPT]
        else:
            server = {"type": "stdio", "command": sys.executable, "args": args, "tools": ["*"]}
            cmd = ["copilot", "-p", PROMPT, "--disable-builtin-mcps", "--additional-mcp-config",
                   json.dumps({"mcpServers": {"astrograph": server}}), "--allow-tool", "astrograph"]
        result = subprocess.run(cmd, cwd=root, capture_output=True, timeout=180)
        calls = [json.loads(line).get("tool") for line in receipt.read_text().splitlines()] if receipt.exists() else []
        summary = {"client": client, "exit": result.returncode, "calls": [name for name in calls if name],
                   "literal_in_output": b"cedar" in result.stdout}
        print(json.dumps(summary))
        return int(result.returncode != 0 or set(summary["calls"]) != {"search_code", "read_selected", "follow_import"}
                   or not summary["literal_in_output"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--relay"]:
        sys.exit(relay(sys.argv[2], Path(sys.argv[3]), sys.argv[4]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=["codex", "copilot"])
    parser.add_argument("binary", type=Path)
    parser.add_argument("receipt", type=Path)
    options = parser.parse_args()
    sys.exit(run(options.client, options.binary.resolve(strict=True), options.receipt.resolve()))
