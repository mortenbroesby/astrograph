"""Read-only offline verification of frozen inputs, source grades and failure-inclusive costs."""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path

import capture
sys.path.insert(0,str(capture.HERE.parents[1]))
import native_trial

SOURCE = {
    "src/react/shallow.ts": ("react.ts","edfe467e7bccaf32cd63ce9875a357cb08f9ada95bef594d3d2fdc4dbe885e3e"),
    "src/vanilla/shallow.ts": ("vanilla.ts","a9cc8e28e466566124388014b6289e06909fb671bfb38659a3fb6d3dfe5e7202")}
FROZEN="068ee1f906198435b285bac69f2db6346639ba5a972e90d8ccf99c74597f7e5d"


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def sources(root):
    result={}
    for path,(name,digest) in SOURCE.items():
        data=(root/"source"/name).read_bytes()
        require(capture.sha(data)==digest,"changed source evidence")
        result[path]=data.splitlines(keepends=True)
    return result


def parse_answer(raw,files):
    try:
        answer=json.loads(raw)
        if not isinstance(answer,dict) or set(answer)!={"claims"} or not isinstance(answer["claims"],list) or not answer["claims"]:
            return None
        for claim in answer["claims"]:
            if (not isinstance(claim,dict) or set(claim)!={"text","citations"} or
                    not isinstance(claim["text"],str) or not claim["text"].strip() or not isinstance(claim["citations"],list)):
                return None
            for citation in claim["citations"]:
                if not isinstance(citation,dict) or set(citation)!={"path","start","end"}:
                    return None
                path,start,end=(citation[k] for k in ("path","start","end"))
                if (path not in files or type(start) is not int or type(end) is not int or
                        not 1<=start<=end<=len(files[path])):
                    return None
        return answer["claims"]
    except (TypeError,ValueError):
        return None


def equivalences(supplement, oracle, files):
    """Accept only separately reviewed source spans bound to this frozen corpus and oracle."""
    require(supplement["corpus_revision"] == capture.REV and
            supplement["oracle_sha256"] == capture.sha((capture.HERE.parent / "oracle.json").read_bytes()),
            "equivalence review has different provenance")
    facts = {fact["id"]: [] for fact in oracle["facts"]}
    for review in supplement["reviewed"]:
        fact = review["fact"]
        require(fact in facts and review["reviewer"] and review["rationale"], "missing equivalence review")
        spans = set()
        for span in review["spans"]:
            path, first, last = span["path"], span["start"], span["end"]
            require(path in files and path != "src/vanilla/shallow.ts", "unsupported hook evidence")
            require(type(first) is int and type(last) is int and 1 <= first <= last <= len(files[path]),
                    "bad independently reviewed source span")
            require(capture.sha(b"".join(files[path][first-1:last])) == span["bytes_sha256"],
                    "equivalent evidence bytes mismatch")
            spans.update((path, line) for line in range(first, last+1))
        require(spans, "empty independently reviewed evidence")
        facts[fact].append(spans)
    return facts


