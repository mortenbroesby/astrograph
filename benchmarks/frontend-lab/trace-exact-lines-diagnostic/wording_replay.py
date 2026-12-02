"""Recompute the wording score and each model-selected tool outcome without dispatch."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
INPUTS_SHA256 = "272e121682b4f616a673ee27f5071dc9fa737b619ae531b688aa615c9acd6f0b"
DECODER_COMMIT = "42935709115e8b74b0b5f33164360785912c79e4"


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def authenticated_inputs():
    """Authenticate integrated source bytes without intermediate Git objects."""
    manifest = HERE / "replay-inputs.json"
    raw = manifest.read_bytes()
    if manifest.is_symlink() or sha256(raw).hexdigest() != INPUTS_SHA256:
        raise ValueError("Replay input manifest differs")
    root = HERE.parents[2]
    expected = {}
    for relative, digest in json.loads(raw).items():
        path = root / relative
        if not path.is_relative_to(root) or path.resolve() != path:
            raise ValueError(f"Invalid replay input path: {relative}")
        source = path.read_bytes()
        if sha256(source).hexdigest() != digest:
            raise ValueError(f"Replay input differs: {relative}")
        expected[path] = source
    return expected


def citation_control_reconciliation():
    """Retain historical identities alongside the different frozen controls."""
    historical = json.loads((HERE / "preregistered-roster.json").read_bytes())
    frozen = json.loads((HERE / "single-line-controls.json").read_bytes())
    by_case = {(row["control"], row["variant"]): row for row in frozen["rows"]}
    return [dict(control=row["control"], version=row["version"], historical=row,
                 frozen=by_case[(row["control"], row["version"])])
            for row in historical["roster_citation_controls"]]


def wording_gate(rows, roster):
    """Separate authenticated question/answer and citation quality from delivery.

    Call only after the frozen assessor binds exact final bytes to blind grades
    and authenticates the first request. Late supplier decoding is independent.
    """
    if [row["slot"] for row in rows] != list(range(1, 9)) or len(roster) != 8:
        raise ValueError("Retain eight ordered attempts")
    verified = []
    for row, plan in zip(rows, roster, strict=True):
        if (row["slot"], row["control"], row["source_version"], row["revised_question"]) != (
                plan["slot"], plan["control"], plan["source_version"], plan["revised_question"]):
            raise ValueError("Wording case differs from roster")
        verified.append(row["first_request"] is True
                        and row["question_sha256"] == plan["question_sha256"]
                        and row["terminal"]["state"] == "completed"
                        and bool(row["answer_sha256"]))
    original = sum(row["grounded"] for row in rows if not row["revised_question"])
    revised = sum(row["grounded"] for row in rows if row["revised_question"])
    return dict(protocol_verified=all(verified), original_grounded=original,
                revised_grounded=revised,
                citation_signal=all(verified) and revised == 4 and revised > original)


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
    expected = authenticated_inputs()
    freeze = json.loads(expected[HERE / "freeze.json"])
    predecessor = HERE.parent / "trace-direct-visibility"
    if git(decoder, "rev-parse", "HEAD").decode().strip() != DECODER_COMMIT or git(decoder, "status", "--porcelain"):
        raise ValueError("Expected the pinned, clean decoder checkout")
    support_file = predecessor / "supported_replay.py"
    raw = expected[support_file]
    if (support_file.is_symlink() or support_file.read_bytes() != raw
            or (HERE / support_file.name).exists() or (HERE / support_file.stem).exists()
            or "supported_replay" in sys.modules):
        raise ValueError("Unexpected supported replay helper or import shadow")
    supported_replay = ModuleType("supported_replay")
    supported_replay.__file__ = str(support_file)
    exec(compile(raw, str(support_file), "exec"), supported_replay.__dict__)
    sys.modules["supported_replay"] = supported_replay
    sys.path[:0] = [str(HERE), str(predecessor), str(decoder / "src")]
    supported_replay.execution_guard({path: raw for path, raw in expected.items()
                                      if path != support_file})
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
                wording=result["wording"], rows=rows, measured_savings=False,
                authenticated_wording=wording_gate(rows, roster),
                citation_control_reconciliation=citation_control_reconciliation())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private", "binary", "catalog", "decoder"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    roots = (args.private, args.binary, args.catalog, args.decoder)
    print(json.dumps(replay(*(path.resolve(strict=True) for path in roots)), indent=2, ensure_ascii=False))
