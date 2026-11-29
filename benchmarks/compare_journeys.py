"""Compare two raw Stage 0 native-pilot artifacts against the frozen trial schedule."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

if __package__:
    from . import measurement_replay as historical
    from . import native_trial
else:
    import measurement_replay as historical
    import native_trial

PILOT = historical.ROOT / "runs/native-pilot.json"
POLICY = "stage0-native-quality-v1"


class InvalidEvidence(ValueError):
    """A controlled diagnostic safe to include in the public decision."""


def check(condition, reason):
    if not condition:
        raise InvalidEvidence(reason)


def identity(row):
    return row["client"], row["id"], row["trial"]


def keyed(rows):
    check(isinstance(rows, list), "expected raw native-pilot attempt array")
    result = {}
    for row in rows:
        check(isinstance(row, dict) and type(row.get("trial")) is int, "invalid attempt identity")
        key = identity(row)
        check(key not in result, "duplicate attempt identity")
        result[key] = row
    return result


def validate_usage(client, usage):
    if usage is None:
        return
    if client == "codex":
        check(isinstance(usage, dict) and usage.keys() <= set(native_trial.USAGE_FIELDS)
              and all(v is None or native_trial.counter(v) is not None for v in usage.values()),
              "invalid Codex usage")
        for subset, total in (("cached_input_tokens", "input_tokens"), ("reasoning_output_tokens", "output_tokens")):
            if usage.get(subset) is not None and usage.get(total) is not None:
                check(usage[subset] <= usage[total], "inconsistent Codex usage subset")
        return
    amounts = {"totalNanoAiu", "totalPremiumRequestCost"}
    check(isinstance(usage, dict) and usage.keys() <= amounts | {"tokenDetails"}
          and all(usage.get(key) is None or native_trial.counter(usage[key]) is not None for key in amounts),
          "invalid Copilot usage")
    details = usage.get("tokenDetails")
    if details is None:
        return
    check(isinstance(details, dict) and details.keys() <= {"input", "output", "cache_read", "cache_write"},
          "invalid Copilot tokenDetails")
    for bucket in details.values():
        check(bucket is None or (isinstance(bucket, dict) and bucket.keys() <= {"tokenCount"}
              and (bucket.get("tokenCount") is None or native_trial.counter(bucket["tokenCount"]) is not None)),
              "invalid Copilot token bucket")


def validate_tool_calls(client, calls):
    check(isinstance(calls, list), "invalid tool_calls")
    for call in calls:
        if client == "codex":
            check(isinstance(call, dict) and call.keys() == {"name", "ok"}
                  and call["name"] == "command_execution" and type(call["ok"]) is bool, "invalid Codex tool_calls")
        else:
            check(isinstance(call, dict) and call.keys() == {"name"} and call["name"] in ("view", "glob", "grep", "rg"),
                  "invalid Copilot tool_calls")


def validate(raw, frozen):
    expected = set(frozen)
    check(not expected.difference(raw), "missing scheduled attempt")
    check(not set(raw).difference(expected), "unexpected attempt")
    fields = set.union(*(set(x) for x in frozen.values()))
    # All frozen sessions produced an answer, but future failed sessions can end without one.
    required_fields = fields - {"response", "reason"}
    for key, row in raw.items():
        check(not set(row).difference(fields), "unexpected field in raw evidence")
        missing = required_fields.difference(row)
        check(not missing, f"missing required fields: {', '.join(sorted(missing))}")
        validate_tool_calls(row["client"], row["tool_calls"])
        check(all(row[k] == frozen[key][k] for k in ("version", "model", "revision")),
              "incompatible client version, model or source revision")
        elapsed = row["elapsed_seconds"]
        check(elapsed is None or type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0,
              "invalid elapsed measurement")
        check(row["portable_transcript_tokens"] is None, "unexpected portable counter for historical protocol")
        check(type(row["process_status"]) is int or row["process_status"] in ("unavailable", "timeout"),
              "invalid process outcome")
        validate_usage(row["client"], row["native_usage"])


def control_rows(rows, control):
    result = copy.deepcopy(rows)
    group = sorted((row for row in result if row["client"] == "copilot" and row["id"] == "original-integrity-digest"),
                   key=identity)
    if control == "omit-failure":
        result.remove(group[1])
    elif control == "swap-grades":
        for field in ("response", "status"):
            group[0][field], group[1][field] = group[1][field], group[0][field]
        group[0]["reason"] = group[1].pop("reason")
    elif control == "cheaper-wrong-path":
        for row in result:
            if row["client"] == "codex" and row["id"] == "tiny-unit-price":
                row["elapsed_seconds"] /= 2
                if row["trial"] == 1:
                    row["response"]["path"] = "elsewhere.ts"
                    row["status"] = "failed"
    return result


def condition(data, frozen, report_path):
    digest = hashlib.sha256(data).hexdigest()
    rows = json.loads(data)
    indexed = keyed(rows)
    validate(indexed, frozen)
    pins = dict(historical.PINS, **{"runs/native-pilot.json": digest})
    report = historical.build_report(historical.ROOT, rows, pins)
    attempts = {}
    for row in report["attempts"]:
        if row["suite"] != "native-pilot":
            continue
        key = (row["client"], row["question"], row["trial"])
        saved = indexed[key]["status"]
        if saved == "unavailable" and indexed[key]["process_status"] == "unavailable":
            saved = "failed"
        check(row["verdict"] == saved, "saved verdict differs from frozen scorer")
        attempts[key] = row
    if report_path:
        supplied = json.loads(report_path.read_bytes())
        for field in ("schema_version", "scorer_revision", "pins", "attempts", "groups"):
            check(json.dumps(supplied[field], sort_keys=True) == json.dumps(report[field], sort_keys=True),
                  f"supplied report disagrees with evidence: {field}")
        # A report may have been replayed on another machine. The run provenance still has to match.
        claimed = dict(supplied["provenance"])
        expected = dict(report["provenance"])
        claimed.pop("replay_environment")
        expected.pop("replay_environment")
        check(claimed == expected, "supplied report disagrees with evidence: provenance")
    return digest, attempts


def metrics(rows):
    successes = sum(row["verdict"] == "passed" for row in rows)
    result = dict(attempts=len(rows), grounded_successes=successes, failures=len(rows) - successes,
                  success_rate=successes / len(rows), missing={})
    for metric, values in (("seconds", [r["elapsed_seconds"] for r in rows]),
                           ("tokens", [r["normalized_tokens"]["total"] if r["normalized_tokens"] else None
                                       for r in rows])):
        rate = historical.rate(values, successes)
        result[metric + "_per_grounded_success"] = rate
        result["total_" + metric] = None if None in values else sum(values)
        if rate is None:
            result["missing"][metric] = "zero grounded successes" if not successes else "incomplete numerator"
    return result


def compare(args):
    historical.replay_all()  # Verify frozen files, source bytes and loaded scorers before interpreting external evidence.
    frozen = keyed(json.loads(PILOT.read_bytes()))
    baseline = args.baseline.read_bytes()
    if args.control:
        check(hashlib.sha256(baseline).hexdigest() == historical.PINS["runs/native-pilot.json"],
              "synthetic control requires frozen baseline")
        candidate = json.dumps(control_rows(json.loads(baseline), args.control)).encode()
    else:
        candidate = args.candidate.read_bytes()
    a_id, a = condition(baseline, frozen, args.baseline_report)
    b_id, b = condition(candidate, frozen, args.candidate_report)
    same = a_id == b_id
    mode = "synthetic control" if args.control else ("same artifact replay" if same else "independent artifacts")
    losses, gains, pairs, groups = [], [], [], []
    for key in sorted(frozen):
        before, after = a[key], b[key]
        if before["verdict"] != after["verdict"]:
            (losses if before["verdict"] == "passed" else gains).append(key)
        pairs.append(dict(identity=key, baseline=before, candidate=after))
    for client, question in sorted({key[:2] for key in frozen}):
        keys = sorted(key for key in frozen if key[:2] == (client, question))
        joint = [k for k in keys if a[k]["verdict"] == b[k]["verdict"] == "passed"]
        group = dict(client=client, question=question, baseline=metrics([a[k] for k in keys]),
                     candidate=metrics([b[k] for k in keys]), joint_passes=len(joint))
        # The historical elapsed boundary is known; historical host and setup are unknown.
        # Cross-run differences cannot identify an implementation effect.
        deltas = []
        for k in joint:
            old, new = a[k], b[k]
            comparable = same or bool(args.control)
            seconds = [r["elapsed_seconds"] for r in (old, new)]
            usage = [r["normalized_tokens"] for r in (old, new)]
            deltas.append(dict(trial=k[2], seconds=round(seconds[1] - seconds[0], 10)
                               if comparable and None not in seconds else None,
                               tokens=usage[1]["total"] - usage[0]["total"]
                               if comparable and all(usage) else None))
        group["joint_pass_deltas"] = deltas
        groups.append(group)
    required = sorted(set(args.require or []))
    cost_gaps = []
    for metric in required:
        if not (same or args.control):
            cost_gaps.append(dict(metric=metric, reason="independent artifacts lack matched host and settings"))
        for group in groups:
            for side in ("baseline", "candidate"):
                if metric in group[side]["missing"]:
                    cost_gaps.append(dict(metric=metric, client=group["client"], question=group["question"],
                                          condition=side, reason=group[side]["missing"][metric]))
    if losses:
        decision, reason = "regression", "previously grounded attempt failed"
    elif cost_gaps:
        decision, reason = "incomparable", "required cost evidence unavailable"
    else:
        decision, reason = "no-regression", "no lost grounded attempt"
    return dict(schema_version=1, policy=POLICY, suite="native-pilot", mode=mode,
                decision=decision, reason=reason, required_costs=required, cost_gaps=cost_gaps,
                baseline_sha256=a_id, candidate_sha256=b_id, scorer_revision=historical.SCORER_REVISION,
                labels_sha256=historical.PINS["questions.json"], synthetic_control=args.control,
                required_invariants=["frozen source identity", "exact citation", "answer correctness"],
                untested_invariants=["post-edit freshness", "cross-worktree isolation", "reliability under contention"],
                performance_claim_eligible=False,
                cost_scope=("diagnostic differences on injected evidence" if args.control else
                            "deterministic replay" if same else "historical host and settings unavailable for pairing"),
                losses=losses, gains=gains, pairs=pairs, groups=groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=PILOT)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--candidate", type=Path, default=PILOT)
    source.add_argument("--control", choices=("cheaper-wrong-path", "swap-grades", "omit-failure"))
    parser.add_argument("--baseline-report", type=Path)
    parser.add_argument("--candidate-report", type=Path)
    parser.add_argument("--require", action="append", choices=("seconds", "tokens"),
                        help="require comparable complete cost evidence for every scheduled group (repeatable)")
    args = parser.parse_args()
    try:
        report = compare(args)
        print(json.dumps(report, allow_nan=False, indent=2))
        return {"no-regression": 0, "regression": 1, "incomparable": 2}[report["decision"]]
    except InvalidEvidence as error:
        reason = str(error)
    except OSError:
        reason = "evidence file unavailable"
    except (KeyError, TypeError, AttributeError, OverflowError, RecursionError, ValueError):
        reason = "malformed or unverifiable evidence"
    print(json.dumps(dict(schema_version=1, policy=POLICY, required_costs=sorted(set(args.require or [])),
                          decision="incomparable", reason=reason)))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