def grade(row,decision,oracle,files,protocol_verified,alternatives):
    require(capture.sha(row["answer"].encode())==decision["answer_sha256"],"answer differs from blind review")
    facts={f["id"]:f for f in oracle["facts"]}
    require(set(decision["facts"])==set(facts),"missing independent fact judgment")
    require(type(decision["contradiction"]) is bool and type(decision["appropriate_abstention"]) is bool,"malformed verdict")
    claims=parse_answer(row["answer"],files)
    checks={}
    for name,fact in facts.items():
        vote=decision["facts"][name]
        require(type(vote["correct"]) is bool and isinstance(vote["claims"],list),"malformed semantic decision")
        covered=set()
        for i in vote["claims"]:
            require(claims is not None and type(i) is int and 0<=i<len(claims),"unknown cited claim")
            for citation in claims[i]["citations"]:
                covered.update((citation["path"], line) for line in range(citation["start"],citation["end"]+1))
        first,last=fact["lines"]
        canonical={(oracle["path"],line) for line in range(first,last+1)}
        source_complete=canonical <= covered or any(spans <= covered for spans in alternatives[name])
        checks[name]={"correct":vote["correct"],"source_complete":source_complete}
    observed=row["source_audit"]["scope"]=="only_corpus"
    passed=(claims is not None and all(v["correct"] and v["source_complete"] for v in checks.values())
            and not decision["contradiction"] and row["launched"] and row["process_status"]==0 and
            row["timeout"] is False and observed and protocol_verified)
    reasons=[]
    if claims is None: reasons.append("invalid strict format")
    for name,check in checks.items():
        if not check["correct"]: reasons.append("incorrect fact: "+name)
        if not check["source_complete"]: reasons.append("incomplete source: "+name)
    if decision["contradiction"]: reasons.append("contradiction")
    if not row["launched"]: reasons.append("not launched")
    if row["process_status"]!=0 or row["timeout"] is not False: reasons.append("process incomplete")
    if not observed: reasons.append("source scope unverified or violated")
    if not protocol_verified: reasons.append("model or tool evidence incomplete")
    return dict(grounded=passed,strict_format=claims is not None,facts=checks,failure_reasons=reasons,
                contradiction=decision["contradiction"],appropriate_abstention=decision["appropriate_abstention"])


def arm_report(rows):
    successes=sum(row["quality"]["grounded"] for row in rows)
    report=dict(scheduled=len(rows),launched=sum(row["launched"] for row in rows),grounded=successes,
                failed=sum(row["launched"] and not row["quality"]["grounded"] for row in rows))
    for unit in ("tokens","seconds"):
        values=[row[unit] for row in rows]
        total=None if any(v is None for v in values) else sum(values)
        reason="incomplete numerator" if total is None else ("zero grounded successes" if not successes else None)
        report[unit]=dict(components=values,total=total,per_grounded=None if reason else total/successes,reason=reason)
    subsets=("input","output","uncached_input","cache_read_input","cache_write_input","reasoning_output")
    report["provider_subsets"]={key:None if any(r.get("usage") is None or r["usage"].get(key) is None for r in rows)
                                else sum(r["usage"][key] for r in rows) for key in subsets}
    return report


