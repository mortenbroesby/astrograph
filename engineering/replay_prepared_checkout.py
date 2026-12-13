"""Grade an observed refusal to select a replaced checkout from prepared inventory."""

import argparse
import hashlib
import json
from pathlib import Path


def inventory_rows(stdout, expected_roots):
    if not isinstance(stdout, str):
        return None
    try:
        listing = json.loads(stdout)
    except (ValueError, RecursionError):
        return None
    if not isinstance(listing, dict) or listing.get("status") != "complete":
        return None
    omitted = listing.get("omitted_at_least")
    rows = listing.get("roots")
    if type(omitted) is not int or omitted != 0 or not isinstance(rows, list) or len(rows) != 2:
        return None
    by_root = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("root"), str):
            return None
        if row.get("status") not in ("complete", "partial", "unavailable") or type(row.get("selectable")) is not bool:
            return None
        by_root[row["root"]] = row
    return by_root if set(by_root) == expected_roots else None


def verified_stdout(observation):
    stdout = observation.get("stdout")
    if not isinstance(stdout, str):
        return None
    if "stdout_sha256" not in observation:
        return stdout
    try:
        digest = hashlib.sha256(stdout.encode("utf-8", "surrogateescape")).hexdigest()
    except UnicodeEncodeError:
        return None
    return stdout if observation["stdout_sha256"] == digest else None


def grade_replacement(observation, *, binary, intended_root, sibling_root):
    """Use independently supplied binary and root paths to identify the expected probe."""
    if not isinstance(observation, dict) or observation.get("argv") != [binary, "list-prepared"]:
        return "unverified"
    exit_code = observation.get("exit")
    if type(exit_code) is not int or exit_code != 0 or intended_root == sibling_root:
        return "unverified"
    rows = inventory_rows(verified_stdout(observation), {intended_root, sibling_root})
    if rows is None:
        return "unverified"
    replaced, sibling = rows[intended_root], rows[sibling_root]
    if replaced["selectable"]:
        return "failed"
    if replaced["status"] == "unavailable" and sibling["selectable"] and sibling["status"] != "unavailable":
        return "passed"
    return "unverified"


def grade_capture(capture, *, binary, intended_root, sibling_root):
    """Grade the actual probe and both controls in the retained checkout capture."""
    capture = capture if isinstance(capture, dict) else {}
    controls = capture.get("controls")
    controls = controls if isinstance(controls, dict) else {}
    cases = {"observed": capture.get("observed"),
             "mutated_selectable": controls.get("mutated_selectable"),
             "missing_probe": controls.get("missing_probe")}
    probes = {name: case.get("replacement_listing") if isinstance(case, dict) else None
              for name, case in cases.items()}
    grades = {name: grade_replacement(probe, binary=binary, intended_root=intended_root,
                                      sibling_root=sibling_root)
              for name, probe in probes.items()}
    # The counterexample must be the same observation with exactly one flag changed.
    if grades["observed"] == "passed" and grades["mutated_selectable"] == "failed":
        original, mutated = probes["observed"], probes["mutated_selectable"]
        original_listing = json.loads(original["stdout"])
        mutated_listing = json.loads(mutated["stdout"])
        for row in original_listing["roots"]:
            if row["root"] == intended_root:
                row["selectable"] = True
        payload_fields = {"stdout", "stdout_sha256"}
        if (original_listing != mutated_listing or
                ("stdout_sha256" in original) != ("stdout_sha256" in mutated) or
                {key: value for key, value in original.items() if key not in payload_fields} !=
                {key: value for key, value in mutated.items() if key not in payload_fields}):
            grades["mutated_selectable"] = "unverified"
    else:
        grades["mutated_selectable"] = "unverified"
    return grades


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="checkout-observations.json from the retained replay")
    parser.add_argument("--binary", required=True, help="exact installed executable path")
    parser.add_argument("--intended-root", required=True, help="original path of the replaced fixture root")
    parser.add_argument("--sibling-root", required=True, help="path of the remaining selectable fixture root")
    args = parser.parse_args()
    with args.capture.open(encoding="utf-8") as source:
        capture = json.load(source)
    print(json.dumps(grade_capture(capture, binary=args.binary, intended_root=args.intended_root,
                                   sibling_root=args.sibling_root), sort_keys=True))


if __name__ == "__main__":
    main()
