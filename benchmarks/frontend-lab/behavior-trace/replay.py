"""Replay source discovery over public stdio and grade its evidence independently."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from selected_stdio import Stdio

ORACLE = json.loads((HERE.parent / "birthday-house-oracle.json").read_text())
LABELS = (
    HERE.parents[2]
    / "openspec/changes/trace-frontend-behavior/projector-trace-labels.md"
)
PREFIX = Path("demos/birthday-house")
BUDGET = 1024 * 1024
PER_CALL = 8192


def labels(edited):
    text = LABELS.read_text()
    blobs = {}
    for left, a, right, b in re.findall(
        r"^\| `([\w.-]+)` \| `([0-9a-f]{40})` \| `([\w.-]+)` \| `([0-9a-f]{40})`",
        text,
        re.M,
    ):
        blobs[left] = (str(PREFIX / (right if edited else left)), b if edited else a)
    spans = []
    for name, file, first, last, a, b, c, d in re.findall(
        r"^\| ([^|]+?) \| `([\w.-]+)` \| (\d+)–(\d+) \| `(\d+)\.\.(\d+)` \| `(\d+)\.\.(\d+)`",
        text,
        re.M,
    ):
        spans.append(
            (
                name,
                *blobs[file],
                int(first),
                int(last),
                int(c if edited else a),
                int(d if edited else b),
            )
        )
    assert len(spans) == 12 and len(blobs) == 4
    return spans


def grade(root, rows, edited):
    missing = []
    by_path = {}
    for name, path, blob, first, last, a, b in labels(edited):
        if path not in by_path:
            data = (root / path).read_bytes()
            digest = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            covered = set()
            for r in rows:
                if r.get("path") != path:
                    continue
                lo, hi = r["start_byte"], r["end_byte"]
                if not (
                    0 <= lo < hi <= len(data)
                    and data[lo:hi] == r["excerpt"].encode()
                    and data[:lo].count(b"\n") + 1 == r["start_line"]
                    and data[: hi - 1].count(b"\n") + 1 == r["end_line"]
                ):
                    missing.append("invalid citation " + path)
                    continue
                covered.update(range(lo, hi))
            by_path[path] = data, digest, covered
        data, digest, covered = by_path[path]
        if digest != blob or any(
            i not in covered and data[i : i + 1] != b"\n" for i in range(a, b)
        ):
            missing.append(name)
    return missing


class Trace:
    def __init__(self, server, budget):
        self.server = server
        self.budget = budget
        self.used = 0
        self.calls = 0
        self.rows = []
        self.edges = []
        self.coverage = Counter()
        self.seen = set()

    def call(self, tool, **args):
        key = (tool, tuple(sorted(args.items())))
        if key in self.seen or self.budget - self.used < PER_CALL:
            return []
        self.seen.add(key)
        result = self.server.result(tool, dict(args, max_result_bytes=PER_CALL))
        size = len(
            json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode()
        )
        assert size <= PER_CALL
        self.used += size
        self.calls += 1
        payload = json.loads(result["content"][0]["text"])
        metadata = result.get("structuredContent", {})
        for flag in ("occurrences_omitted", "budget_truncated"):
            if metadata.get(flag) or (isinstance(payload, dict) and payload.get(flag)):
                self.coverage[flag] += 1
        if metadata.get("source_coverage") == "partial":
            self.coverage["partial_source"] += 1
        if isinstance(payload, dict):
            if payload.get("status") != "resolved":
                return []
            self.edges.append((args["name"], payload["import"], payload["destination"]))
            payload = [payload["import"], payload["destination"]]
        self.rows.extend(payload)
        return payload


def discover(server, question, budget):
    t = Trace(server, budget)
    # The place and literal cues are taken from the user's question.
    feature = re.search(r"In (.+?),", question)[1].lower().replace(" ", "-")
    phrases = [
        phrase
        for phrase in (
            "attic projector",
            "glass plate",
            "one dial",
            "reveal",
            "release",
        )
        if phrase in question.lower()
    ]
    paths = set()
    for phrase in phrases:
        rows = t.call("search_code", mode="lexical", query=phrase, limit=10)
        paths.update(
            r["path"]
            for r in rows
            if feature in Path(r["path"]).parts and not r["path"].endswith(".test.ts")
        )
    ignored = {
        "if", "tr", "return", "function", "useState",
        "useEffect", "useRef", "map", "useCallback",
    }
    # Expand the discovered UI and reducer wiring by call sites, definitions,
    # imports and JSX props visible in returned excerpts.
    for _ in range(5):
        prior = len(t.rows)
        # Follow visibly called imports before spending the budget on
        # declaration and occurrence results. Each resolution can expose
        # the next call site in the same pass.
        for _ in range(5):
            previous = len(t.rows)
            for path in sorted(paths):
                snippets = "\n".join(
                    row["excerpt"] for row in t.rows if row["path"] == path
                )
                calls = set(re.findall(r"(?<![.\w])([a-zA-Z_]\w*)\s*\(", snippets))
                local = set(re.findall(r"function (\w+)\s*\(", snippets))
                for name in sorted(calls - local - ignored):
                    for row in t.call("follow_import", path=path, name=name):
                        if feature in Path(row["path"]).parts:
                            paths.add(row["path"])
            if len(t.rows) == previous:
                break
        excerpts = "\n".join(r["excerpt"] for r in t.rows if r["path"] in paths)
        names = set(re.findall(r"\b([a-zA-Z_]\w*)\s*\(", excerpts))
        props = set(re.findall(r"\b(\w+)=\{\1\}", excerpts))
        definitions = set(re.findall(r"function (\w+)\s*\(", excerpts))
        for name in sorted(names | props):
            if name in ignored:
                continue
            # Only traverse names whose exact definition or uses relate to
            # words already in the behavior question or to component wiring.
            for path in sorted(paths.copy()):
                if budget - t.used < PER_CALL:
                    return t
                in_file = "\n".join(r["excerpt"] for r in t.rows if r["path"] == path)
                if name not in in_file:
                    continue
                if re.search(
                    r"import[^;]*\b" + re.escape(name) + r"\b[^;]*from ['\"]\.", in_file
                ):
                    for r in t.call("follow_import", path=path, name=name):
                        paths.add(r["path"])
                if name in definitions:
                    t.call(
                        "search_code",
                        mode="declarations",
                        query=name,
                        include=path,
                        limit=2,
                    )
                if (
                    name in props
                    or name in definitions
                    or re.search(r"\b" + name + r"\([^\n;]*\)", in_file)
                ):
                    t.call(
                        "search_code",
                        mode="occurrences",
                        query=name,
                        path=path,
                        limit=10,
                    )
        if len(t.rows) == prior:
            break
    return t


def list_tools(server):
    server.process.stdin.write(
        '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}\n'
    )
    server.process.stdin.flush()
    reply = json.loads(server.process.stdout.readline())
    assert {"search_code", "follow_import", "read_selected"} <= {
        r["name"] for r in reply["result"]["tools"]
    }
    return len(
        json.dumps(reply["result"], ensure_ascii=False, separators=(",", ":")).encode()
    )


def session(binary, root):
    return Stdio(binary, root, dict(os.environ, ASTROGRAPH_NO_CACHE="1"))


def verify_fixture(root, edited):
    for _, path, blob, *_ in labels(edited):
        assert (
            subprocess.check_output(["git", "hash-object", str(root / path)])
            .decode()
            .strip()
            == blob
        ), path


def negative_evidence(control, observed, missing_operation, **details):
    assert observed, control
    print(json.dumps(dict(kind="negative_control", control=control, rejected=True,
                          observed=observed, missing_operation=missing_operation,
                          **details), sort_keys=True), flush=True)


def invalidate_selection(binary, root, edited):
    ui = root / PREFIX / "inspection.tsx"
    data = ui.read_bytes()
    with session(binary, root) as server:
        def select():
            return next(r for r in server.lookup("aimingMessage") if r.path == str(PREFIX / "inspection.tsx"))

        old = select()
        try:
            ui.write_bytes(data + b"\n// reversible selection invalidation\n")
            old_status = server.read(old.handle).status
            assert old_status == "stale"
            new = select()
            new_status = server.read(new.handle).status
            assert new_status == "current", new_status
        finally:
            ui.write_bytes(data)
        restored_status = server.read(new.handle).status
        assert restored_status == "stale"
    verify_fixture(root, edited)
    negative_evidence("invalidated_selection", [old_status, restored_status],
                      "select current source again", tree=root.name,
                      old_handle_status=old_status, new_handle_status=new_status,
                      new_handle_after_restore_status=restored_status)


def prepare(where, repository, binary):
    left, right = where / "original", where / "edited"
    where.mkdir(parents=True, exist_ok=False)
    subprocess.run(["git", "init", "-q", left], check=True)
    # The CI fixture stores this object only in FETCH_HEAD.
    subprocess.run(
        [
            "git",
            "-C",
            left,
            "fetch",
            "-q",
            "--depth=1",
            repository.as_uri(),
            ORACLE["revision"],
        ],
        check=True,
    )
    subprocess.run(
        ["git", "-C", left, "checkout", "-q", "--detach", ORACLE["revision"]],
        check=True,
    )
    subprocess.run(
        ["git", "-C", left, "worktree", "add", "-q", "--detach", right, "HEAD"],
        check=True,
    )
    verify_fixture(left, False)
    verify_fixture(right, False)
    invalidate_selection(binary, left, False)
    with session(binary, right) as server:
        selection = next(
            r
            for r in server.lookup("aimingMessage")
            if r.path.endswith("/inspection.tsx")
        )
        game = right / PREFIX / "game.ts"
        (game.parent / "projector-game.ts").write_bytes(
            game.read_bytes().replace(b"s.horizontal - 1", b"s.horizontal - 2")
        )
        for name in ("inspection.tsx", "use-house-round.ts"):
            p = game.parent / name
            data = p.read_bytes()
            assert data.count(b"from './game'") == 1
            p.write_bytes(data.replace(b"from './game'", b"from './projector-game'"))
        assert server.read(selection.handle).status == "stale"
    verify_fixture(right, True)
    invalidate_selection(binary, right, True)
    # This counterexample keeps a plausible feedback function but hides it
    # from the player. Replay against the mutated worktree before restoring it.
    ui = right / PREFIX / "inspection.tsx"
    data = ui.read_bytes()
    assert data.count(b"{aimingMessage(game, miss)}") == 1
    try:
        ui.write_bytes(
            data.replace(b"{aimingMessage(game, miss)}", b"Constant feedback")
        )
        with session(binary, right) as server:
            counterexample = discover(server, ORACLE["question"], BUDGET)
        exposed = [
            r["excerpt"]
            for r in counterexample.rows
            if r["path"] == str(PREFIX / "inspection.tsx")
        ]
        assert any("Constant feedback" in excerpt for excerpt in exposed)
        assert all("{aimingMessage(game, miss)}" not in excerpt for excerpt in exposed)
        gaps = grade(right, counterexample.rows, True)
        assert "Status renders feedback from the game and miss flag" in gaps
        negative_evidence("constant_status", gaps, "restore and retrieve the rendered feedback call")
    finally:
        ui.write_bytes(data)
    verify_fixture(right, True)


def snapshot(binary, root, edited, budget):
    assert (
        subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"])
        .decode()
        .strip()
        == ORACLE["revision"]
    )
    verify_fixture(root, edited)
    with session(binary, root) as server:
        discovery_bytes = list_tools(server)
        if discovery_bytes <= budget:
            trace = discover(server, ORACLE["question"], budget - discovery_bytes)
            trace.used += discovery_bytes
            trace.calls += 1
        else:
            # Measure the mandatory offer before admitting it to the trace.
            # An unaffordable offer leaves no budgeted calls or source evidence.
            trace = Trace(server, 0)
    gaps = grade(root, trace.rows, edited)
    # The two resolved imports must connect to the active game module.
    spans = labels(edited)
    for name, src, dst in (("beamDistance", 0, 8), ("act", 4, 7)):
        source, target = spans[src], spans[dst]
        target_data = (root / target[1]).read_bytes()
        decl = target_data.index(
            b"function " + name.encode() + b"(", target[5], target[6]
        )
        if not any(
            n == name
            and i["path"] == source[1]
            and d["path"] == target[1]
            and (i["start_byte"], i["end_byte"]) == (source[5], source[6])
            and (d["start_byte"], d["end_byte"]) == (decl, target[6])
            and i["excerpt"].encode()
            == (root / source[1]).read_bytes()[source[5] : source[6]]
            and d["excerpt"].encode() == target_data[decl : target[6]]
            for n, i, d in trace.edges
        ):
            gaps.append("unverified import " + source[0])
    if not gaps:
        spans = labels(edited)
        _, path, _, _, _, start, end = spans[8]
        distance = next(
            d["excerpt"]
            for n, _, d in trace.edges
            if n == "beamDistance" and d["path"] == path
        )
        h, v = map(
            int, re.search(r"horizontal - (\d+)\).*vertical - (\d+)", distance).groups()
        )
        print(
            json.dumps(
                dict(
                    expected_facts_supported_by_current_spans=True,
                    target=[h, v],
                    release="Lit wick records the miss and dispatches project.",
                    feedback="One step prompts one dial; farther away points to the glass plate.",
                    state="With an inserted slide and lit wick, distance zero reveals the picture; a miss preserves both dials.",
                    citations=[
                        dict(
                            fact=name,
                            path=path,
                            blob=blob,
                            lines=[lo, hi],
                            bytes=[a, b],
                            returned_intervals=sorted(
                                {
                                    (max(a, r["start_byte"]), min(b, r["end_byte"]))
                                    for r in trace.rows
                                    if r["path"] == path
                                    and r["end_byte"] > a
                                    and r["start_byte"] < b
                                }
                            ),
                        )
                        for name, path, blob, lo, hi, a, b in spans
                    ],
                )
            ),
            flush=True,
        )
    print(
        json.dumps(
            dict(
                tree=root.name,
                calls=trace.calls,
                result_bytes=trace.used,
                budget=budget,
                discovery_bytes=discovery_bytes,
                discovery_admitted=discovery_bytes <= budget,
                tool_omissions=trace.coverage,
                omitted=gaps,
                dynamic_runtime="unobserved",
            )
        ),
        flush=True,
    )
    assert trace.used <= budget
    return trace, gaps


def replay(where, binary):
    original, edited = where / "original", where / "edited"
    common = ["rev-parse", "--path-format=absolute", "--git-common-dir"]
    assert subprocess.check_output(
        ["git", "-C", original, *common]
    ) == subprocess.check_output(["git", "-C", edited, *common])
    for _ in range(2):
        before, missing = snapshot(binary, original, False, BUDGET)
        assert not missing, missing
        after, missing = snapshot(binary, edited, True, BUDGET)
        assert not missing, missing
    stale = grade(edited, before.rows, True)
    negative_evidence("stale_citation", stale, "retrieve current edited-tree citations")
    missing = grade(
        original, [r for r in before.rows if r["path"] != labels(False)[0][1]], False
    )
    negative_evidence("missing_fact", missing, "retrieve the omitted UI evidence")
    wrong = [
        dict(r, path=str(PREFIX / "game.ts"))
        if r["path"] == str(PREFIX / "projector-game.ts")
        else r
        for r in after.rows
    ]
    wrong_gaps = grade(edited, wrong, True)
    assert "Distance" in wrong_gaps
    negative_evidence("wrong_tree", wrong_gaps, "follow the current import to its destination")
    # Keep a genuine citation to the adjacent, unrelated darkroom function.
    # Remove every row covering the distance decision, even when it also
    # supports another fact.
    label = ORACLE["negative"]
    path = label["path"]
    source = (original / path).read_bytes().splitlines(keepends=True)
    lo, hi = label["lines"]
    start = sum(map(len, source[: lo - 1]))
    excerpt = b"".join(source[lo - 1 : hi]).rstrip(b"\r\n")
    sibling = dict(
        path=path,
        start_byte=start,
        end_byte=start + len(excerpt),
        start_line=lo,
        end_line=hi,
        excerpt=excerpt.decode(),
    )
    _, _, _, _, _, begin, end = labels(False)[8]
    others = [
        row
        for row in before.rows
        if row["path"] != path or row["end_byte"] <= begin or row["start_byte"] >= end
    ]
    sibling_gaps = grade(original, [*others, sibling], False)
    assert "Distance" in sibling_gaps
    negative_evidence("sibling", sibling_gaps, "retrieve the distance declaration")
    constrained, gaps = snapshot(binary, original, False, 2 * PER_CALL)
    recovery = (
        "continue retrieval with sufficient budget"
        if constrained.calls
        else "fit tool discovery in the budget before retrieval"
    )
    negative_evidence("constrained_budget", gaps, recovery)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("repository", type=Path)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--prepared", type=Path)
    modes.add_argument("--prepare", type=Path)
    args = p.parse_args()
    binary = args.binary.resolve()
    if args.prepared:
        replay(args.prepared.resolve(), binary)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            where = args.prepare.resolve() if args.prepare else Path(tmp) / "fixture"
            prepare(where, args.repository.resolve(), binary)
            replay(where, binary)


if __name__ == "__main__":
    main()
