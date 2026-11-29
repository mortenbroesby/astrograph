"""Freeze and execute paired, directed Codex sessions with equal stdio adapters."""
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
import sys
import tarfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"matched"))
import capture as prior
import proxy

PRESENTATION = {
    "control": "4c2f14cba558fb12c3e7b97e68a1fb4c09a8037409f74c5cb5eb68871c3dd43f",
    "candidate": "7a3bd8fac87e91fa6db229dbcf4ba51551cc64ad502b733336a1b4de0cece42f",
}
ROSTER = [dict(slot=n, pair=p, arm="control" if a=="native" else "candidate")
          for n,(p,a) in enumerate(prior.ROSTER,1)]


def command(arm, cwd, executable, slot, interpreter):
    cmd = prior.argv("directed", cwd, executable, slot/"cache", slot/"answer")
    key = "mcp_servers.astrograph.command="
    args_key = "mcp_servers.astrograph.args="
    for i,value in enumerate(cmd):
        if value.startswith(key):
            cmd[i] = key + json.dumps(str(interpreter))
        if value.startswith(args_key):
            cmd[i] = args_key + json.dumps([str(HERE/"proxy.py"), arm, str(slot/"inventory.jsonl"),
                                           str(executable), "serve", "--root", str(cwd)])
    return cmd


def manifest():
    return dict(version=1, roster=ROSTER, revision=prior.REV, tree=prior.TREE,
                oracle_sha256=prior.sha((HERE.parent/"oracle.json").read_bytes()),
                release_sha256=prior.BINARY, release_revision=prior.manifest()["release_revision"],
                model=prior.MODEL, client=prior.VERSION, reasoning="low", deadline_seconds=100,
                configured_context=500000, max_launches=8, token_limit=None,money_limit=None,
                prompt=prior.prompt("directed"),prompt_sha256=prior.sha(prior.prompt("directed").encode()),
                presentation_sha256=PRESENTATION, candidate_description=proxy.DESCRIPTION,
                expected_discovery_description_tokens={"control":239,"candidate":259},
                adapter_sha256=prior.sha((HERE/"proxy.py").read_bytes()),
                launcher_sha256=prior.sha(Path(__file__).read_bytes()),
                frozen_prior_manifest_sha256=prior.sha((HERE.parent/"matched/manifest.json").read_bytes()),
                interpreter_sha256=prior.sha(Path(sys.executable).resolve().read_bytes()),
                interpreter_version=platform.python_version(),
                restored_default="control",decision_policy="Prefer candidate only for replication if both primary costs improve with complete treatment and quality, reject if either cost regresses, otherwise inconclusive.",
                ordering="control/candidate, candidate/control, control/candidate, candidate/control",
                cost_boundary=prior.manifest()["time_boundary"])


def run(args):
    frozen=json.loads((HERE/"manifest.json").read_bytes())
    if frozen != manifest() or platform.system()!="Darwin":
        raise ValueError("changed manifest or host")
    binary=args.binary.resolve()
    if prior.sha(binary.read_bytes())!=prior.BINARY or subprocess.check_output(["codex","--version"],text=True).strip()!=prior.VERSION:
        raise ValueError("changed binary or client")
    if prior.git(args.repo,"rev-parse",prior.REV+"^{tree}").decode().strip()!=prior.TREE:
        raise ValueError("source differs")
    private=args.private.resolve()
    if not private.is_relative_to(Path("/private/tmp")) or private.stat().st_mode & 0o077:
        raise ValueError("require a private directory under /private/tmp")
    archive=prior.git(args.repo,"archive","--format=tar",prior.REV)
    for row in frozen["roster"]:
        slot=private/f"slot-{row['slot']}";slot.mkdir(mode=0o700)
        cwd=slot/"corpus";cwd.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
            tree.extractall(cwd,filter="data")
        (slot/"cache").mkdir()
        cmd=command(row["arm"],cwd,binary,slot,sys.executable)
        prior.write(slot/"launch.json",dict(slot=row["slot"],manifest_sha256=prior.sha((HERE/"manifest.json").read_bytes()),
                    corpus_archive_sha256=prior.sha(archive),load=os.getloadavg(),host=platform.platform(),argv=cmd,
                    client_sha256=prior.sha(Path(shutil.which("codex")).read_bytes())))
        with (slot/"events").open("wb") as out,(slot/"stderr").open("wb") as err:
            start=time.monotonic()
            proc=subprocess.Popen(cmd,cwd=cwd,stdout=out,stderr=err,start_new_session=True,
                env={**os.environ,"CODEX_ROLLOUT_TRACE_ROOT":str(slot/"traces")})
            timeout=False
            try:
                proc.wait(timeout=frozen["deadline_seconds"])
            except subprocess.TimeoutExpired:
                timeout=True
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait()
            elapsed=time.monotonic()-start
        prior.write(slot/"exit.json",dict(process_status=proc.returncode,timeout=timeout,seconds=elapsed))
        print(f"slot {row['slot']} finished, exit {proc.returncode}",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True);sub.add_parser("freeze")
    launch=sub.add_parser("run")
    for name in ("private","repo","binary"):
        launch.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    if args.action=="freeze":
        prior.write(HERE/"manifest.json",manifest())
    else:
        run(args)
