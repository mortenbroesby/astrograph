"""Freeze, stage and launch the fixed held-out roster from reviewed inputs."""
import argparse
import json
from pathlib import Path

import citation_controls
import preflight
import prepare
from slots import run_slot

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCOPE = str(HERE.relative_to(ROOT))
FREEZE = HERE / "freeze.json"
LABELS = HERE / "source-labels.json"


def roster(labels):
    return [dict(slot=i, control=control, version=version, arm=arm,
                 source=labels["interactions"][control]["source_pins"][version],
                 question_sha256=prepare.trial.digest(labels["interactions"][control]["question"].encode()))
            for i, (control, version, arm) in enumerate(prepare.ordered_roster(labels), 1)]


def artifacts():
    tracked_inputs = sorted(p for p in HERE.iterdir() if p.is_file() and p.name != FREEZE.name)
    return {p.name: prepare.trial.sha(p) for p in tracked_inputs}


def check_freeze(labels):
    frozen = prepare.trial.read(FREEZE)
    for name, digest in frozen["artifacts"].items():
        path = HERE / name
        preflight.require(path.is_file() and path.parent == HERE and prepare.trial.sha(path) == digest,
                          f"Frozen artifact differs: {name}")
    preflight.require(frozen["roster"] == roster(labels), "Frozen roster differs")
    return frozen


def validate_preflight(private, binary, catalog):
    plans, settings = preflight.check(private, binary, catalog)
    observed = preflight.observe(private, plans, settings)
    preflight.require(observed == prepare.trial.read(HERE / "preflight-observations.json"),
                      "Authenticated preflight differs from its stored receipt")
    return settings


def prepare_scored(private, labels, binary, client, freeze):
    preflight.require(private.parent == Path("/private/tmp"), "Unexpected scored directory")
    plans = prepare.stages(labels, binary, client, private)
    prepare.trial.write(private / "dry-preparation.json", dict(plans=plans, dispatched=False,
                 client_sha256=prepare.trial.sha(client), binary_sha256=prepare.trial.sha(binary),
                 freeze_sha256=prepare.trial.sha(FREEZE), approved_main=freeze["approved_main"]))
    return prepare.verify_prepared(private, labels, binary, client)


def check_prepared(private, labels, binary, client):
    preflight.require(private.parent == Path("/private/tmp") and not private.stat().st_mode & 0o077,
                      "Scored receipt directory is not private")
    preparation = prepare.trial.read(private / "dry-preparation.json")
    preflight.require(preparation["freeze_sha256"] == prepare.trial.sha(FREEZE), "Preparation belongs to another freeze")
    return prepare.verify_prepared(private, labels, binary, client)


def dispatch(private, plans, catalog, freeze):
    revision = preflight.revisions("rev-parse", "HEAD").decode().strip()
    preflight.require(not preflight.revisions("status", "--porcelain"), "Clean committed freeze required")
    preflight.require(not preflight.revisions("diff", "--name-only", freeze["approved_main"], "HEAD", "--",
                                             ".", f":(exclude){SCOPE}"), "Changes outside the qualification scope")
    for name in (FREEZE.name, *freeze["artifacts"]):
        path = HERE / name
        preflight.require(path.read_bytes() == preflight.revisions("show", f"HEAD:{path.relative_to(ROOT)}"),
                          f"Uncommitted frozen artifact: {name}")
    acceptance = prepare.trial.read(private / "freeze-acceptance.json")
    preflight.require(acceptance["independent_review"] is True and acceptance["accepted"] is True
                      and acceptance["revision"] == revision
                      and acceptance["freeze_sha256"] == prepare.trial.sha(FREEZE)
                      and acceptance["preparation_sha256"] == prepare.trial.sha(private / "dry-preparation.json"),
                      "Independent acceptance is missing or stale")
    for plan in plans:
        stage = Path(plan["stage"])
        if (stage / "terminal.json").exists():
            continue
        preflight.require(not (stage / "launch.json").exists(),
                          f"Slot {plan['slot']} has an unresolved reservation. Preserve it without rerunning.")
        state = run_slot(stage, plan, catalog, freeze["scored_deadline_seconds"],
                         Path.home() / ".codex/auth.json")
        print(json.dumps({"slot": plan["slot"], "state": state}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "prepare", "verify", "dispatch"))
    for name in ("private", "source_root", "binary", "catalog", "preflight"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    private, root, binary, catalog, raw_preflight = (getattr(args, name).resolve() for name in
                                                     ("private", "source_root", "binary", "catalog", "preflight"))
    labels = prepare.trial.read(LABELS) | {"fixture_root": str(root)}
    settings, client = preflight.pins(binary, catalog)
    if args.action == "freeze":
        preflight.require(not FREEZE.exists(), "Preserve the previous freeze before changing it")
        validate_preflight(raw_preflight, binary, catalog)
        preflight.require(citation_controls.run(root, labels) == prepare.trial.read(HERE / "citation-controls.json"),
                          "Citation controls differ from their stored receipt")
        prepare.trial.write(FREEZE, dict(approved_main=settings["approved_main"],
            scored_deadline_seconds=settings["inventory_deadline_seconds"],
            artifacts=artifacts(), roster=roster(labels)))
        return
    frozen = check_freeze(labels)
    validate_preflight(raw_preflight, binary, catalog)
    if args.action == "prepare":
        prepare_scored(private, labels, binary, client, frozen)
        return
    plans = check_prepared(private, labels, binary, client)
    if args.action == "dispatch":
        dispatch(private, plans, catalog, frozen)
    else:
        print(json.dumps({"verified_plans": len(plans), "freeze_sha256": prepare.trial.sha(FREEZE)}))


if __name__ == "__main__":
    main()
