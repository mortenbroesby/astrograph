"""Prepare blind answer packets, then verify grades and source delivery."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sys

import citations
import delivery
import first_request
import preflight
import prepare
import qualification

HERE = Path(__file__).resolve().parent
trial = prepare.trial
historical = trial.load("visibility_grade", HERE.parent / "trace-connecting-source/grade.py")
audit = first_request.guidance.audit


def terminal_answer(stage):
    final = historical.collect.completed_answer(stage)
    return final, trial.digest(final)


def attempt_status(slot, plan, retain_unresolved):
    launch, terminal = slot / "launch.json", slot / "terminal.json"
    if launch.is_file():
        trial.require(trial.read(launch)["plan"] == plan, "Launch differs from the frozen plan")
    if terminal.is_file():
        state = trial.read(terminal)
        trial.require(launch.is_file() and state["state"] in ("completed", "failed", "timeout", "launch-failed"),
                      "Invalid terminal receipt")
        return state
    trial.require(retain_unresolved, "Scored slot has no terminal receipt")
    process = slot / "process.json"
    if process.is_file():
        group = trial.read(process)["pgid"]
        trial.require(type(group) is int and group > 0, "Invalid retained process group")
        try:
            os.killpg(group, 0)
        except ProcessLookupError:
            pass
        else:
            raise ValueError(f"Slot {plan['slot']} still has a live process group")
    return dict(state="reserved-without-terminal" if launch.is_file() else "not-launched",
                exit_code=None, seconds=None)


def packet_rows(plans, retain_unresolved):
    rows = []
    for plan in plans:
        slot = Path(plan["stage"])
        state = attempt_status(slot, plan, retain_unresolved)
        try:
            raw, answer_sha = terminal_answer(slot)
        except (OSError, ValueError, KeyError, TypeError):
            raw, answer_sha = None, None
        binding = dict(interaction=plan["interaction"], variant=plan["variant"], answer_sha256=answer_sha,
                       source_manifest_sha256=plan["source_pin"]["manifest_sha256"],
                       criteria_sha256=trial.sha(qualification.FREEZE))
        rows.append((plan, state, raw, binding))
    return rows


def packets(private, rows):
    blind = private / "blind"
    blind.mkdir(mode=0o700)
    records, keys = [], []
    for plan, _, raw, binding in rows:
        key = secrets.token_hex(16)
        records.append(dict(id=key, answer=historical.parse_answer(raw) if raw is not None else None,
                            final_text=raw.decode() if raw is not None else None, **binding))
        keys.append(dict(id=key, slot=plan["slot"]))
    secrets.SystemRandom().shuffle(records)
    trial.write(blind / "answers.json", records)
    trial.write(private / "blind-key.json", keys)
    print(json.dumps({"blind_packets": len(records)}))


def shell_spans(events, root):
    commands, lines, seen = {}, set(), set()
    for kind, value in events:
        if kind == "call":
            call_id, invocation = value
            if invocation.get("tool_name") != "exec_command" or invocation.get("tool_namespace") not in (None, "functions"):
                continue
            args = invocation.get("payload", {}).get("arguments", {})
            if isinstance(args, str):
                args = json.loads(args)
            commands[call_id] = args.get("cmd", "")
            continue
        for item in value["input"]:
            call_id = item.get("call_id")
            if item.get("type") not in ("function_call_output", "custom_tool_call_output") or call_id not in commands:
                continue
            for text in historical.collect.parts(item.get("output")):
                identity = call_id, trial.digest(text.encode())
                if identity not in seen:
                    seen.add(identity)
                    lines.update(historical.collect.delivery.delivered_lines(text, commands[call_id], root))
    return lines


def observe_transport(private, plan, settings, unpack):
    stage = Path(plan["stage"])
    expected = settings["available_schema_sha256"] if plan["frozen_arm"] == "candidate" else None
    summary = audit.inspect(private, plan, dict(model=settings["model"], reasoning=settings["effort"]))
    required = ("launch_matches", "source_export_verified", "wrapper_scope_verified", "tool_inventory_verified",
                "shell_scope_verified")
    trial.require(summary["trace"] == "verified payload hashes" and all(summary.get(k) is True for k in required),
                  "Transport scope or payload audit did not pass")
    trace, requests, calls = first_request.guidance.requests(stage)
    first_request.verify(requests[0], plan["argv"][-1], settings["model"], settings["effort"], expected)
    if expected is None:
        for request in requests[1:]:
            first_request.inventory(request, False)
    events = list(delivery.trace_events(trace, audit))
    inventory = dict(first_request=True, schema_sha256=expected, trace_sha256=trial.sha(trace),
        event_sha256=summary["event_sha256"], first_tool=summary["first_tool"],
        selected_tools=[dict(namespace=call.get("tool_namespace"), name=call.get("tool_name")) for call in calls],
        provider_usage=summary["provider_usage"])
    try:
        spans = delivery.attribute_events(events, stage / "corpus", unpack, trial.authenticate)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError) as error:
        return inventory | {"delivery_error": type(error).__name__}, set()
    return inventory | spans, shell_spans(events, stage / "corpus")


def assess(private, rows, settings, labels, unpack):
    key = {record["slot"]: record["id"] for record in trial.read(private / "blind-key.json")}
    blind = trial.read(private / "blind/answers.json")
    votes = trial.read(private / "blind/grades.json")
    trial.require(len(key) == len(set(key.values())) == len(blind) == len(votes) == 8
                  and set(key.values()) == {row["id"] for row in blind} == {row["id"] for row in votes},
                  "Eight unique bound independent judgments required")
    packets_by_id = {row["id"]: row for row in blind}
    grades = {row["id"]: row for row in votes}
    reports, failures = [], []
    for plan, state, raw, binding in rows:
        slot = plan["slot"]
        grade = grades[key[slot]]
        packet = packets_by_id[key[slot]]
        historical.bound_grade(grade, packet, binding, raw)
        trial.require(packet["final_text"] == (raw.decode() if raw is not None else None),
                      "Blind packet prose differs from the final message")
        stage = Path(plan["stage"])
        report = dict(slot=slot, arm=plan["frozen_arm"], terminal=state, **binding)
        try:
            transport, shell = observe_transport(private, plan, settings, unpack)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError) as error:
            transport, shell = {"error": type(error).__name__, "first_request": False}, set()
        report["transport"] = transport
        verified = {k: grade[k] for k in ("factual_correctness", "active_source", "complete", "citation_support")}
        verdict, natural = {"citation_coverage": False}, []
        if raw is not None and all(verified.values()):
            try:
                projected = citations.project(raw, grade["claim_byte_ranges"], stage / "corpus")
                task = labels["interactions"][plan["interaction"]]
                support = grade["supporting_claim_indices"]
                verdict = trial.evidence(projected, plan["variant"], stage / "corpus", task, support)
                natural = citations.cited_tool_evidence(projected, verdict, task["tasks"][plan["variant"]],
                                                       transport.get("exact_spans", []), shell)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                verdict = {"citation_coverage": False, "error": type(error).__name__}
        report.update(blind_grade=verified, citation_audit=verdict, cited_astrograph_spans=natural,
                      grounded=state["state"] == "completed" and raw is not None and all(verified.values())
                      and verdict["citation_coverage"])
        if state["state"] in ("reserved-without-terminal", "not-launched"):
            failures.append(dict(slot=slot, requirement="terminal scored attempt retained"))
        if not transport["first_request"]:
            failures.append(dict(slot=slot, requirement="first-request transport verified"))
        elif "delivery_error" in transport:
            failures.append(dict(slot=slot, requirement="source delivery verified"))
        if plan["frozen_arm"] == "candidate" and (not report["grounded"] or not natural):
            failures.append(dict(slot=slot, requirement="complete trace and naturally retrieved cited source"))
        reports.append(report)
    return dict(freeze_sha256=trial.sha(qualification.FREEZE),
                blind_grades_sha256=trial.sha(private / "blind/grades.json"), rows=reports,
                outcome=dict(name="stopped" if failures else "qualified", failures=failures,
                             measured_savings=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("packets", "assess"))
    for name in ("private", "binary", "catalog", "preflight"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--decoder", type=Path)
    parser.add_argument("--retain-unresolved", action="store_true",
                        help="Record a stopped roster after the supervisor is gone")
    args = parser.parse_args()
    private, binary, catalog, raw_preflight = (getattr(args, name).resolve() for name in
                                              ("private", "binary", "catalog", "preflight"))
    labels = trial.read(qualification.LABELS)
    qualification.check_freeze(labels)
    settings, client = preflight.pins(binary, catalog)
    qualification.validate_preflight(raw_preflight, binary, catalog)
    plans = qualification.check_prepared(private, labels, binary, client)
    rows = packet_rows(plans, args.retain_unresolved)
    if args.action == "packets":
        packets(private, rows)
    else:
        decoder = args.decoder.resolve(strict=True)
        pin = preflight.revisions("-C", str(decoder), "rev-parse", "HEAD").decode().strip()
        trial.require(pin == "42935709115e8b74b0b5f33164360785912c79e4" and
                      not preflight.revisions("-C", str(decoder), "status", "--porcelain"), "Unexpected decoder")
        sys.path.insert(0, str(decoder / "src"))
        from jcodemunch_mcp.encoding.decoder import decode
        print(json.dumps(assess(private, rows, settings, labels, decode), indent=2))


if __name__ == "__main__":
    main()
