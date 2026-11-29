"""Generic, offline scoped-answer grading rules; toy inputs only before oracle release."""
import argparse
import base64
import hashlib
import re
import sys
import json
from pathlib import Path, PurePosixPath


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def claim_grade(claims, votes, facts, view, files, lines, anchors):
    require(len(votes) == len(claims), "claim judgments do not cover the answer")
    by_path = {file["path"]: key for key, file in files.items()}
    require(len(by_path) == len(files), "duplicate source paths")
    required = {name: {(anchor["file"], number) for number in range(anchor["start"], anchor["end"] + 1)}
                for name, anchor in anchors.items()}
    relevant = {fact: set().union(*(required[a] for alt in alternatives for a in alt))
                for fact, alternatives in facts.items()}
    covered = {fact: set() for fact in facts}
    abstained = set()
    problems = []
    for index, (claim, vote) in enumerate(zip(claims, votes)):
        require(isinstance(claim, dict) and set(claim) == {"text", "citations"} and
                isinstance(claim["text"], str) and claim["text"].strip() and
                isinstance(claim["citations"], list), "malformed claim")
        require(isinstance(vote, dict) and set(vote) == {"kind", "facts"} and
                vote["kind"] in ("assertion", "abstention", "unsupported") and
                isinstance(vote["facts"], list) and set(vote["facts"]) <= set(facts),
                "invalid blind claim judgment")
        voted = set(vote["facts"])
        if vote["kind"] == "unsupported":
            problems.append([index, "unsupported assertion"])
        elif vote["kind"] == "abstention":
            abstained.update(voted)
            if not voted or not voted <= set(view["unknown"]):
                problems.append([index, "abstained from a supported or unspecified detail"])
        elif not voted or not voted <= set(view["supported"]):
            problems.append([index, "asserted a detail without available support"])
        cited = set()
        for citation in claim["citations"]:
            require(isinstance(citation, dict) and set(citation) == {"path", "start", "end"}, "malformed citation")
            key = by_path.get(citation["path"])
            if key not in view["files"]:
                problems.append([index, "citation outside assigned view"])
                continue
            first, last = citation["start"], citation["end"]
            if type(first) is not int or type(last) is not int or not 1 <= first <= last <= len(lines[key]):
                problems.append([index, "invalid source coordinates"])
                continue
            span = {(key, number) for number in range(first, last + 1)}
            if vote["kind"] == "assertion" and not any(span & relevant[fact] for fact in voted):
                problems.append([index, "citation does not support this claim"])
            cited.update(span)
        if vote["kind"] == "assertion":
            for fact in voted:
                if not cited & relevant[fact]:
                    problems.append([index, "claim lacks relevant source"])
                covered[fact].update(cited)
    supported = [fact for fact in view["supported"] if any(
        all(required[anchor] <= covered[fact] for anchor in alternative) for alternative in facts[fact])]
    missing = sorted(set(view["supported"]) - set(supported))
    unknown = sorted(set(view["unknown"]) - abstained)
    return {"supported": sorted(supported), "missing_supported": missing, "abstained": sorted(abstained),
            "missing_abstention": unknown, "problems": problems, "success": not (problems or missing or unknown)}


