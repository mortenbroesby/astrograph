"""Reconstruct every predispatch input from the stock pins and staged files."""
import json
from pathlib import Path
import sys
import shared_inputs  # noqa: F401
import preflight
import qualification
import verify_matched_questions as matched


def verify(private, binary, catalog):
    trial = qualification.prepare.trial
    settings, _ = preflight.pins(binary, catalog)
    stored = trial.read(private / "wording-roster.json")
    verified = matched.verify(private, binary, opaque=True)
    stages = matched.ordered_opaque_stages(private, trial)
    rows = [row | dict(private_stage=stage.name, plan_sha256=trial.sha(stage / "plan.json"))
            for row, stage in zip(verified, stages, strict=True)]
    wanted = {key:settings[key] for key in ("client_sha256", "adapter_sha256", "model_catalog_sha256",
                                           "model", "effort", "available_schema_sha256")}
    wanted.update(scored=False, provider_dispatches=0, slots=rows,
                  deadline_seconds=settings["inventory_deadline_seconds"],
                  historical_freeze_sha256=trial.sha(qualification.FREEZE),
                  historical_rubric_sha256=trial.sha(qualification.HERE / "grading.md"))
    if stored != wanted:
        raise ValueError("Frozen manifest differs from reconstructed stock pins and plans")
    return trial.sha(private / "wording-roster.json")


if __name__ == "__main__":
    print(json.dumps({"verified_roster_sha256":verify(*(Path(arg).resolve() for arg in sys.argv[1:]))}))