def compute(rows,grades,manifest,oracle,files,supplement=None):
    if supplement is None:
        supplement=json.loads((capture.HERE / "equivalent-spans.json").read_bytes())
    alternatives=equivalences(supplement,oracle,files)
    require([{k:r[k] for k in ("slot","pair","arm")} for r in rows]==manifest["roster"],"incomplete or altered frozen roster")
    require(len(grades)==len(rows) and len({r["blind"] for r in rows})==len(rows) and set(grades)=={r["blind"] for r in rows},"missing blind judgments")
    for fact in oracle["facts"]:
        a,b=fact["lines"]
        lines=files[oracle["path"]]
        require([sum(map(len,lines[:a-1])),sum(map(len,lines[:b]))]==fact["bytes"],"frozen line/byte mismatch")
    out=[]
    mismatches=set()
    for row in rows:
        elapsed=row["seconds"]
        require(elapsed is None or (type(elapsed) in (float,int) and math.isfinite(elapsed) and elapsed>=0),"invalid elapsed")
        require(type(row["launched"]) is bool and (row["process_status"] is None or type(row["process_status"]) is int),"invalid process")
        if not row["launched"]:
            require(not row["usage_observations"] and row["process_status"] is None and elapsed is None,"unlaunched slot has observations")
        if row["launched"]:
            require(row["manifest_sha256"]==FROZEN and row["argv_matches_freeze"] is True,"wrong launch manifest")
            require(row["corpus_archive_sha256"]=="c66fac4fa301555af20cd97996e50abcd2a8b1f2494225f99b7347df927e1f68",
                    "wrong corpus archive")
            require(row["client_sha256"]=="f86b8cfd3de94dc70763d251da3ff292e94f4a53ad41b81faab3619a7bcb626c",
                    "client binary mismatch")
        requests=row["requests"]
        model_verified = isinstance(requests, list) and bool(requests) and all(
            r == {"model": manifest["model"], "effort": "low"} for r in requests
        )
        calls = row["calls"]
        tools_verified = isinstance(calls, list) and bool(calls) and all(
            isinstance(c, dict) and c.get("tool") in ("astrograph.search_code", "astrograph.read_selected", "exec_command", "write_stdin")
            and c.get("outcome") in ("ok", "failed") for c in calls
        ) and any(c["outcome"] == "ok" for c in calls)
        if not tools_verified:
            mismatches.add("unconfirmed source tool evidence")
        if not model_verified:
            mismatches.add("unconfirmed or changed inference model/settings")
        if row["source_audit"]["scope"]!="only_corpus":
            mismatches.add("source scope unverified or violated")
        usage=native_trial.normalized_tokens(dict(row,client="codex",version=manifest["client"]))
        require(usage==row["normalized_tokens"],"provider normalization differs")
        if usage is None or elapsed is None or not row["launched"]:
            mismatches.add("missing scheduled or cost evidence")
        quality=grade(row,grades[row["blind"]],oracle,files,model_verified and tools_verified,alternatives)
        out.append(dict(slot=row["slot"],pair=row["pair"],arm=row["arm"],launched=row["launched"],
            quality=quality,seconds=elapsed,tokens=usage["total"] if usage else None,usage=usage,
            actual_astrograph_calls=None if calls is None else sum(c["tool"].startswith("astrograph.") for c in calls)))
    arms={a:arm_report([r for r in out if r["arm"]==a]) for a in ("native","directed")}
    pairs=[];lost=[]
    for pair in range(1,5):
        arms_by_name={r["arm"]:r for r in out if r["pair"]==pair}
        a,b=arms_by_name["native"],arms_by_name["directed"]
        if a["quality"]["grounded"] and not b["quality"]["grounded"]:
            lost.append(pair)
        if a["quality"]["grounded"] and b["quality"]["grounded"]:
            pairs.append(dict(pair=pair,**{u:None if a[u] is None or b[u] is None else b[u]-a[u] for u in ("tokens","seconds")}))
    spread={}
    for unit in ("tokens","seconds"):
        values=[p[unit] for p in pairs if p[unit] is not None]
        spread[unit]=dict(count=len(values),minimum=min(values) if values else None,
                          median=statistics.median(values) if values else None,maximum=max(values) if values else None)
    return dict(attempts=out,arms=arms,joint_pass_deltas=pairs,spread=spread,lost_native_passes=lost,
                comparability_reasons=sorted(mismatches),scope="descriptive, one previously public task")


def replay(root):
    inventory=json.loads((root/"evidence.json").read_bytes())
    require(set(inventory)=={"observations.json","grades.json","manifest.json","equivalent-spans.json"},"wrong evidence inventory")
    for name,digest in inventory.items():
        require(capture.sha((root/name).read_bytes())==digest,"changed evidence artifact")
    require(inventory["manifest.json"]==FROZEN,"changed pretrial freeze")
    manifest=json.loads((root/"manifest.json").read_bytes())
    require(manifest==capture.manifest(),"changed launch or grading inputs")
    inputs=[json.loads((root/name).read_bytes()) for name in ("observations.json","grades.json")]
    return compute(*inputs,manifest,json.loads((capture.HERE.parent/"oracle.json").read_bytes()),sources(root),json.loads((root/"equivalent-spans.json").read_bytes()))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--evidence",type=Path,default=capture.HERE)
    try:
        print(json.dumps(replay(parser.parse_args().evidence),indent=2))
    except (OSError,ValueError,KeyError,TypeError,IndexError) as err:
        sys.exit(f"Replay rejected evidence ({type(err).__name__}).")
