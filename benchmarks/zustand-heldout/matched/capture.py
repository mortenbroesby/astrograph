"""Freeze and launch the public macOS matched pilot. All execution output stays private."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import tarfile
import time

HERE = Path(__file__).resolve().parent
REV = "0ea8be27db13019819fc1c0492e5b672dd7b6f4b"
TREE = "675dfd895848533c6a984399f45fb8a43067e204"
BINARY = "a1c41f6d5bfe064515b4e8969d45e35d4a994e85364360fba5e0ba4309ada230"
MODEL = "gpt-6.1-terra"
VERSION = "codex-cli 0.162.1"
DEADLINE = 100
COMMON = (' Inspect only the supplied local checkout. Return a single JSON object with a "claims" array. '
          'Each entry must have "text" (a factual claim or explicit abstention) and "citations" '
          '(an array of {"path": repository-relative source path, "start": first line, "end": last line}, '
          'one-based and inclusive). Cite the full source range needed to establish each claim. No other text.')
DIRECT = " Consult the registered Astrograph server for local source evidence. Use ordinary local source reads as needed."
ROSTER = [(pair, arm) for pair in range(1, 5) for arm in (
    ("native", "directed") if pair % 2 else ("directed", "native"))]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def prompt(arm):
    return json.loads((HERE.parent / "oracle.json").read_bytes())["prompt"] + COMMON + (DIRECT if arm == "directed" else "")


def argv(arm, cwd, binary, cache, answer):
    fs = {":root": "read", "/Users": "deny", "/private/tmp": "deny", "/private/var/folders": "deny", str(cwd): "read"}
    profile = "{" + ",".join(f"{json.dumps(k)}={json.dumps(v)}" for k,v in fs.items()) + "}"
    cmd = ["codex","exec","--ignore-user-config","--ignore-rules","--ephemeral","--skip-git-repo-check",
           "--disable","apps","--disable","plugins","--disable","memories","--disable","multi_agent",
           "--disable","hooks","--enable","skip_host_skill_discovery","-c","project_doc_max_bytes=0",
           "-c",'web_search="disabled"',"-c",'approval_policy="never"',"-c",'default_permissions="trial"',
           "-c","permissions.trial.filesystem=" + profile,"-c","permissions.trial.network.enabled=false",
           "-m",MODEL,"-c",'model_reasoning_effort="low"',"-c","model_context_window=500000","--json","-o",str(answer)]
    if arm == "directed":
        cmd += ["-c","mcp_servers.astrograph.command="+json.dumps(str(binary)),
                "-c","mcp_servers.astrograph.args="+json.dumps(["serve","--root",str(cwd)]),
                "-c","mcp_servers.astrograph.env={ASTROGRAPH_CACHE_DIR="+json.dumps(str(cache))+"}",
                "-c","mcp_servers.astrograph.required=true"]
    return cmd+[prompt(arm)]


def manifest():
    return dict(version=1, roster=[dict(slot=i,pair=p,arm=a) for i,(p,a) in enumerate(ROSTER,1)],
                revision=REV,tree=TREE,oracle_sha256=sha((HERE.parent/"oracle.json").read_bytes()),
                source_files=["src/react/shallow.ts","src/vanilla/shallow.ts"],
                prompts={a:prompt(a) for a in ("native","directed")},
                prompt_sha256={a:sha(prompt(a).encode()) for a in ("native","directed")},
                command_templates={a:argv(a,"CORPUS","BINARY","CACHE","ANSWER")[:-1] for a in ("native","directed")},
                model=MODEL,client=VERSION,reasoning="low",configured_context=500000,deadline_seconds=DEADLINE,
                max_launches=8,token_limit=None,money_limit=None,release_sha256=BINARY,
                release_revision="0959554b15cbbe97bc32b2b9633b3290953e0393",
                capture_sha256=sha(Path(__file__).read_bytes()),
                grader_policy_sha256=sha((HERE/"grading.md").read_bytes()),
                native_usage_parser_sha256=sha((HERE.parents[1]/"native_trial.py").read_bytes()),
                visible_token_replay_sha256=sha((HERE.parents[1]/"visible_tokens.py").read_bytes()),
                score_policy="Four source-supported facts, all assigned-arm attempts; wrong source, out-of-corpus read, failed process or invalid format cannot pass.",
                time_boundary="monotonic client launch through exit, excluding export, checks and grading")


def run(args):
    frozen=json.loads((HERE/"manifest.json").read_bytes())
    if frozen != manifest():
        raise ValueError("freeze differs from launcher or oracle")
    binary=args.binary.resolve()
    if sha(binary.read_bytes()) != BINARY or subprocess.check_output(["codex","--version"],text=True).strip()!=VERSION:
        raise ValueError("client or executable mismatch")
    if git(args.repo,"rev-parse",REV+"^{tree}").decode().strip()!=TREE or platform.system()!="Darwin":
        raise ValueError("corpus or platform mismatch")
    private=args.private.resolve()
    if not private.is_relative_to(Path("/private/tmp")) or private.stat().st_mode & 0o077:
        raise ValueError("require private 0700 directory under /private/tmp")
    archive=git(args.repo,"archive","--format=tar",REV)
    for row in frozen["roster"]:
        slot=private/f"slot-{row['slot']}"
        slot.mkdir(mode=0o700)  # A second invocation must never replace a launched attempt.
        cwd=slot/"corpus"; cwd.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as t:
            t.extractall(cwd,filter="data")
        cache=slot/"cache";cache.mkdir()
        command=argv(row["arm"],cwd,binary,cache,slot/"answer")
        write(slot/"launch.json",dict(slot=row["slot"],manifest_sha256=sha((HERE/"manifest.json").read_bytes()),
              corpus_archive_sha256=sha(archive),load=os.getloadavg(),host=platform.platform(),
              argv=command,client_sha256=sha(Path(shutil.which("codex")).read_bytes())))
        with (slot/"events").open("wb") as out,(slot/"stderr").open("wb") as err:
            start=time.monotonic()
            child=subprocess.Popen(command,cwd=cwd,stdout=out,stderr=err,start_new_session=True,
                env={**os.environ,"CODEX_ROLLOUT_TRACE_ROOT":str(slot/"traces")})
            timeout=False
            try:
                child.wait(timeout=DEADLINE)
            except subprocess.TimeoutExpired:
                timeout=True
                os.killpg(child.pid,signal.SIGKILL)
                child.wait()
            elapsed=time.monotonic()-start
        write(slot/"exit.json",dict(process_status=child.returncode,timeout=timeout,seconds=elapsed))
        print(f"slot {row['slot']} finished, exit {child.returncode}",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="action",required=True);sub.add_parser("freeze")
    live=sub.add_parser("run")
    for flag in ("private","repo","binary"):
        live.add_argument("--"+flag,type=Path,required=True)
    args=p.parse_args()
    if args.action=="freeze":
        write(HERE/"manifest.json",manifest())
    else:
        run(args)
