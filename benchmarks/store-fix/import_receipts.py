"""Reduce a completed collector export to the fields needed for offline review."""
import argparse
import hashlib
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_cohort(directory, grades, exports=None):
    freeze = load(directory / "freeze.json")
    rows = []
    for slot, arm in enumerate(freeze["arms"], start=1):
        folder = directory / f"slot-{slot}"
        receipt = load(folder / "receipt.json")
        if (receipt["slot"], receipt["arm"]) != (slot, arm):
            raise ValueError(f"Different slot identity in {folder.name}")
        events = []
        for raw in load(folder / "events.json"):
            # Retain exact usage, observed calls, payload sizes and status. Exclude
            # free-form final answers, model-generated command text and MCP content.
            if raw["type"] in ("turn.completed", "turn.failed", "error"):
                events.append(raw)
            elif raw["type"] == "item.completed":
                keys = ("type", "kind", "id", "server", "tool", "status", "exit_code",
                        "arguments_utf8_bytes", "result_utf8_bytes", "output_utf8_bytes")
                events.append({key: raw[key] for key in keys if key in raw})
        observations = receipt["usage_observations"]
        rows.append({
            **{key: receipt[key] for key in ("slot", "arm", "launch_attempted", "process_status",
                                               "timeout", "changed", "wall_seconds", "setup_seconds")},
            "usage": observations[-1] if observations else None,
            "usage_observations": observations, "events": events,
            "patch": (folder / "patch.diff").read_text(encoding="utf-8"),
            "success": grades[str(slot)],
        })
        if exports is not None:
            corpus = (exports / f"slot-{slot}" / "corpus").resolve()
            proofs = {}
            for name in receipt["changed"]:
                path = (corpus / name).resolve()
                if not path.is_relative_to(corpus):
                    raise ValueError(f"Outside export: {name}")
                proofs[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            rows[-1]["path_proofs"] = proofs
    return {"revision": freeze["corpus_revision"], "freeze": freeze["freeze"],
            "model": freeze["model_requested"], "slots": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("grades", type=Path, help="Independent boolean outcome keyed by slot")
    parser.add_argument("--exports", type=Path, help="Parent of final slot exports for patch byte hashes")
    args = parser.parse_args()
    print(json.dumps(read_cohort(args.directory, load(args.grades), args.exports), indent=2, ensure_ascii=False))
