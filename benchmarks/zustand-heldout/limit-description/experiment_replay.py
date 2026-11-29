"""Verify the eight directed journeys, compute the preregistered decision, and exercise both controls."""
import argparse
import copy
import json
import math
from pathlib import Path
import sys

import study_capture as study
import matched_replay as quality
import native_trial

HERE=study.HERE
FROZEN="b7beade5b999badb6aca6846eb85ba4d230bfa9d414ecc3f86a776ddf6f0630d"
BEFORE="38e73bf9aeef360536f4ac42dab08af0ecd8b04a47ffba6e5bf2e383830f7e18"
AFTER="961f343b7bed5357d558ff649b3fdc753997ae6b4cc55ce100dab708c16210ca"
require=quality.require


def load(path):
    return json.loads(path.read_bytes())


def presentation_seen(row, manifest):
    arm=row["arm"];entries=row["presentation"];inventories=row["inventory"]
    expected={"before":BEFORE,"after":AFTER if arm=="candidate" else BEFORE}
    return bool(entries and inventories and all(inv==expected for inv in inventories) and all(
        entry["description_sha256"]==manifest["presentation_sha256"][arm]
        and entry["limit_declaration"]=="limit?: number;"
        and entry["description_tokens"]==manifest["expected_discovery_description_tokens"][arm]
        and entry["bounds_text_observed"] is (arm=="candidate") for entry in entries))


def calculate(rows, grades, manifest):
    require([{k:r[k] for k in ("slot","pair","arm")} for r in rows]==manifest["roster"]==study.ROSTER,
            "incomplete or changed roster")
    require(len(set(r["blind"] for r in rows))==8 and set(grades)=={r["blind"] for r in rows},"wrong blind grades")
    oracle=load(HERE.parent/"oracle.json");files=quality.sources(HERE.parent/"matched")
    alternatives=quality.equivalences(load(HERE.parent/"matched/equivalent-spans.json"),oracle,files)
    attempts=[];uncertain=set()
    for row in rows:
        if row["launched"]:
            require(row.get("manifest_sha256")==FROZEN and row.get("argv_matches_freeze") is True,"wrong launch")
            require(row.get("client_sha256")=="f86b8cfd3de94dc70763d251da3ff292e94f4a53ad41b81faab3619a7bcb626c" and
                    row.get("corpus_archive_sha256")=="c66fac4fa301555af20cd97996e50abcd2a8b1f2494225f99b7347df927e1f68","client/source differs")
        else:
            require(not row["usage_observations"] and row["seconds"] is None and row["process_status"] is None,"unlaunched observations")
        seconds=row["seconds"]
        require(seconds is None or (type(seconds) in (int,float) and math.isfinite(seconds) and seconds>=0),"invalid elapsed")
        usage=native_trial.normalized_tokens(dict(row,client="codex",version=manifest["client"]))
        require(usage==row["normalized_tokens"],"invalid provider normalization")
        model_ok=bool(row["requests"]) and all(req=={"model":manifest["model"],"effort":"low"} for req in row["requests"])
        calls=row["calls"]
        tools_ok=bool(calls) and all(c["tool"] in ("astrograph.search_code","astrograph.read_selected","exec_command","write_stdin")
                    and c["outcome"] in ("ok","failed") for c in calls) and any(c["outcome"]=="ok" for c in calls)
        delivered=presentation_seen(row,manifest)
        grade=quality.grade(row,grades[row["blind"]],oracle,files,model_ok and tools_ok,alternatives)
        if not delivered: uncertain.add("treatment delivery unverified")
        if not model_ok or not tools_ok or row["source_audit"]["scope"]!="only_corpus":
            uncertain.add("model, tool or isolation evidence insufficient")
        if not row["launched"] or seconds is None or usage is None:
            uncertain.add("incomplete scheduled or primary cost evidence")
        searches=row["searches"]
        rejections=None if searches is None or any(s["rejected_range"] is None for s in searches) else sum(s["rejected_range"] for s in searches)
        portable=row["portable"]
        attempts.append(dict(slot=row["slot"],arm=row["arm"],pair=row["pair"],quality=grade,launched=row["launched"],
            seconds=seconds,tokens=None if usage is None else usage["total"],usage=usage,delivered=delivered,
            invalid_limits=rejections,search_errors=None if searches is None or any(s.get("error") is None for s in searches)
            else sum(s["error"]!="none" for s in searches),calls=None if calls is None else len(calls),
            native_fallback_calls=None if calls is None else sum(c["tool"] in ("exec_command","write_stdin") for c in calls),
            tool_rounds=portable["model_tool_rounds"] if portable else None,
            discovery_tokens=None if not row["presentation"] else [d["description_tokens"] for d in row["presentation"]]))
    arms={a:quality.arm_report([r for r in attempts if r["arm"]==a]) for a in ("control","candidate")}
    pairs=[];lost=[]
    for pair in range(1,5):
        a,b=({r["arm"]:r for r in attempts if r["pair"]==pair}[k] for k in ("control","candidate"))
        if a["quality"]["grounded"] and not b["quality"]["grounded"]: lost.append(pair)
        if a["quality"]["grounded"] and b["quality"]["grounded"]:
            pairs.append(dict(pair=pair,**{k:None if a[k] is None or b[k] is None else b[k]-a[k] for k in ("tokens","seconds")}))
    deltas={k:None if any(a[k]["per_grounded"] is None for a in arms.values()) else
              arms["candidate"][k]["per_grounded"]-arms["control"][k]["per_grounded"] for k in ("tokens","seconds")}
    if any(d is None for d in deltas.values()): uncertain.add("undefined primary per-success cost")
    if uncertain: decision="inconclusive"
    elif lost or any(d>0 for d in deltas.values()): decision="reject"
    elif all(d<0 for d in deltas.values()) and all(a["quality"]["grounded"] for a in attempts): decision="accept-for-replication"
    else: decision="inconclusive"
    return dict(decision=decision,uncertainties=sorted(uncertain),arms=arms,attempts=attempts,joint_pass_deltas=pairs,
                lost_control_passes=lost,primary_deltas=deltas,scope="four pairs on one previously public task")


