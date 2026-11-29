"""Run the frozen offline Aider workflow. New output directories preserve earlier attempts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
SANDBOX = ["/usr/bin/sandbox-exec", "-p", "(version 1) (allow default) (deny network*)"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(data):
    return {"bytes": len(data), "sha256": sha(data)}


def identifier(prompt):
    return next(w for w in re.findall(r"[A-Za-z]+", prompt) if re.search(r"[a-z][A-Z]", w))


def advertised(display):
    paths = []
    for line in display.splitlines():
        path = line.removesuffix(":")
        if re.fullmatch(r"src/(?:[\w.-]+/)*[\w.-]+", path) and ".." not in path.split("/") and Path(path).suffix in P["lookup"]["extensions"] and path not in paths:
            paths.append(path)
    return paths


def sections(output, selected):
    # Extract complete Markdown fence pairs with the native USER prefix on each line.
    lines = output.splitlines(keepends=True)
    result = {}
    for path in selected:
        header = [b"USER " + path.encode() + b"\n", b"USER ```\n"]
        for index in range(len(lines)-1):
            if lines[index:index+2] != header:
                continue
            end = index + 2
            while end < len(lines) and lines[end].startswith(b"USER "):
                if lines[end] == b"USER ```\n":
                    block = b"".join(lines[index:end+1])
                    result[path] = block.decode()
                    break
                end += 1
    return result


def run(out, name, args, public_argv, cwd, env, timeout):
    start = time.monotonic_ns()
    try:
        proc = subprocess.run(SANDBOX + args, cwd=cwd, env=env, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=timeout, check=False)
        stdout, stderr, code, error = proc.stdout, proc.stderr, proc.returncode, None
    except subprocess.TimeoutExpired as exc:
        stdout, stderr, code, error = exc.stdout or b"", exc.stderr or b"", None, "timeout"
    except OSError as exc:
        stdout, stderr, code, error = b"", b"", None, type(exc).__name__
    event = dict(name=name, argv=public_argv, elapsed_ns=time.monotonic_ns()-start,
                 exit_code=code, error=error, stdout=identity(stdout), stderr=identity(stderr))
    (out / (name + ".stdout")).write_bytes(stdout)
    (out / (name + ".stderr")).write_bytes(stderr)
    return event, stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("git", "python", "rg", "tokenizer-cache", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    a = parser.parse_args()
    out = a.output.resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    stage = {"name": "runtime-or-checkout", "schema": 1, "scheduled_tasks": P["order"],
             "protocol_sha256": sha((HERE / "protocol.json").read_bytes())}
    try:
        capture(a, out, stage)
    except (ValueError, OSError, UnicodeError, subprocess.SubprocessError) as exc:
        stage.update(error=type(exc).__name__, exit_code=getattr(exc, "returncode", None))
        (out / "failure.json").write_text(json.dumps(stage, indent=2) + "\n")
        raise


def capture(a, out, stage):
    private = out / "home"
    private.mkdir()
    checkout = out / "corpus"
    config = out / "config.yaml"
    config.write_text("{}\n")
    cache = out / "tokenizer-cache"
    cache.mkdir()
    for name, checksum in P["aider"]["tokenizer"].items():
        data = (a.tokenizer_cache/name).read_bytes()
        if sha(data) != checksum:
            raise ValueError("invalid tokenizer cache")
        (cache/name).write_bytes(data)
    env = dict(HOME=str(private), PATH="/usr/bin:/bin", LANG="en_US.UTF-8",
               TIKTOKEN_CACHE_DIR=str(cache), PYTHONHASHSEED="0", LITELLM_LOCAL_MODEL_COST_MAP="True",
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", GIT_CONFIG_NOSYSTEM="1")
    py = str(a.python.absolute())
    check = subprocess.check_output(SANDBOX + [py, "-c",
        "import importlib.metadata as m,sys,platform,json,hashlib; "
        "print(json.dumps([platform.python_version(),platform.system()+'-'+platform.machine(),"
        "m.version('aider-chat'),hashlib.sha256(m.distribution('aider-chat').read_text('METADATA').encode()).hexdigest(),"
        "sorted(d.metadata['Name'].lower().replace('_','-')+'=='+d.version for d in m.distributions())]))"],env=env)
    version, platform, aider, metadata, packages = json.loads(check)
    lock = (HERE/"requirements-macos-x86_64.txt").read_bytes()
    expected = P["aider"]
    if [version,platform,aider,metadata] != [expected[k] for k in ("python","platform","version","metadata_sha256")] or sha(lock) != expected["requirements_sha256"] or packages != sorted(lock.decode().splitlines()):
        raise ValueError("runtime differs from the frozen environment")
    rg = str(a.rg.resolve())
    if sha(Path(rg).read_bytes()) != P["rg"]["sha256"]:
        raise ValueError("unrecognized lookup executable")
    stage["name"] = "git-clone"
    subprocess.run(SANDBOX + ["git", "clone","--quiet","--no-local","--no-checkout",str(a.git.resolve()),str(checkout)],env=env,check=True)
    def git(*args):
        return subprocess.check_output(SANDBOX + ["git","-C",str(checkout),*args],env=env)
    stage["name"] = "git-checkout"
    git("checkout","-q","--detach",P["corpus"]["revision"])
    if git("rev-parse","HEAD^{tree}").decode().strip()!=P["corpus"]["tree"]:
        raise ValueError("wrong checkout")
    tracked = set(git("ls-files","-z").decode().split("\0"))
    common = [str(config) if x=="<empty-yaml-object>" else x for x in P["common_argv"]]
    cli = [py, "-m","aider"] + common
    record = dict(schema=1,protocol_sha256=sha((HERE/"protocol.json").read_bytes()),setup=[],attempts=[])
    def save(checkpoint=None):
        if checkpoint is None:
            record.pop("checkpoint", None)
        else:
            record["checkpoint"] = checkpoint
        temporary = out / "record.json.tmp"
        temporary.write_text(json.dumps(record, indent=2) + "\n")
        temporary.replace(out / "record.json")
    display = ""
    for state in P["map"]["schedule"]:
        name = "map-" + state
        stage["name"] = name
        save(name + "-pending")
        args = P["map"]["argv"]
        event, stdout = run(out,name,cli+args,P["common_argv"]+args,checkout,env,P["map"]["timeout_seconds"])
        record["setup"].append(event)
        marker = P["map"]["visible_start"].encode()
        if event["exit_code"] == 0 and marker in stdout.splitlines():
            display = stdout[stdout.index(marker):].decode()
            event["display"] = display
            event["display_identity"] = identity(display.encode())
        if display:
            break
    candidates = [p for p in advertised(display) if p in tracked][:P["lookup"]["path_limit"]]
    for task in P["order"]:
        stage["name"] = task
        row = dict(task=task,setup_ref="shared-map",events=[],provider_tokens=None,grounded_success=None,agent_seconds=None,os_cache=None)
        record["attempts"].append(row)
        if not candidates:
            continue
        query = identifier(P["prompts"][task])
        args = [*P["lookup"]["argv"][:-2],query,*candidates]
        save(task + "-lookup-pending")
        event, stdout = run(out,task+"-lookup",[rg,*args],args,checkout,env,P["lookup"]["timeout_seconds"])
        row["events"].append(event)
        if event["exit_code"] != 0:
            continue
        matches = stdout.decode().splitlines()
        if any(path not in candidates for path in matches):
            raise ValueError("unexpected path in lookup")
        event["matches"] = matches
        selected = [path for path in matches if (checkout/path).stat().st_size <= P["context"]["max_file_bytes"]][:P["context"]["file_limit"]]
        if selected:
            save(task + "-context-pending")
            args = [word for path in selected for word in ("--read",path)] + ["--show-prompts"]
            event, stdout = run(out,task+"-context",cli+args,P["common_argv"]+args,checkout,env,P["context"]["timeout_seconds"])
            event["sections"] = sections(stdout, selected)
            row["events"].append(event)
    save()


if __name__ == "__main__":
    main()
