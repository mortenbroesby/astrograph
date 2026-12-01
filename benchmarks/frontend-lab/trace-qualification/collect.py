"""Audit the private live receipts and project delivery indicators."""
import argparse
from collections import Counter
import json
from pathlib import Path

import qualification as q

LEGACY_AUDIT = q.ROOT / "benchmarks/native-cli-trial/audit.py"


def wire_diagnostics(audit, slot, plan):
    """Match distinctive source text in provider-visible tool outputs."""
    traces = list((slot / "traces").rglob("trace.jsonl"))
    if len(traces) != 1:
        return None
    trace = traces[0]
    delivered = []
    offered = set()
    called = Counter()
    broker_limits = []
    for row in audit.rows(trace):
        event = row["payload"]
        if event["type"] == "tool_call_started":
            call = audit.event_payload(trace, event, "invocation_payload", "tool_invocation")
            if call.get("tool_namespace") == "mcp__astrograph":
                called[call["tool_name"]] += 1
            if call.get("tool_name") == "tool_search":
                arguments = call.get("payload", {}).get("arguments")
                if isinstance(arguments, dict):
                    broker_limits.append(arguments.get("limit"))
        if event["type"] != "inference_started":
            continue
        request = audit.event_payload(trace, event, "request_payload", "inference_request")
        tools = request.get("tools", []) + [
            tool for item in request["input"] for tool in item.get("tools", [])
        ]
        for group in tools:
            if group.get("name") == "mcp__astrograph":
                offered.update(tool["name"] for tool in group["tools"])
        for item in request["input"]:
            if item.get("type") not in ("function_call_output", "custom_tool_call_output"):
                continue
            output = item.get("output")
            if isinstance(output, str):
                delivered.append(output)
            elif isinstance(output, list):
                delivered.extend(part.get("text", "") for part in output if isinstance(part, dict))
    root = Path(plan["stage"]) / "corpus" / "demos/birthday-house"
    active = "game.ts" if plan["variant"] == "original" else "projector-game.ts"
    anchors = {
        "dialog_forwards_callback": ("index.tsx", 262),
        "overlay_forwards_callback": ("index.tsx", 174),
        "project_action": ("inspection.tsx", 311),
        "active_rule": (active, 60),
        "ui_active_import": ("inspection.tsx", 5),
        "round_active_import": ("use-house-round.ts", 2),
    }
    present = {}
    for key, (path, line) in anchors.items():
        expression = (root / path).read_text().splitlines()[line - 1].strip()
        escaped = json.dumps(expression, ensure_ascii=False)[1:-1]
        present[key] = any(expression in output or escaped in output for output in delivered)
    return dict(delivery_indicators=present, offered_mcp_tools=sorted(offered),
                mcp_calls_by_tool=dict(called), broker_search_limits=broker_limits)


def split_citations(answer):
    """Split long citations for diagnostics while preserving their source coverage."""
    claims = []
    for claim in answer["claims"]:
        citations = []
        for citation in claim["citations"]:
            start, end = citation["start"], citation["end"]
            if type(start) is int and type(end) is int and 1 <= start <= end and end - start >= 8:
                citations.extend(dict(citation, start=i, end=min(end, i + 7))
                                 for i in range(start, end + 1, 8))
            else:
                citations.append(citation)
        claims.append(dict(claim, citations=citations))
    return dict(answer, claims=claims)


def collect(private):
    audit = q.load("qualification_receipt_audit", LEGACY_AUDIT)
    freeze_path = q.HERE / "freeze.json"
    freeze = q.read(freeze_path)
    settings = freeze["settings"]
    view = {"model": settings["model"], "reasoning": settings["effort"]}
    plans = q.read(private / "preparation.json")["plans"]
    q.require([(p["slot"], p["variant"], p["frozen_arm"]) for p in plans] ==
              [(p["slot"], p["variant"], p["arm"]) for p in freeze["roster"]], "unexpected roster")
    result = []
    for plan in plans:
        slot = private / f"slot-{plan['slot']}"
        q.require(plan["freeze_sha256"] == q.sha(freeze_path), "receipt freeze differs")
        q.require((slot / "terminal.json").is_file(), "missing terminal receipt")
        q.verify_source(Path(plan["stage"]) / "corpus", plan["variant"], freeze)
        observed = audit.inspect(private, plan, view)
        observed["variant"] = plan["variant"]
        observed["treatment"] = plan["frozen_arm"]
        result.append(observed | (wire_diagnostics(audit, slot, plan) or {}))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    args = parser.parse_args()
    print(json.dumps(collect(args.private.resolve()), indent=2))