def controls(rows,grades,manifest,baseline):
    altered=copy.deepcopy(rows);decisions=copy.deepcopy(grades)
    candidates=[r for r in altered if r["arm"]=="candidate"]
    row=next((r for r in candidates if baseline["attempts"][r["slot"]-1]["quality"]["grounded"]),candidates[0])
    # Keep cost evidence identical when testing the scorer separately from live measurement.
    row["answer"]=json.dumps({"claims":[{"text":"The hook behaves as specified.",
                       "citations":[{"path":"src/vanilla/shallow.ts","start":1,"end":10}]}]})
    decision=decisions[row["blind"]];decision["answer_sha256"]=study.prior.sha(row["answer"].encode())
    for fact in decision["facts"].values():
        fact.update(correct=True,claims=[0])
    wrong=calculate(altered,decisions,manifest)
    quality_result=wrong["attempts"][row["slot"]-1]["quality"]
    require(not quality_result["grounded"] and all(not f["source_complete"] for f in quality_result["facts"].values()) and
            wrong["decision"]!="accept-for-replication","wrong source was accepted")
    for unit in ("seconds","tokens"):
        require(wrong["arms"]["candidate"][unit]["total"]==baseline["arms"]["candidate"][unit]["total"],"cost was lost")
    missing=copy.deepcopy(rows);missing[row["slot"]-1]["presentation"]=None
    absent=calculate(missing,grades,manifest)
    require(absent["decision"]=="inconclusive" and "treatment delivery unverified" in absent["uncertainties"],"missing treatment accepted")
    return dict(wrong_source=dict(slot=row["slot"],grounded=False,costs_preserved=True,reasons=quality_result["failure_reasons"]),
                missing_treatment=dict(slot=row["slot"],decision=absent["decision"],reasons=absent["uncertainties"]))


def replay(root=HERE):
    inventory=load(root/"evidence.json")
    require(set(inventory)=={"observations.json","grades.json","manifest.json"} and inventory["manifest.json"]==FROZEN,"wrong inventory")
    for key,value in inventory.items():
        require(study.prior.sha((root/key).read_bytes())==value,"changed public record")
    manifest=load(root/"manifest.json")
    require(study.prior.sha((HERE/"study_capture.py").read_bytes())==manifest["launcher_sha256"]
            and study.prior.sha((HERE/"proxy.py").read_bytes())==manifest["adapter_sha256"],"changed frozen launcher or adapter")
    require(manifest["oracle_sha256"]==study.prior.sha((HERE.parent/"oracle.json").read_bytes()) and
            manifest["frozen_prior_manifest_sha256"]==study.prior.sha((HERE.parent/"matched/manifest.json").read_bytes()),"changed rubric")
    rows,grades=load(root/"observations.json"),load(root/"grades.json")
    result=calculate(rows,grades,manifest)
    result["negative_controls"]=controls(rows,grades,manifest,result)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--evidence",type=Path,default=HERE)
    print(json.dumps(replay(p.parse_args().evidence),indent=2))