def compute(oracle, sources, roster, rows, judgments):
    """Grade blind claims against the authenticated, assigned source view."""
    files = oracle['files']
    require(set(files) == set(sources), 'source inventory')
    lines = {}
    for key, file in files.items():
        data = sources[key].encode('utf-8')
        require(sha(data) == file['sha256'] and len(data) == file['length'], 'source bytes')
        lines[key] = data.splitlines(keepends=True)
    anchors = oracle['anchors']
    for anchor in anchors.values():
        key, start, end = anchor['file'], anchor['start'], anchor['end']
        require(key in lines and type(start) is int and type(end) is int and 1 <= start <= end <= len(lines[key]), 'anchor range')
        require(anchor['bytes'] == [sum(map(len, lines[key][:start-1])), sum(map(len, lines[key][:end]))], 'anchor bytes')
    facts = oracle['facts']
    for view in oracle['views'].values():
        require(set(view['files']) <= set(files) and set(view['supported']).isdisjoint(view['unknown']) and set(view['supported']) | set(view['unknown']) == set(facts), 'view partition')
        for fact in facts:
            alternatives = facts[fact]
            require(bool(alternatives) and all(alt and set(alt) <= set(anchors) for alt in alternatives), 'fact anchors')
            available = any(all(anchors[a]['file'] in view['files'] for a in alt) for alt in alternatives)
            require(available == (fact in view['supported']), 'view leakage or missing support')
    require(len(roster) == len(rows) and [r['id'] for r in rows] == [r['id'] for r in roster] and len({r['id'] for r in rows}) == len(rows), 'roster mismatch')
    require(set(judgments) == {r['id'] for r in rows}, 'judgment roster')
    attempts = []
    for slot, row in zip(roster, rows):
        view = oracle['views'][slot['view']]
        judgment = judgments[row['id']]
        require(sha(row['answer'].encode()) == judgment['answer_sha256'], 'answer digest mismatch')
        try:
            answer = json.loads(row['answer'])
            require(isinstance(answer, dict) and set(answer) == {'claims'} and
                    isinstance(answer['claims'], list), 'answer format')
            outcome = claim_grade(answer['claims'], judgment['claims'], facts, view, files, lines, anchors)
        except (ValueError, TypeError, KeyError) as exc:
            outcome = {'success': False, 'problems': [[None, str(exc)]], 'supported': [],
                       'missing_supported': sorted(view['supported']), 'abstained': [],
                       'missing_abstention': sorted(view['unknown'])}
        attempts.append({'id': row['id'], 'view': slot['view'], **outcome})
    report = {'version': 1, 'attempts': attempts, 'provider_usage': None,
              'tokens_per_grounded_success': None, 'seconds_per_grounded_success': None}
    for name in ('sufficient', 'restricted'):
        group = [r for r in attempts if r['view'] == name]
        report[name] = {'attempts': len(group), 'successes': sum(r['success'] for r in group)}
        expected = oracle['views'][name]
        report.setdefault('fact_counts', {})[name] = {
            'supported': {'correct': sum(len(r['supported']) for r in group),
                          'eligible': len(group) * len(expected['supported'])},
            'abstention': {'withheld': sum(len(set(r['abstained']) & set(expected['unknown'])) for r in group),
                           'eligible': len(group) * len(expected['unknown'])}}
    return report


HERE = Path(__file__).resolve().parent
CASES = HERE / "cases"
sys.path.insert(0, str(HERE.parents[2]))
from benchmarks import full_corpus
from benchmarks.comparators.source import oid, resolve, source_bytes


def read_json(path):
    return json.loads(path.read_bytes())


def frozen_label():
    freeze = read_json(HERE / "freeze.json")
    raw = (CASES / "oracle.json").read_bytes()
    require(sha(raw) == freeze["oracle_sha256"], "changed independently frozen label")
    label = json.loads(raw)
    require((label["version"], label["repo"], label["revision"], label["tree"]) ==
            (1, freeze["corpus"], freeze["revision"], freeze["tree"]), "unexpected label identity")
    return label


def safe_relative(name):
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.parts and name == path.as_posix()
            and all(part not in (".", "..", ".git") for part in path.parts)
            and "\\" not in name and ":" not in name, "unsafe corpus path")
    return path


def load_evidence():
    label = frozen_label()
    objects = read_json(CASES / "source-objects.json")
    files, sources = {}, {}
    for key, (name, blob, digest, length) in label["files"].items():
        safe_relative(name)
        data = source_bytes(objects, name)
        require(oid("blob", data) == blob and sha(data) == digest and len(data) == length, "wrong pinned blob")
        files[key] = {"path": name, "sha256": digest, "length": length}
        sources[key] = data.decode("utf-8")
    anchors = {k: {"file": f, "start": lo, "end": hi, "bytes": [a, b]}
               for k, (f, lo, hi, a, b) in label["anchors"].items()}
    facts = {k: [required] for k, (_, required) in label["facts"].items()}
    views = {k: {"files": info["allow"], "supported": info["supported"], "unknown": info["unknown"]}
             for k, info in label["views"].items()}
    return label["prompt"], {"files": files, "anchors": anchors, "facts": facts, "views": views}, sources


