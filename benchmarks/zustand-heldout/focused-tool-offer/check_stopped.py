"""Audit the recorded stop offline using public records or retained private receipts."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch


FOCUSED_PATH = Path("benchmarks/zustand-heldout/focused-tool-offer")
PREFLIGHT_PATH = Path("benchmarks/complete-request-preflight")
STOP_MERGE = "57de818d839bc13bad3a712d6f71fb7c1a12b595"
STOP_ARCHIVE = "3129b923e1d5ecba4ecb2f02a28541069a6ccdc9"
PREFLIGHT_MERGE = "501368a6debf3d8389d3eacddb1464251bbb472d"


def public_file(repo, revision, path):
    git_env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")
    try:
        original = subprocess.check_output(
            ["git", "show", f"{revision}:{path.as_posix()}"],
            cwd=repo, env=git_env, stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as error:
        raise ValueError(f"Git pin unavailable for {path} at {revision}") from error
    raw = (repo / path).read_bytes()
    if raw != original:
        raise ValueError(f"{path} differs from Git pin {revision}")
    return raw


def public_stop(repo):
    freeze = json.loads(public_file(repo, STOP_MERGE, FOCUSED_PATH / "freeze.json"))
    review_bytes = public_file(repo, STOP_MERGE, FOCUSED_PATH / "freeze-review.json")
    observations = json.loads(public_file(repo, STOP_MERGE, FOCUSED_PATH / "observations.json"))
    review = json.loads(review_bytes)
    if hashlib.sha256(review_bytes).hexdigest() != freeze["review_sha256"] or review["verdict"] != "accepted":
        raise ValueError("Frozen review digest or verdict differs")

    checklist = Path("openspec/changes/archive/2026-12-13-qualify-focused-typescript-tool-offer/tasks.md")
    archive = public_file(repo, STOP_ARCHIVE, checklist).decode("utf-8")
    receipt = {"candidate": "be6820c9974677226db0adc381618f116f785947",
               "review_sha256": "daa74d979011bc73858cbadeed1eff136152d43118627458319b39ec737768ed",
               "merge_commit": STOP_MERGE}
    if any(f"`{value}`" not in archive for value in receipt.values()):
        raise ValueError("Missing historical receipt reference in pinned archive")

    slots, attempts = freeze["slots"], observations["attempts"]
    keys = ("slot", "source", "profile")
    if ([slot["slot"] for slot in slots] != [1, 2, 3, 4]
            or [tuple(row[key] for key in keys) for row in attempts] !=
            [tuple(slot[key] for key in keys) for slot in slots]):
        raise ValueError("Public attempts differ from the ordered frozen slots")
    if not all(row["terminal"] == "completed" and row["first_offer_verified"] is True
               and row["frozen_protocol_verified"] is False
               and row["failure"] == "unexpected ambient AGENTS instructions" for row in attempts):
        raise ValueError("Public terminal, offer or context disposition differs")
    outcome = observations["outcome"]
    if (outcome["name"] != "stopped" or outcome["measured_savings"] is not False
            or observations["certified_grounded_successes"] != 0):
        raise ValueError("Unsupported public qualification or savings claim")
    return {
        "historical_receipt_reference": receipt,
        "historical_outcome": outcome["name"],
        "public_slots": [row["slot"] for row in attempts],
        "historical_completed_terminals": len(attempts),
        "historical_matching_offers": len(attempts),
        "historical_invalid_ordinary_requests": len(attempts),
        "historical_usage": {key: sum(row["usage"][key] for row in attempts) for key in attempts[0]["usage"]},
        "historical_diagnostics": observations["diagnostics"],
        "historical_certified_grounded_successes": observations["certified_grounded_successes"],
        "ordinary_product_performance": "unmeasured",
    }


def public_preflight(repo):
    directory = PREFLIGHT_PATH / "evidence"
    artifacts = {name: public_file(repo, PREFLIGHT_MERGE, directory / f"{name}.json")
                 for name in ("freeze", "clean", "ambient")}
    with patch.object(sys, "path", [str(repo / PREFLIGHT_PATH), *sys.path]):
        import preflight

    freeze = preflight.parse(artifacts["freeze"])
    pin = hashlib.sha256(artifacts["freeze"]).hexdigest()
    verdicts = {name: preflight.verdict(freeze, preflight.parse(artifacts[name]), pin)
                for name in ("clean", "ambient")}
    if not verdicts["clean"]["passed"] or verdicts["ambient"]["mismatches"] != ["request.input"]:
        raise ValueError("Public clean or ambient preflight control differs")
    return verdicts


def check_public():
    repo = Path(__file__).resolve().parents[3]
    return {
        **public_stop(repo),
        "public_preflight": public_preflight(repo),
        "private_replay": "unverified_missing_original_receipts",
        "reservations_created": 0,
        "client_launches": 0,
    }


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
    import trial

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
    parser.add_argument("review_directory", type=Path, nargs="?")
    parser.add_argument("--public", action="store_true", help="audit only the pinned public records")
    args = parser.parse_args()
    if args.public == (args.review_directory is not None):
        parser.error("supply either --public or a private review directory")
    print(json.dumps(check_public() if args.public else check(args.review_directory)))
