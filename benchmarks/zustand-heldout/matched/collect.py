"""Reduce private trace data after a human has inspected source scope. Never emit raw tool payloads."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys

import capture
from check_private import checked_payload
sys.path.insert(0,str(capture.HERE.parents[1]))
import native_trial
import visible_tokens


def read(path):
    return json.loads(path.read_bytes())


def discover_limit(request,ordinal):
    observed=[]
    for item in request.get("input",[]):
        parts=item.get("output") if isinstance(item,dict) else None
        if not isinstance(parts,list):
            continue
        for part in parts:
            try:
                tools=json.loads(part["text"])
            except (TypeError,ValueError,KeyError):
                continue
            if not isinstance(tools,list):
                continue
            for tool in tools:
                if not isinstance(tool,dict) or tool.get("name")!="mcp__astrograph__search_code":
                    continue
                description=tool.get("description")
                if not isinstance(description,str):
                    continue
                digest=capture.sha(description.encode())
                # The operator inspected this entire public tool declaration. Unknown presentations
                # require a new inspection before asserting which constraints were present.
                reviewed=digest=="4c2f14cba558fb12c3e7b97e68a1fb4c09a8037409f74c5cb5eb68871c3dd43f"
                observed.append(dict(inference_request=ordinal,description_utf8_sha256=digest,
                    presentation="limit?: number;" if reviewed else None,
                    bounds_and_default="absent from observed discovery description" if reviewed else "unreviewed"))
    return observed


def observations(directory, encoder):
    bundles=list((directory/"traces").glob("trace-*"))
    if len(bundles)!=1:
        raise ValueError("missing single root trace")
    bundle=bundles[0]
    calls={}
    models=[]
    discovery=[]
    for line in (bundle/"trace.jsonl").read_bytes().splitlines():
        event=json.loads(line)["payload"]
        kind=event["type"]
        def payload(key):
            kinds={"request_payload":"inference_request","invocation_payload":"tool_invocation",
                   "result_payload":"tool_result"}
            return checked_payload(bundle,event[key],kinds[key])
        if kind=="inference_started":
            request=payload("request_payload")
            discovery.extend(discover_limit(request,len(models)+1))
            models.append(dict(model=request["model"] if request["model"]==capture.MODEL else "other",
                               effort=request.get("reasoning",{}).get("effort") if request.get("reasoning",{}).get("effort")=="low" else "other"))
        elif kind=="tool_call_started":
            item=payload("invocation_payload")
            name=item.get("tool_name")
            if item.get("tool_namespace")=="mcp__astrograph" and name in ("search_code","read_selected"):
                label="astrograph."+name
            elif name in ("exec_command","write_stdin"):
                label=name
            else:
                label="other"
            calls[event["tool_call_id"]]={"tool":label,"outcome":None}
        elif kind=="tool_call_ended" and event["tool_call_id"] in calls:
            call=calls[event["tool_call_id"]]
            value=payload("result_payload").get("value",{})
            if isinstance(value,dict) and type(value.get("exit_code")) is int:
                call["outcome"]="ok" if value["exit_code"]==0 else "failed"
            elif call["tool"].startswith("astrograph.") and isinstance(value,dict) and isinstance(value.get("content"),list):
                call["outcome"]="failed" if value.get("isError") else "ok"
    report=visible_tokens.measure(directory/"traces",lambda s:len(encoder.encode_ordinary(s)))
    report.update(tokenizer="tiktoken",tokenizer_version=visible_tokens.TOKENIZER_VERSION,encoding=visible_tokens.ENCODING)
    return models,list(calls.values()),report,discovery


def main(args):
    import tiktoken
    if version("tiktoken")!=visible_tokens.TOKENIZER_VERSION:
        raise ValueError("wrong tokenizer")
    encoder=tiktoken.get_encoding(visible_tokens.ENCODING)
    roster=args.private/"roster"
    ids=read(args.private/"blind-map.json")
    audits=read(args.private/"source-audit.json")
    records=[]
    for slot,row in enumerate(capture.manifest()["roster"],1):
        d=roster/f"slot-{slot}"
        record=dict(**row,blind=ids[str(slot)],launched=(d/"launch.json").is_file(),
                    answer=(d/"answer").read_text() if (d/"answer").is_file() else "",
                    process_status=None,timeout=None,seconds=None,load=None,usage_observations=[],
                    event_stream_complete=False,final_usage_observed=False,normalized_tokens=None,
                    requests=None,calls=None,portable=None,discovery=None,source_audit=audits[str(slot)])
        if record["launched"]:
            launch=read(d/"launch.json")
            expected=capture.argv(row["arm"],(d/"corpus").resolve(),(args.private/"astrograph").resolve(),
                                  (d/"cache").resolve(),(d/"answer").resolve())
            if launch["argv"]!=expected or launch["slot"]!=slot:
                raise ValueError("launched arguments differ from freeze")
            record.update(host=launch["host"],argv_matches_freeze=True,load=launch["load"],client_sha256=launch["client_sha256"],
                          corpus_archive_sha256=launch["corpus_archive_sha256"],manifest_sha256=launch["manifest_sha256"])
        if (d/"exit.json").is_file():
            receipt=read(d/"exit.json");record.update(receipt)
            trial=native_trial.summary("codex",{"id":"zustand","revision":capture.REV},slot,d,
                                     receipt["process_status"],receipt["seconds"],capture.VERSION)
            for key in ("usage_observations","final_usage_observed","event_stream_complete","normalized_tokens"):
                record[key]=trial[key]
        if (d/"traces").is_dir():
            try:
                record["requests"],record["calls"],record["portable"],record["discovery"]=observations(d,encoder)
            except (ValueError,KeyError,OSError,TypeError):
                record["trace_error"]="missing or malformed trace"
        records.append(record)
    capture.write(args.output,records)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private",type=Path);parser.add_argument("output",type=Path)
    main(parser.parse_args())
