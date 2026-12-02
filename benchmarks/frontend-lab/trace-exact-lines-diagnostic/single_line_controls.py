"""Replay missing supporting lines against the unchanged source and scorer; no dispatch."""
import argparse
import json
from pathlib import Path

import shared_inputs  # noqa: F401
import citations
import prepare
import qualification
from verify_matched_questions import ordered_opaque_stages


def observation(root, facts, case, variant, truncate=None):
    raw, claims, support = b"", [], {}
    for fact in facts:
        lines = sorted({line for first, last in fact["alternatives"][0]
                        for line in range(first, last + 1)})
        if fact["id"] == truncate:
            lines = lines[:1]
        links = " ".join(f"[source]({fact['path']}#L{line})" for line in lines)
        prose = f"{fact['expected']} {links}".encode()
        support[fact["id"]] = [len(claims)]
        claims.append((len(raw), len(raw) + len(prose)))
        raw += prose + b"\n\n"
    projected = citations.project(raw, claims, root)
    result = prepare.trial.evidence(projected, variant, root, case, support)
    return dict(answer_sha256=prepare.trial.digest(raw),
                citation_coverage=result["citation_coverage"], missing=result["missing"])


def run(private):
    trial = prepare.trial
    labels = trial.read(qualification.LABELS)
    seen, rows = set(), []
    for stage in ordered_opaque_stages(private, trial):
        plan = trial.read(stage / "plan.json")
        name, variant = plan["interaction"], plan["variant"]
        if (name, variant) in seen:
            continue
        seen.add((name, variant))
        case = labels["interactions"][name]
        root = stage / "corpus"
        trial.verify_source(root, variant, case)
        facts = case["tasks"][variant]
        target = next(f for f in facts if f["id"] ==
                      ("world-owner" if name == "pond" else "garden-ref"))
        negative = observation(root, facts, case, variant, target["id"])
        positive = observation(root, facts, case, variant)
        if (negative["citation_coverage"] or negative["missing"] != [target["id"]]
                or not positive["citation_coverage"]):
            raise ValueError(f"Single-line citation control failed: {name} {variant}")
        rows.append(dict(control=name, variant=variant, source_pin=plan["source_pin"],
                         first_line_only=negative, all_required_single_lines=positive))
    if seen != {(name, variant) for name in ("pond", "signal-garden")
                for variant in ("original", "edited")}:
        raise ValueError("Missing source case")
    return dict(scored=False, provider_dispatches=0,
                labels_sha256=trial.sha(qualification.LABELS),
                rubric_sha256=trial.sha(qualification.HERE / "grading.md"), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    print(json.dumps(run(parser.parse_args().private.resolve()), indent=2))
