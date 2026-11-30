"""One-hop, offline composition diagnostic over the shipped stdio operations."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "projector_replay", HERE.parent / "frontend-lab/behavior-trace/replay.py"
)
projector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(projector)
SEEDS = (("demos/birthday-house/inspection.tsx", "beamDistance"),
         ("demos/birthday-house/use-house-round.ts", "act"))
CAPS = dict(depth=1, operations=2, inspected_bytes=16384,
            delivered_bytes=16384, per_call_bytes=8192)
TIGHT_CAPS = dict(CAPS, inspected_bytes=1024, delivered_bytes=1024, per_call_bytes=512)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def checkout_id(root):
    # Opaque path-keyed checkout identity: fixed wire size, no private paths
    # in the saved transcript. Source content is separately pinned by Git blob.
    return hashlib.sha256(str(root.resolve()).encode()).hexdigest()


def verify_row(root, row):
    """Check coordinates and bytes against this checkout, never a sibling."""
    path = (root / row["path"]).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("outside checkout")
    data = path.read_bytes()
    a, b = row["start_byte"], row["end_byte"]
    if not (0 <= a < b <= len(data)
            and data[a:b] == row["excerpt"].encode()
            and data[:a].count(b"\n") + 1 == row["start_line"]
            and data[:b-1].count(b"\n") + 1 == row["end_line"]):
        raise ValueError("stale or invalid source span")
    return blob(data)


def empty_response():
    return dict(sources=[], evidence=[], bindings=[], cycles=[], unresolved=[],
                ambiguous=[], partial_coverage=False, truncation=[], failures=[])


def add_binding(response, root, seed, payload):
    """Intern source identity (checkout, path, blob) and exact half-open span."""
    indexes = []
    for role in ("import", "destination"):
        row = payload[role]
        digest = verify_row(root, row)
        source = dict(checkout=checkout_id(root), path=row["path"], blob=digest)
        if source not in response["sources"]:
            response["sources"].append(source)
        source_id = response["sources"].index(source)
        item = dict(source=source_id, **{k: v for k, v in row.items() if k != "path"})
        key = (source_id, row["start_byte"], row["end_byte"])
        index = next((i for i, old in enumerate(response["evidence"])
                      if (old["source"], old["start_byte"], old["end_byte"]) == key), None)
        if index is None:
            index = len(response["evidence"])
            response["evidence"].append(item)
        indexes.append(index)
    response["bindings"].append(dict(seed=list(seed), kind=payload["kind"],
                                      **dict(zip(("import", "destination"), indexes))))
    # Module cycles, not a claim of multi-hop relationship discovery. No edge
    # is expanded beyond the frozen depth of one.
    edges = []
    for binding in response["bindings"]:
        edges.append(tuple(response["sources"][response["evidence"][binding[r]]["source"]]["path"]
                           for r in ("import", "destination")))
    start, target = edges[-1]
    pending = [(target, [start, target])]
    while pending:
        node, chain = pending.pop()
        if node == start:
            response["cycles"].append(chain)
            break
        pending.extend((b, chain + [b]) for a, b in edges[:-1]
                       if a == node and (b == start or b not in chain))


def collect(server, root, seeds=SEEDS, caps=None, arm="composed"):
    """Bound both inspected tool results and the final composed serialization.

    The composed schema is a benchmark-local proposal, not a public MCP tool.
    A conservative pre-call reservation prevents starting work without enough
    remaining result budget. There are no speculative next-hop operations.
    """
    caps = dict(CAPS if caps is None else caps)
    response = empty_response()
    raw_results, inspected, operations, individual_delivered = [], 0, 0, 0
    seen = set()
    for seed in seeds:
        if seed in seen:
            continue
        seen.add(seed)
        if caps["depth"] < 1:
            response["truncation"].append("depth")
            break
        if operations >= caps["operations"]:
            response["truncation"].append("operations")
            break
        if caps["inspected_bytes"] - inspected < caps["per_call_bytes"]:
            response["truncation"].append("inspected_bytes")
            break
        operations += 1
        result = server.result("follow_import", dict(path=seed[0], name=seed[1],
                               max_result_bytes=caps["per_call_bytes"]))
        size = len(encoded(result))
        if size > caps["per_call_bytes"]:
            raise ValueError("tool violated serialized result cap")
        inspected += size
        raw_results.append(result)
        if arm == "individual":
            if individual_delivered + size > caps["delivered_bytes"]:
                response["truncation"].append("delivered_bytes")
                break
            individual_delivered += size
        payload = json.loads(result["content"][0]["text"])
        metadata = result.get("structuredContent", {})
        if metadata.get("source_coverage") == "partial" or payload.get("source_coverage") == "partial":
            response["partial_coverage"] = True
        if metadata.get("budget_truncated") or payload.get("budget_truncated"):
            response["truncation"].append("tool_result")
        status = payload.get("status")
        if status != "resolved":
            category = "ambiguous" if status == "ambiguous" else "unresolved"
            response[category].append(dict(seed=list(seed), result=payload))
            continue
        # Publish each binding atomically: never leave one endpoint as if the
        # relationship had been verified when the other endpoint is invalid.
        candidate = json.loads(json.dumps(response))
        try:
            add_binding(candidate, root, seed, payload)
        except (ValueError, KeyError, OSError) as exc:
            response["failures"].append(dict(seed=list(seed), error=str(exc)))
        else:
            if arm == "composed" and len(encoded(candidate)) > caps["delivered_bytes"]:
                response["truncation"].append("delivered_bytes")
                break
            response = candidate
    if arm == "composed" and len(encoded(response)) > caps["delivered_bytes"]:
        # Status details can themselves overflow (for example a long unresolved
        # reason). Fall back to an explicitly incomplete empty response. Never
        # trim excerpts or silently drop only part of a verified relationship.
        partial = response["partial_coverage"]
        response = empty_response()
        response["partial_coverage"] = partial
        response["truncation"] = ["delivered_bytes"]
        if len(encoded(response)) > caps["delivered_bytes"]:
            raise ValueError("cap cannot hold response metadata")
    return response, raw_results, dict(underlying_operations=operations,
                                     inspected_bytes=inspected,
                                     delivered_bytes=(len(encoded(response)) if arm == "composed"
                                                      else individual_delivered))


def expand(response):
    rows = []
    for item in response["evidence"]:
        source = response["sources"][item["source"]]
        rows.append(dict(path=source["path"], **{k: v for k, v in item.items() if k != "source"}))
    return rows


def grade(root, response, edited):
    """Independently pin both endpoints, including expected sibling identity."""
    labels = projector.labels(edited)
    missing = []
    verified_rows = set()
    for seed, src, dst in zip(SEEDS, (0, 4), (8, 7)):
        source, target = labels[src], labels[dst]
        data = (root / target[1]).read_bytes()
        start = data.index(b"function " + seed[1].encode() + b"(", target[5], target[6])
        expected = ((source[1], source[2], source[5], source[6]),
                    (target[1], target[2], start, target[6]))
        valid = False
        for binding in response["bindings"]:
            if binding["seed"] != list(seed):
                continue
            try:
                for role, (path, digest, a, b) in zip(("import", "destination"), expected):
                    item = response["evidence"][binding[role]]
                    identity = response["sources"][item["source"]]
                    row = dict(path=identity["path"], **{k: v for k, v in item.items() if k != "source"})
                    if not (identity == dict(checkout=checkout_id(root), path=path, blob=digest)
                            and (item["start_byte"], item["end_byte"]) == (a, b)
                            and verify_row(root, row) == digest):
                        raise ValueError("wrong pinned endpoint")
                valid = True
                verified_rows.update(binding[role] for role in ("import", "destination"))
            except (ValueError, OSError, KeyError, IndexError):
                continue
        if not valid:
            missing.append(seed[1])
    return dict(verified_bindings=2-len(missing), missing_bindings=missing,
                verified_endpoints=len(verified_rows),
                exact_source_bytes=sum(len(response["evidence"][i]["excerpt"].encode()) for i in verified_rows),
                labeled_spans_outside_slice=[x[0] for i, x in enumerate(labels) if i not in (0, 4, 7, 8)],
                note="Declaration endpoints exclude the export keyword in the labeled complete lines.")


def snapshot(binary, root, edited, caps):
    projector.verify_fixture(root, edited)
    assert subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).decode().strip() == projector.ORACLE["revision"]
    # Separate sessions, same ordered seeds, same binary and work ceilings.
    with projector.session(binary, root) as server:
        individual, baseline_raw, baseline_work = collect(server, root, caps=caps, arm="individual")
    with projector.session(binary, root) as server:
        composed, candidate_raw, work = collect(server, root, caps=caps)
    assert baseline_raw == candidate_raw, "arms retrieved different evidence"
    coverage = grade(root, composed, edited)
    assert grade(root, individual, edited) == coverage
    baseline_bytes = baseline_work["delivered_bytes"]
    return dict(tree="edited" if edited else "original", caps=caps, coverage=coverage,
                individual=dict(modeled_caller_round_trips=baseline_work["underlying_operations"],
                                underlying_operations=baseline_work["underlying_operations"],
                                inspected_bytes=baseline_work["inspected_bytes"], delivered_bytes=baseline_bytes),
                composed=dict(modeled_caller_round_trips=1, **work),
                lower_delivered_bytes_at_equal_coverage=work["delivered_bytes"] < baseline_bytes,
                response=composed, fallback=("none for two bindings; retrieve eight other spans separately"
                                            if coverage["verified_bindings"] == 2
                                            else "resume missing bindings with a larger cap"))


def observe_live_controls(binary, root):
    with projector.session(binary, root) as server:
        cycle, _, work = collect(server, root, (("a.ts", "b"), ("b.ts", "a")))
        assert len(cycle["bindings"]) == 2 and cycle["cycles"] == [["b.ts", "a.ts", "b.ts"]]
        unresolved, _, _ = collect(server, root, (("a.ts", "missing"),))
        assert unresolved["unresolved"] and not unresolved["ambiguous"]
    return dict(kind="live_controls", module_cycle=cycle["cycles"], cycle_work=work,
                unresolved=unresolved["unresolved"],
                ambiguous="scripted adapter control because the shipped resolver reports unresolved")


def live_controls(binary, prepared):
    if prepared is not None:
        return observe_live_controls(binary, prepared.resolve())
    # Keep writable controls outside the independently pinned projector worktrees.
    with tempfile.TemporaryDirectory(prefix="controls-", dir=HERE) as folder:
        root = Path(folder)
        (root / "a.ts").write_text("import { b } from './b';\nexport function a() { return 1; }\n")
        (root / "b.ts").write_text("import { a } from './a';\nexport function b() { return 2; }\n")
        return observe_live_controls(binary, root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("prepared", type=Path, help="existing original/edited projector worktrees; read only")
    parser.add_argument("--prepared-controls", type=Path, help="existing cycle fixture for read-only replay")
    args = parser.parse_args()
    binary, where = args.binary.resolve(), args.prepared.resolve()
    print(json.dumps(dict(kind="manifest", binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                         source_revision=projector.ORACLE["revision"], seeds=SEEDS, caps=CAPS, tight_caps=TIGHT_CAPS,
                         label_sha256=hashlib.sha256(projector.LABELS.read_bytes()).hexdigest(),
                         platform=platform.platform(), python=platform.python_version(),
                         serialization="compact ensure_ascii=False JSON UTF-8 of MCP result; no JSON-RPC envelope, requests or inventory")))
    snapshots = []
    for edited in (False, True):
        root = where / ("edited" if edited else "original")
        result = snapshot(binary, root, edited, CAPS)
        print(json.dumps(dict(kind="comparison", **result)))
        assert result["coverage"]["verified_bindings"] == 2
        snapshots.append(result)
        result = snapshot(binary, root, edited, TIGHT_CAPS)
        print(json.dumps(dict(kind="tight_cap", **result)))
        assert result["coverage"]["missing_bindings"]
        assert result["response"]["truncation"]
    # Reuse actual observations to challenge checkout identity and the same-name
    # game.ts distractor in the edited checkout; no fixture edits are needed.
    original, edited = snapshots
    stale = grade(where / "edited", original["response"], True)
    assert stale["missing_bindings"] == ["beamDistance", "act"]
    wrong = json.loads(json.dumps(edited["response"]))
    for source in wrong["sources"]:
        if source["path"].endswith("projector-game.ts"):
            source["path"] = source["path"].replace("projector-game.ts", "game.ts")
            source["blob"] = blob((where / "edited" / source["path"]).read_bytes())
    sibling = grade(where / "edited", wrong, True)
    assert sibling["missing_bindings"] == ["beamDistance", "act"]
    act = next(b for b in wrong["bindings"] if b["seed"][1] == "act")
    row = expand(wrong)[act["destination"]]
    # act is byte-identical in the distractor: checking excerpt bytes alone
    # would falsely accept it. The independently pinned binding rejects it.
    verify_row(where / "edited", row)
    print(json.dumps(dict(kind="negative_controls", stale_rejected=stale,
                         wrong_sibling_rejected=sibling, wrong_act_sibling_has_current_matching_bytes=True)))
    print(json.dumps(live_controls(binary, args.prepared_controls)))
    print(json.dumps(dict(kind="decision", byte_gate_passed=all(x["lower_delivered_bytes_at_equal_coverage"] for x in snapshots),
                         client_trial="defer; two supplied seeds model batching only, with no measured client cost benefit",
                         limits="one hop; not discovery, multi-hop tracing, runtime behavior, tokens, latency or adoption")))


if __name__ == "__main__":
    main()
