"""Prepare and verify the private eight-attempt wording roster without running Codex."""
import argparse
import json
from pathlib import Path
import secrets

import shared_inputs  # noqa: F401
import preflight
import prepare
import qualification
import verify_matched_questions as matched


def freeze(destination, fixture_root, binary, catalog):
    trial = prepare.trial
    settings, client = preflight.pins(binary, catalog)
    labels = trial.read(qualification.LABELS)
    cases = [(control, version) for control in ("signal-garden", "pond")
             for version in ("original", "edited")]
    destination.mkdir(mode=0o700)
    slots = [destination / secrets.token_hex(16) for _ in range(8)]
    for index, stage in enumerate(slots):
        pair, member = divmod(index, 2)
        control, version = cases[pair]
        case = labels["interactions"][control]
        original = case["question"]
        if not original.endswith(matched.BASELINE_SUFFIX):
            raise ValueError(f"Original question changed for {control}")
        question = (original.removesuffix(matched.BASELINE_SUFFIX) + matched.EXACT_SUFFIX
                    if member != (0, 1, 1, 0)[pair] else original)
        prepare.plan_slot(stage, slots, index + 1, control, version, "candidate", question,
                          fixture_root / control / version, case["source_pins"][version],
                          binary, client)
    verified = matched.verify(destination, binary, opaque=True)
    manifest = {
        "scored": False,
        "provider_dispatches": 0,
        "historical_freeze_sha256": trial.sha(qualification.FREEZE),
        "historical_rubric_sha256": trial.sha(qualification.HERE / "grading.md"),
        "client_sha256": settings["client_sha256"],
        "adapter_sha256": settings["adapter_sha256"],
        "model_catalog_sha256": settings["model_catalog_sha256"],
        "model": settings["model"],
        "effort": settings["effort"],
        "available_schema_sha256": settings["available_schema_sha256"],
        "deadline_seconds": settings["inventory_deadline_seconds"],
        "slots": [row | {"private_stage": stage.name, "plan_sha256": trial.sha(stage / "plan.json")}
                  for row, stage in zip(verified, slots, strict=True)],
    }
    trial.write(destination / "wording-roster.json", manifest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("destination", "fixture_root", "binary", "catalog"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    roots = (args.destination, args.fixture_root, args.binary, args.catalog)
    result = freeze(*(path.resolve() for path in roots))
    print(json.dumps({"slots": len(result["slots"]), "provider_dispatches": result["provider_dispatches"]}))
