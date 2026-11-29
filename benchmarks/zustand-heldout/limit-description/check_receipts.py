"""Inspect retained real sessions, validated payload declarations, forwarding, source and both controls offline."""
import argparse
import json
from pathlib import Path
import subprocess

import experiment_replay as replay
import study_capture as study
from study_collect import discoveries_and_calls
from check_private import checked_payload

FREEZE_COMMIT="5be8603cdbbcb4603e21f284de766df0d3ba6b28"
require=replay.require


def check(inputs):
    public=study.HERE
    result=replay.replay()
    manifest=replay.load(public/"manifest.json")
    git=lambda *args: subprocess.check_output(["git","--git-dir",str(inputs/"zustand.git"),*args])
    require(git("rev-parse",study.prior.REV+"^{tree}").decode().strip()==study.prior.TREE,"wrong Git tree")
    for file in ("react","vanilla"):
        require(git("show",study.prior.REV+f":src/{file}/shallow.ts")==
                (public.parent/"matched/source"/(file+".ts")).read_bytes(),"wrong source bytes")
    binary=(inputs/"astrograph").resolve()
    require(study.prior.sha(binary.read_bytes())==manifest["release_sha256"],"wrong binary")
    freeze_time=int(subprocess.check_output(["git","show","-s","--format=%ct",FREEZE_COMMIT]))*1000
    archive=study.prior.sha(git("archive","--format=tar",study.prior.REV))
    checked=[]
    for row in replay.load(public/"observations.json"):
        directory=(inputs/"roster"/f"slot-{row['slot']}").resolve()
        if not row["launched"]:
            require(not (directory/"launch.json").exists(),"unreported launch")
            continue
        launch=replay.load(directory/"launch.json")
        require(launch["argv"][-1]==manifest["prompt"] and launch["slot"]==row["slot"],"changed launch")
        require(launch["corpus_archive_sha256"]==row["corpus_archive_sha256"]==archive and
                launch["manifest_sha256"]==row["manifest_sha256"]==replay.FROZEN,"wrong provenance")
        directive,=(x for x in launch["argv"] if x.startswith("mcp_servers.astrograph.command="))
        python=Path(json.loads(directive.split("=",1)[1]))
        require(study.prior.sha(python.resolve().read_bytes())==manifest["interpreter_sha256"],"changed proxy Python")
        require(launch["argv"]==study.command(row["arm"],directory/"corpus",binary,directory,python),"wrong frozen command")
        receipt=replay.load(directory/"exit.json")
        require(all(receipt[key]==row[key] for key in ("seconds","timeout","process_status")),"altered process outcome")
        require((directory/"answer").read_text()==row["answer"],"changed answer")
        snapshots=[x["usage"] for l in (directory/"events").read_bytes().splitlines()
                   if (x:=json.loads(l)).get("type")=="turn.completed"]
        require(row["usage_observations"]==snapshots,"changed provider usage")
        bundle,=(directory/"traces").glob("trace-*")
        require(replay.load(bundle/"manifest.json")["started_at_unix_ms"]>=freeze_time,"run predates freeze")
        models=[];tools=[]
        for line in (bundle/"trace.jsonl").read_bytes().splitlines():
            event=json.loads(line)["payload"]
            if event["type"]=="inference_started":
                request=checked_payload(bundle,event["request_payload"],"inference_request")
                models.append(dict(model=request["model"],effort=request["reasoning"]["effort"]))
            if event["type"]=="tool_call_started":
                tool=checked_payload(bundle,event["invocation_payload"],"tool_invocation")
                prefix="astrograph." if tool.get("tool_namespace")=="mcp__astrograph" else ""
                tools.append(prefix+tool["tool_name"])
        require(models==row["requests"] and tools==[c["tool"] for c in row["calls"]],"changed observed workflow")
        discoveries,searches=discoveries_and_calls(directory/"traces",None)
        without_tokens=lambda ds:[{k:v for k,v in d.items() if k!="description_tokens"} for d in ds]
        require(without_tokens(discoveries)==without_tokens(row["presentation"]) and searches==row["searches"],
                "changed discovery or search")
        inventories=[json.loads(l) for l in (directory/"inventory.jsonl").read_bytes().splitlines()]
        require(inventories==row["inventory"],"changed tool inventory")
        checked.append(dict(slot=row["slot"],arm=row["arm"],requests=len(models),tools=len(tools),
                            delivered_digests=[d["description_sha256"] for d in discoveries]))
    return dict(verified_receipts=checked,source_tree=study.prior.TREE,decision=result["decision"],
                arms=result["arms"],negative_controls=result["negative_controls"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs",type=Path)
    print(json.dumps(check(parser.parse_args().inputs),indent=2))
