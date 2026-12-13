"""Reconcile the stopped report with retained private receipts without launching a client."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import trial


def verify_source(call, corpus, oracle, coverage):
    if call["namespace"] != "mcp__astrograph" or call["name"] != "read_source" or not call["delivered"]:
        return
    for part in call["output"]:
        try:
            item = json.loads(part["text"])
        except (TypeError, KeyError, ValueError):
            continue
        if item.get("path") != oracle["path"] or "excerpt" not in item:
            continue
        source = (corpus / oracle["path"]).read_bytes()
        first, last = item["start_byte"], item["end_byte"]
        assert 0 <= first < last <= len(source)
        assert source[first:last] == item["excerpt"].encode()
        assert source[:first].count(b"\n") + 1 == item["start_line"]
        assert source[:last - 1].count(b"\n") + 1 == item["end_line"]
        for fact in oracle["facts"]:
            left, right = fact["lines"]
            coverage[fact["id"]] |= item["start_line"] <= left and right <= item["end_line"]


def check(root):
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    result = trial.read(here / "observations.json")
    plan_path = root / "focused-ordinary-dispatch-plan.json"
    plan = trial.read(plan_path)
    publication = result["publication"]
    freeze_path = here.relative_to(repo)
    freeze = json.loads(subprocess.check_output(["git", "show", f"{publication}:{freeze_path}/freeze.json"], cwd=repo))
    review = subprocess.check_output(["git", "show", f"{publication}:{freeze_path}/freeze-review.json"], cwd=repo)
    change = json.loads(subprocess.check_output(
        ["git", "show", f'{freeze["admitted_revision"]}:openspec/changes/qualify-focused-typescript-tool-offer/preflight.json'],
        cwd=repo,
    ))
    trial.verify_freeze_receipt(freeze, review, plan_path)
    trial.verify_inputs(plan)

    mapping = trial.read(root / "focused-ordinary-blind-map.json")
    grades_file = trial.read(root / "focused-ordinary-blind-grades-private.json")
    assert grades_file["reviewer"] == "blind"
    graded = grades_file["grades"]
    packets = {item["id"]: item for item in trial.read(Path(mapping["packets"]))["packets"]}
    assert set(mapping["slots"].values()) == {1, 2, 3, 4}
    assert {item["packet_id"] for item in graded} == set(mapping["slots"])
    grades = {mapping["slots"][item["packet_id"]]: item for item in graded}
    assert set(grades) == {1, 2, 3, 4}
    check_first = trial.verify_first_request
    prefixes = set()
    for slot, observed in zip(plan["slots"], result["attempts"], strict=True):
        assert observed["slot"] == slot["slot"]
        assert observed["first_offer_verified"] and not observed["frozen_protocol_verified"]
        assert observed["failure"] == "unexpected ambient AGENTS instructions"
        directory = Path(slot["trace_destination"]).parent
        assert trial.read(directory / "transport-inspection.json") == {
            "verified": False, "reason": "wrong task environment"
        }
        try:
            trial.inspect_trace(slot, trial.digest(plan_path))
        except ValueError as error:
            assert str(error) == "wrong task environment"
        else:
            raise ValueError("the frozen ordinary wrapper unexpectedly passed")

        def delivery_diagnostic(request, current_slot):
            # Leave recorded payloads untouched. Account for the rejected prefix
            # only to inspect actual deliveries and their source coordinates.
            adjusted = copy.deepcopy(request)
            first_user = next(item for item in adjusted["input"] if item.get("role") == "user")
            text = "".join(part["text"] for part in first_user["content"])
            prefix, marker, environment = text.partition("<environment_context>")
            assert marker and prefix.startswith("# AGENTS.md instructions")
            prefixes.add(hashlib.sha256(prefix.encode()).hexdigest())
            first_user["content"] = [{"type": "input_text", "text": marker + environment}]
            check_first(adjusted, current_slot)

        with patch.object(trial, "verify_first_request", delivery_diagnostic):
            diagnostic = trial.inspect_trace(slot, trial.digest(plan_path))
        assert diagnostic["complete_trace"]
        assert diagnostic["trace_payload_sha256"] == observed["diagnostic_trace_evidence_sha256"]
        oracle = change["source"][slot["source"]]
        coverage = {item["id"]: False for item in oracle["facts"]}
        for call in diagnostic["tool_calls"]:
            verify_source(call, Path(slot["cwd"]), oracle, coverage)
        assert all(coverage.values()) and coverage == observed["diagnostic_returned_exact_source_for_facts"]

        grade = grades[slot["slot"]]
        packet = packets[grade["packet_id"]]
        answer = trial.digest(directory / "answer")
        assert answer == packet["answer_sha256"] == grade["answer_sha256"] == observed["answer_sha256"]
        assert answer == hashlib.sha256(packet["answer"].encode()).hexdigest()
        assert grade["exact_citations"] == observed["diagnostic_citations_supported"]
        assert all(grade["semantics_complete"]) == observed["diagnostic_semantics_complete_for_both"]
        usage = [row["usage"] for row in map(json.loads, (directory / "events.jsonl").read_bytes().splitlines())
                 if row["type"] == "turn.completed"]
        assert usage == [observed["usage"]]
        if slot["source"] == "edited":
            lines = (Path(slot["cwd"]) / oracle["path"]).read_bytes().splitlines(keepends=True)
            for original, edited in zip(change["source"]["original"]["facts"], oracle["facts"], strict=True):
                left, right = original["lines"]
                assert hashlib.sha256(b"".join(lines[left - 1:right])).hexdigest() != edited["source_sha256"]
    assert len(prefixes) == 1
    assert result["outcome"]["name"] == "stopped"
    assert result["outcome"]["measured_savings"] is False
    assert result["certified_grounded_successes"] == 0
    return {"outcome": "stopped", "actual_offers_verified": 4, "ordinary_wrappers_rejected": 4,
            "exact_source_delivery_replayed": 4, "blind_grades_joined": len(grades),
            "reruns": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_directory", type=Path)
    print(json.dumps(check(parser.parse_args().review_directory)))