def rebuild(repo, out):
    label = frozen_label()
    full_corpus.verify_tree(label, repo)
    objects = {}

    def read(kind, key):
        raw = full_corpus.git("cat-file", kind, key, repo=repo)
        require(oid(kind, raw) == key, "unexpected Git object")
        objects[key] = base64.b64encode(raw).decode("ascii")
        return raw

    for name, blob, digest, length in label["files"].values():
        data = resolve(safe_relative(name).as_posix(), read)
        require(oid("blob", data) == blob and sha(data) == digest and len(data) == length, "source identity")
    out.write_text(json.dumps(objects, indent=2, sort_keys=True) + "\n")


def inputs():
    raw = (CASES / "roster.json").read_bytes()
    # Public schedule committed before the label release (273f23f8).
    require(sha(raw) == "b365ec424126347067c7fa1b40e5e5c2fae13af2778b822873aa3ae90a191cd5",
            "changed frozen roster")
    roster = json.loads(raw)
    require(roster["version"] == 1 and all(re.fullmatch(r"[0-9a-f]{16}", slot["id"])
            and slot["view"] in ("sufficient", "restricted") for slot in roster["slots"]), "invalid fixed roster")
    return roster["slots"], read_json(CASES / "answers.json")


def check_review_bundle(dest, prompt, oracle, sources, roster, rows):
    require(not dest.is_symlink() and dest.is_dir(), "invalid blind directory")
    by_id = {row["id"]: row for row in rows}
    require(len(by_id) == len(rows) == len(roster) and set(by_id) == {s["id"] for s in roster}, "blind roster mismatch")
    expected = {}
    for slot in roster:
        row = by_id[slot["id"]]
        item = {"id": row["id"], "prompt": prompt, "answer": row["answer"], "answer_sha256": sha(row["answer"].encode())}
        base = Path(slot["id"])
        expected[base / "answer.json"] = (json.dumps(item, ensure_ascii=False, indent=2) + "\n").encode()
        for k in oracle["views"][slot["view"]]["files"]:
            expected[base / "source" / safe_relative(oracle["files"][k]["path"])] = sources[k].encode()
    return expected


def blind_bundle(dest, write):
    prompt, oracle, sources = load_evidence()
    roster, rows = inputs()
    if write:
        dest.mkdir(mode=0o700)
    expected = check_review_bundle(dest, prompt, oracle, sources, roster, rows)
    if write:
        for relative, data in expected.items():
            path = dest / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    actual = list(dest.rglob("*"))
    dirs = {parent for file in expected for parent in file.parents if parent != Path(".")}
    require(all(not path.is_symlink() and (path.is_file() or path.is_dir()) for path in actual),
            "source view contains a symlink or special entry")
    require({path.relative_to(dest) for path in actual if path.is_dir()} == dirs, "source view directory leakage")
    require({path.relative_to(dest) for path in actual if path.is_file()} == set(expected), "source view file leakage")
    for relative, data in expected.items():
        require((dest / relative).read_bytes() == data, "changed source or blind input")


def replay_published():
    _, oracle, sources = load_evidence()
    roster, rows = inputs()
    results = compute(oracle, sources, roster, rows, read_json(CASES / "judgments.json"))
    return {"scope": "deterministic controls", **results}


def main():
    parser = argparse.ArgumentParser(description="Replay scoped abstention controls or export blind review views.")
    cmds = parser.add_subparsers(dest="op", required=True)
    cmds.add_parser("toy")
    cmds.add_parser("replay")
    for name in ("blind", "check-blind"):
        cmds.add_parser(name).add_argument("directory", type=Path)
    rebuild_cmd = cmds.add_parser("source-objects")
    rebuild_cmd.add_argument("repo", type=Path)
    rebuild_cmd.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.op == "source-objects":
        rebuild(args.repo, args.out)
    elif args.op in ("blind", "check-blind"):
        blind_bundle(args.directory, args.op == "blind")
    else:
        if args.op == "toy":
            pack = read_json(CASES / "toy.json")
            result = compute(*(pack[key] for key in ("oracle", "sources", "roster", "rows", "judgments")))
        else:
            result = replay_published()
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
