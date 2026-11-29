"""Reproduce the prespecified scheduler association from raw matched observations."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paired_resources


def classify(pair, phase, index):
    rows = [pair["observations"][arm] for arm in ("baseline", "candidate")]
    result = dict(pair=pair["number"], graded_delta_seconds=None,
                  cpu_seconds=[None, None], involuntary_switch_delta=None)
    if any(row["status"] != "passed" for row in rows):
        return dict(result, outcome="failed")
    elapsed = rows[1]["graded_seconds"][phase] - rows[0]["graded_seconds"][phase]
    result["graded_delta_seconds"] = elapsed
    switches = []
    for i, row in enumerate(rows):
        proc = row["processes"][index]
        cpu = [proc["user_seconds"], proc["system_seconds"]]
        result["cpu_seconds"][i] = None if None in cpu else sum(cpu)
        switches.append(proc["involuntary_switches"])
    if None not in switches:
        result["involuntary_switch_delta"] = switches[1] - switches[0]
    baseline, candidate = result["cpu_seconds"]
    if None in (baseline, candidate, result["involuntary_switch_delta"]):
        outcome = "missing"
    elif elapsed == 0:
        outcome = "time_tie"
    elif min(baseline, candidate) <= 0 or abs(candidate - baseline) > 0.1 * max(baseline, candidate):
        outcome = "cpu_ineligible"
    else:
        delta = result["involuntary_switch_delta"]
        if elapsed < 0:
            delta = -delta
        outcome = "more" if delta > 0 else "fewer" if delta < 0 else "equal"
    return dict(result, outcome=outcome)


def compare(report):
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    summary = paired_resources.summaries(report)
    if any(report.get(key) != value for key, value in summary.items()):
        raise ValueError("saved summary differs from observations")
    if (report["schema_version"] != 2 or report["kind"] != "equal-mode"
            or report["repeat"] != protocol["pairs"] or report["mode"] != protocol["mode"]
            or report["corpus_revision"] != protocol["corpus_revision"]
            or not report["platform"].lower().startswith(("darwin-", "macos-"))
            or set(report["executable_sha256"].values()) != {protocol["binary_sha256"]}
            or set(report["revisions"].values()) != {protocol["binary_revision"]}):
        raise ValueError("study identity differs from frozen protocol")
    if any(proc["reason"] == "collector disabled"
           for pair in report["pairs"] for row in pair["observations"].values()
           for proc in row["processes"]):
        raise ValueError("collector disabled in frozen scheduler study")
    phases = {}
    for i, phase in enumerate(("cold", "restart")):
        rows = [classify(pair, phase, i) for pair in report["pairs"]]
        counts = Counter(row["outcome"] for row in rows)
        eligible = counts["more"] + counts["equal"] + counts["fewer"]
        conclusion = "inconclusive"
        if eligible >= 2:
            conclusion = "consistent_positive" if counts["more"] == eligible else "mixed_or_absent"
        phases[phase] = dict(pairs=rows, counts=counts, eligible=eligible, conclusion=conclusion)
    return phases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", nargs="?", type=Path, default=HERE / "study.json")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(json.loads(args.study.read_bytes())), indent=2, allow_nan=False))
    except (ValueError, OSError, TypeError, KeyError, IndexError, AttributeError, OverflowError) as error:
        parser.exit(2, f"Invalid study: {error}\n")
