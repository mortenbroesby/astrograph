"""Recompute the wording score and each model-selected tool outcome without dispatch."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
FREEZE_COMMIT = "a7a3a53dcb0c7924f110bd4db2b2b9364202b9fe"
DECODER_COMMIT = "42935709115e8b74b0b5f33164360785912c79e4"


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def calls_for_attempt(stage, decode, assess):
    trace, _, _ = assess.first_request.guidance.requests(stage)
    by_runtime, calls, receipts = {}, {}, {}
    for row in assess.audit.rows(trace):
        event = row["payload"]
        kind = event["type"]
        if kind == "tool_call_started":
            invocation = assess.audit.event_payload(trace, event, "invocation_payload", "tool_invocation")
            if invocation.get("tool_namespace") != assess.delivery.ASTROGRAPH_NAMESPACE:
                continue
            key, cid = event["tool_call_id"], event["model_visible_call_id"]
            if not key or not cid or key in by_runtime or cid in calls:
                raise ValueError("Duplicate or missing tool-call identity")
            by_runtime[key] = cid
            calls[cid] = invocation
        elif kind == "tool_call_ended" and event["tool_call_id"] in by_runtime:
            cid = by_runtime[event["tool_call_id"]]
            result = assess.audit.event_payload(trace, event, "result_payload", "tool_result")
            item = result["response_item"]
            if (cid in receipts or result["type"] != "direct_response" or item["call_id"] != cid
                    or item["type"] != "function_call_output" or event["status"] not in ("failed", "completed")):
                raise ValueError("Invalid terminal tool-call receipt")
            receipts[cid] = dict(state=event["status"], item=item, seen=False)
        elif kind == "inference_started":
            request = assess.audit.event_payload(trace, event, "request_payload", "inference_request")
            for item in request["input"]:
                cid = item.get("call_id")
                if item.get("type") == "function_call_output" and cid in calls:
                    receipt = receipts.get(cid)
                    if receipt is None or item["output"] != receipt["item"]["output"]:
                        raise ValueError("Provider-visible output differs from the terminal receipt")
                    receipt["seen"] = True

    reports = []
    for cid, invocation in calls.items():
        tool = invocation["tool_name"]
        receipt = receipts.get(cid)
        if receipt is None or not receipt["seen"]:
            reports.append(dict(call_id=cid, tool=tool, state="unobserved", exact_spans=None))
            continue
        spans = []
        if receipt["state"] == "completed":
            events = [("call", (cid, invocation)), ("request", {"input": [receipt["item"]]})]
            spans = assess.delivery.attribute_events(events, stage / "corpus", decode,
                                                     assess.trial.authenticate)["exact_spans"]
        reports.append(dict(call_id=cid, tool=tool, state=receipt["state"], exact_spans=spans))
    return reports


def replay(private, binary, catalog, decoder):
    relative = HERE.relative_to(HERE.parents[2])
    freeze = json.loads(git(HERE, "show", f"{FREEZE_COMMIT}:{relative}/freeze.json"))
    diagnostic = {}
    for name, digest in freeze["diagnostic_inputs"].items():
        diagnostic[HERE / name] = (HERE / name).read_bytes()
        if sha256(diagnostic[HERE / name]).hexdigest() != digest:
            raise ValueError(f"Diagnostic helper changed after the freeze: {name}")
    predecessor = HERE.parent / "trace-direct-visibility"
    for name, digest in freeze["predecessor_inputs"].items():
        if sha256((predecessor / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Predecessor input changed after the freeze: {name}")
    if git(decoder, "rev-parse", "HEAD").decode().strip() != DECODER_COMMIT or git(decoder, "status", "--porcelain"):
        raise ValueError("Expected the pinned, clean decoder checkout")
    support_file = predecessor / "supported_replay.py"
    raw = git(HERE, "show", f"{FREEZE_COMMIT}:{relative.parent}/trace-direct-visibility/supported_replay.py")
    if (support_file.is_symlink() or support_file.read_bytes() != raw
            or (HERE / support_file.name).exists() or (HERE / support_file.stem).exists()
            or "supported_replay" in sys.modules):
        raise ValueError("Unexpected supported replay helper or import shadow")
    supported_replay = ModuleType("supported_replay")
    supported_replay.__file__ = str(support_file)
    exec(compile(raw, str(support_file), "exec"), supported_replay.__dict__)
    sys.modules["supported_replay"] = supported_replay
    sys.path[:0] = [str(HERE), str(predecessor), str(decoder / "src")]
    supported_replay.execution_guard(supported_replay.trusted_inputs() | diagnostic)
    import score_wording
    import preflight
    from jcodemunch_mcp.encoding.decoder import decode

    settings, _ = preflight.pins(binary, catalog)
    assess = score_wording.assess
    labels = assess.trial.read(assess.qualification.LABELS)
    supported_replay.strict_coordinates(labels)
    result = score_wording.score(private, freeze["private_roster_sha256"], settings, labels, decode)
    roster = assess.trial.read(private / "wording-roster.json")["slots"]
    grades = {row["id"]: row for row in assess.trial.read(private / "blind/grades.json")}
    keys = {row["slot"]: row["id"] for row in assess.trial.read(private / "blind-key.json")}
    rows = []
    for plan, attempt in zip(roster, result["attempts"], strict=True):
        if attempt["slot"] != plan["slot"]:
            raise ValueError("Scored attempts differ from roster order")
        stage = private / plan["private_stage"]
        version = plan["source_version"]
        case = labels["interactions"][plan["control"]]
        assess.trial.verify_source(stage / "corpus", version, case)
        transport = attempt["transport"]
        rows.append(dict(slot=plan["slot"], control=plan["control"], source_version=version,
                         revised_question=plan["revised_question"], terminal=attempt["terminal"],
                         source_manifest_sha256=attempt["source_manifest_sha256"],
                         question_sha256=transport.get("question_sha256"), answer_sha256=attempt["answer_sha256"],
                         first_request=transport.get("first_request"), first_tool=transport.get("first_tool"),
                         schema_sha256=transport.get("schema_sha256"), trace_sha256=transport.get("trace_sha256"),
                         event_sha256=transport.get("event_sha256"), provider_usage=transport.get("provider_usage"),
                         blind_grade=attempt["blind_grade"], grader_reason=grades[keys[plan["slot"]]].get("reason"),
                         citation_audit=attempt["citation_audit"], grounded=attempt["grounded"],
                         cited_astrograph_spans=attempt["cited_astrograph_spans"],
                         frozen_delivery_error=transport.get("delivery_error"),
                         calls=calls_for_attempt(stage, decode, assess)))
    return dict(roster_sha256=result["roster_sha256"], blind_grades_sha256=result["blind_grades_sha256"],
                wording=result["wording"], rows=rows, measured_savings=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private", "binary", "catalog", "decoder"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    roots = (args.private, args.binary, args.catalog, args.decoder)
    print(json.dumps(replay(*(path.resolve(strict=True) for path in roots)), indent=2, ensure_ascii=False))
