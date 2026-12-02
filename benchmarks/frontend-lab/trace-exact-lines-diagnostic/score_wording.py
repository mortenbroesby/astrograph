"""Score the fixed wording pairs using the predecessor's unchanged blind rubric."""
from unittest.mock import patch

import shared_inputs  # noqa: F401
import assess
from supported_replay import cited_tool_evidence
from paired_report import summarize
from wording_transport import observe


def plans_from_roster(private, roster):
    plans = []
    for row in roster:
        stage = private / row["private_stage"]
        path = stage / "plan.json"
        if stage.parent != private or stage.is_symlink() or path.is_symlink():
            raise ValueError("Invalid frozen stage")
        if assess.trial.sha(path) != row["plan_sha256"]:
            raise ValueError("Staged plan changed after freeze")
        plans.append(assess.trial.read(path))
    return plans


def score(private, freeze_digest, settings, labels, decoder):
    manifest = private / "wording-roster.json"
    if assess.trial.sha(manifest) != freeze_digest:
        raise ValueError("Scored roster differs from reviewed freeze")
    roster = assess.trial.read(manifest)["slots"]
    plans = plans_from_roster(private, roster)
    rows = assess.packet_rows(plans, retain_unresolved=True)
    by_slot = {entry["slot"]: entry for entry in roster}

    def transport(private, plan, settings, unpack):
        return observe(by_slot[plan["slot"]], private, plan, settings, unpack)

    with (patch.object(assess, "observe_transport", transport),
          patch.object(assess.citations, "cited_tool_evidence", cited_tool_evidence)):
        graded = assess.assess(private, rows, settings, labels, decoder)
    return dict(roster_sha256=freeze_digest, blind_grades_sha256=graded["blind_grades_sha256"],
                attempts=graded["rows"], wording=summarize(roster, graded["rows"]))
