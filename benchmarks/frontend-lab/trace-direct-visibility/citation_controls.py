"""Exercise the complete, omitted-connection and stale-target citation controls."""
import argparse
import json
from pathlib import Path

from citations import project
from prepare import trial

HERE = Path(__file__).resolve().parent


def answer(facts, substitutions):
    final, claims, support = b"", [], {}
    for index, fact in enumerate(facts):
        path, ranges = substitutions.get(fact["id"], (fact["path"], fact["alternatives"][0]))
        links = " ".join(f"[source]({path}#L{first}-L{last})" for first, last in ranges)
        prose = f"{fact['expected']} {links}".encode()
        claims.append((len(final), len(final) + len(prose)))
        final += prose + b"\n\n"
        support[fact["id"]] = [index]
    return final, claims, support


def observation(root, case, variant, substitutions):
    final, claims, support = answer(case["tasks"][variant], substitutions)
    response = project(final, claims, root)
    result = trial.evidence(response, variant, root, case, support)
    return dict(answer_sha256=trial.digest(final), coverage=result["citation_coverage"], missing=result["missing"])


def run(root, labels):
    rows = []
    for name, case in labels["interactions"].items():
        prior = {fact["id"]: fact["path"] for fact in case["tasks"]["original"]}
        for variant, facts in case["tasks"].items():
            checkout = root / name / variant
            positive = observation(checkout, case, variant, {})
            connecting = next(f for f in facts if f["id"] == case["connecting_fact_ids"][variant][0])
            covered = {line for alt in connecting["alternatives"] for a, b in alt for line in range(a, b + 1)}
            length = len((checkout / connecting["path"]).read_bytes().splitlines())
            disjoint = next(line for line in range(1, length + 1) if line not in covered)
            omitted = observation(checkout, case, variant,
                {connecting["id"]: (connecting["path"], [(disjoint, disjoint)])})
            if not positive["coverage"] or omitted["coverage"] or omitted["missing"] != [connecting["id"]]:
                raise ValueError(f"Connecting citation control failed: {name} {variant}")
            stale = None
            if variant == "edited":
                wrong = {fact["id"]: (prior[fact["id"]], fact["alternatives"][0])
                         for fact in facts if fact["path"] != prior[fact["id"]]}
                stale = observation(checkout, case, variant, wrong)
                if not wrong or stale["coverage"] or set(stale["missing"]) != set(wrong):
                    raise ValueError(f"Stale target control failed: {name}")
            rows.append(dict(control=name, variant=variant, positive=positive, omitted=omitted, stale=stale))
    return dict(scored=False, labels_sha256=trial.sha(HERE / "source-labels.json"), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source_root.resolve(), trial.read(HERE / "source-labels.json")), indent=2))
