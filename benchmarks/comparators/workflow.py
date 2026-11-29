"""Frozen directed discovery and expansion workflows. Inputs are public prompts and an export."""
import base64
import hashlib
import re
import subprocess
import time
from pathlib import Path

LIMIT_FILES = 5
LIMIT_LINES = 120


def artifact(data):
    return {"sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data), "base64": base64.b64encode(data).decode("ascii")}


def step(events, stage, argv, binaries, root):
    start = time.perf_counter_ns()
    try:
        result = subprocess.run([binaries.get(arg, arg) for arg in argv], cwd=root,
                                capture_output=True, timeout=120, check=False)
        code, out, err = result.returncode, result.stdout, result.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        code, out, err = None, getattr(exc, "stdout", None) or b"", getattr(exc, "stderr", None) or b""
        error = type(exc).__name__
    else:
        error = None
    elapsed = time.perf_counter_ns() - start
    # Present machine-specific executable/export names using the argv placeholders.
    for raw, name in [(str(root), "{corpus}"), *((str(v), k) for k, v in binaries.items())]:
        out = out.replace(raw.encode(), name.encode())
        err = err.replace(raw.encode(), name.encode())
    event = {"stage": stage, "argv": argv, "returncode": code, "error": error,
             "elapsed_ns": elapsed, "stdout": artifact(out), "stderr": artifact(err)}
    events.append(event)
    return event, out


def ranked_paths(text):
    return [s.decode() for s in re.findall(rb"^## (src/[^\r\n]+)$", text, re.M)]


def expansion_spans(data):
    # Only fenced, explicitly ranged native source blocks qualify as source.
    return [(path.decode(), int(start), int(end), body)
            for path, start, end, body in re.findall(
                rb"^### (src/[^:\n]+):(\d+)-(\d+)[^\n]*\n```[^\n]*\n(.*?)^```\s*$",
                data, re.M | re.S)]


def run(tool, prompt, root, binaries, events=None):
    # The caller retains completed operations even if a later observation cannot be processed.
    if events is None:
        events = []
    identifier = re.search(r"\b[a-z]+(?:[A-Z][a-zA-Z]*)+\b", prompt).group()
    if tool == "rg":
        event, text = step(events, "discovery", ["{rg}", "--no-config", "--sort", "path", "-l",
                           "-F", "--", identifier, "src"], binaries, root)
        paths = text.decode().splitlines() if event["returncode"] == 0 else []
    else:
        setup, _ = step(events, "setup", ["{node}", "{sigmap}"], binaries, root)
        paths = []
        if setup["returncode"] == 0:
            for stage, flags in (("discovery", []), ("native-expansion", ["--with-source"])):
                output = root / ".context/query-context.md"
                output.unlink(missing_ok=True)
                event, _ = step(events, stage, ["{node}", "{sigmap}", "ask", prompt, *flags], binaries, root)
                if event["returncode"] == 0 and output.is_file():
                    try:
                        data = output.read_bytes()
                    except OSError as exc:
                        event["error"] = type(exc).__name__
                        continue
                    event["query_context"] = artifact(data)
                    if stage == "discovery":
                        paths = ranked_paths(data)
                elif event["returncode"] == 0:
                    event["error"] = "MissingQueryContext"
    for path in dict.fromkeys(paths[:LIMIT_FILES]):
        relative = Path(path)
        if not relative.parts or relative.parts[0] != "src" or ".." in relative.parts:
            raise ValueError("unsafe discovery path")
        start = time.perf_counter_ns()
        try:
            file = (root / relative).resolve()
            file.relative_to(root.resolve())
            with file.open("rb") as stream:
                lines = [line for _, line in zip(range(LIMIT_LINES), stream)]
        except OSError as exc:
            events.append({"stage": "source-read", "path": path, "error": type(exc).__name__,
                           "elapsed_ns": time.perf_counter_ns() - start})
        else:
            events.append({"stage": "source-read", "path": path, "first": 1, "last": len(lines),
                           "source": artifact(b"".join(lines)), "error": None,
                           "elapsed_ns": time.perf_counter_ns() - start})
    return events
