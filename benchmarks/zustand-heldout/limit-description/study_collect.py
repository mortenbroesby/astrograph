"""Rebuild sanitized observations from retained private rollout receipts and operator audits."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys

import study_capture as study
import collect as prior_collect
import native_trial
from check_private import checked_payload
import proxy


def read(path):
    return json.loads(path.read_bytes())


def discoveries_and_calls(traces, encoder):
    bundle, = traces.glob("trace-*")
    discoveries=[]; searches={}; ordinal=0
    for line in (bundle/"trace.jsonl").read_bytes().splitlines():
        event=json.loads(line)["payload"]
        if event["type"]=="inference_started":
            ordinal+=1
            request=checked_payload(bundle,event["request_payload"],"inference_request")
            for item in request.get("input",[]):
                parts=item.get("output") if isinstance(item,dict) else None
                for part in parts if isinstance(parts,list) else []:
                    try:
                        tool_list=json.loads(part["text"])
                    except (KeyError,ValueError,TypeError):
                        continue
                    if not isinstance(tool_list,list):
                        continue
                    for tool in tool_list:
                        if not isinstance(tool,dict) or tool.get("name")!="mcp__astrograph__search_code":
                            continue
                        desc=tool["description"]
                        digest=study.prior.sha(desc.encode())
                        recognized=digest in study.PRESENTATION.values()
                        discoveries.append(dict(ordinal=ordinal,description_sha256=digest,
                            limit_declaration="limit?: number;" if recognized and "limit?: number;" in desc else None,
                            description_tokens=len(encoder.encode_ordinary(desc)) if encoder is not None else None,
                            bounds_text_observed=proxy.DESCRIPTION in desc))
        if event["type"]=="tool_call_started":
            obj=checked_payload(bundle,event["invocation_payload"],"tool_invocation")
            if obj.get("tool_namespace")=="mcp__astrograph" and obj["tool_name"]=="search_code":
                args=json.loads(obj["payload"]["arguments"])
                requested=args.get("limit")
                searches[event["tool_call_id"]]=dict(limit=requested if type(requested) is int else None,
                                                     explicit="limit" in args,rejected_range=None,error=None,hits=None,
                                                     mode=args.get("mode") if args.get("mode") in ("declarations","lexical","selections","occurrences") else None)
        if event["type"]=="tool_call_ended" and event["tool_call_id"] in searches:
            obj=checked_payload(bundle,event["result_payload"],"tool_result").get("value")
            if isinstance(obj,dict) and isinstance(obj.get("content"),list):
                msg="limit must be an integer from 1 to 10"
                searches[event["tool_call_id"]]["rejected_range"]=bool(obj.get("isError")) and any(
                    msg in v.get("text","") for v in obj["content"] if isinstance(v,dict))
                search=searches[event["tool_call_id"]]
                search["error"]=("invalid_limit" if search["rejected_range"] else "other_tool_error") if obj.get("isError") else "none"
                if not obj.get("isError") and len(obj["content"])==1:
                    try:
                        hits=json.loads(obj["content"][0]["text"])
                    except (KeyError,TypeError,ValueError):
                        hits=None
                    if isinstance(hits,list):
                        searches[event["tool_call_id"]]["hits"]=len(hits)
    return discoveries,list(searches.values())


def collect(private, encoder):
    ids=read(private/"blind-map.json");audits=read(private/"source-audit.json")
    manifest_sha=study.prior.sha((study.HERE/"manifest.json").read_bytes())
    result=[]
    for row in study.ROSTER:
        slot=row["slot"];directory=private/"roster"/f"slot-{slot}";submitted=(directory/"launch.json").is_file()
        record=dict(**row,blind=ids[str(slot)],launched=submitted,answer="",process_status=None,timeout=None,
                    seconds=None,load=None,requests=None,calls=None,portable=None,presentation=None,searches=None,
                    inventory=None,source_audit=audits.get(str(slot),{"scope":"unknown"}),usage_observations=[],
                    final_usage_observed=False,event_stream_complete=False,normalized_tokens=None)
        if submitted:
            launch=read(directory/"launch.json")
            directive, = (x for x in launch["argv"] if x.startswith("mcp_servers.astrograph.command="))
            interpreter = Path(json.loads(directive.split("=",1)[1]))
            if study.prior.sha(interpreter.resolve().read_bytes()) != read(study.HERE/"manifest.json")["interpreter_sha256"]:
                raise ValueError("adapter interpreter differs from freeze")
            expected=study.command(row["arm"],(directory/"corpus").resolve(),(private/"astrograph").resolve(),
                                   directory.resolve(),interpreter)
            if launch["argv"]!=expected or launch["manifest_sha256"]!=manifest_sha or launch["slot"]!=slot:
                raise ValueError("private launch differs from freeze")
            record.update({key:launch[key] for key in ("load","host","client_sha256","corpus_archive_sha256","manifest_sha256")})
            record["argv_matches_freeze"]=True
        if (directory/"answer").is_file():
            record["answer"]=(directory/"answer").read_text()
        if (directory/"exit.json").is_file():
            exit_receipt=read(directory/"exit.json");record.update(exit_receipt)
            trial=native_trial.summary("codex",dict(id="zustand",revision=study.prior.REV),slot,directory,
                                       record["process_status"],record["seconds"],study.prior.VERSION)
            record.update({key:trial[key] for key in ("usage_observations","final_usage_observed","event_stream_complete","normalized_tokens")})
        if (directory/"inventory.jsonl").is_file():
            record["inventory"]=[json.loads(line) for line in (directory/"inventory.jsonl").read_bytes().splitlines()]
        if (directory/"traces").is_dir():
            try:
                record["requests"],record["calls"],record["portable"],_=prior_collect.observations(directory,encoder)
                record["presentation"],record["searches"]=discoveries_and_calls(directory/"traces",encoder)
            except (ValueError,KeyError,TypeError,OSError):
                record["trace_error"]="missing or malformed trace"
        result.append(record)
    return result


if __name__=="__main__":
    import tiktoken
    if version("tiktoken")!="0.14.0":
        raise SystemExit("requires tiktoken 0.14.0")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    study.prior.write(args.output,collect(args.private.resolve(),tiktoken.get_encoding("o200k_base")))
