"""Replay a sealed prospective comparison using the historical anchor scorer."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
SCORER = HERE.parent / "zustand-heldout/abstention/replay.py"
SCORER_SHA256 = "22d2422a337f3412646b55c8b2d855e46da4338252a4b2b524149d5f47d991dc"
if hashlib.sha256(SCORER.read_bytes()).hexdigest() != SCORER_SHA256:
    raise ValueError("Historical anchor scorer digest changed")
claim_grade = runpy.run_path(str(SCORER))["claim_grade"]
SEALS = {
    "packet/reader-manifest.json": "6ce9f2d801975380f204eae7244f164c2fde8ad708a22c7d226deb3ac0d1969c",
    "packet/custodian-manifest.json": "e8eb9df6e853059d809c076b28931ec4d3f4a4047134b59e1273cef4fb9d70eb",
    "first.json": "e7d3e65f4b901ca5ed7a8cc32a6bfee2dd2334b7d22eb2473b297e25ac6e00cf",
    "second.json": "b9f323c1cee1a80cd2c4ec0701af3f955cf70b5d900eddb9c45d10bdfde53f30",
}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root):
    for name, expected in SEALS.items():
        require(digest(root / name) == expected, f"seal mismatch: {name}")
    for group in ("reader", "custodian"):
        folder = root / "packet" / group
        paths = list(folder.rglob("*"))
        require(not any(p.is_symlink() for p in paths), "unexpected symlink")
        actual = {
            p.relative_to(folder).as_posix(): digest(p) for p in paths if p.is_file()
        }
        require(
            actual
            == json.loads((folder.parent / f"{group}-manifest.json").read_bytes()),
            "source manifest mismatch",
        )


def anchor_grade(case, propositions, lines):
    anchors, facts = {}, {}
    for fact, proposition in propositions.items():
        facts[fact] = []
        for alternative in proposition["core"]:
            names = []
            for citation in alternative:
                name = str(len(anchors))
                anchors[name] = dict(
                    file=citation["path"], start=citation["start"], end=citation["end"]
                )
                names.append(name)
            facts[fact].append(names)
    claims = [{k: row[k] for k in ("text", "citations")} for row in case["claims"]]
    votes = [{k: row[k] for k in ("kind", "facts")} for row in case["claims"]]
    return claim_grade(
        claims,
        votes,
        facts,
        dict(files=case["view"], supported=case["required"], unknown=case["unknown"]),
        {p: {"path": p} for p in lines},
        lines,
        anchors,
    )


def counts(rows):
    consensus = [r for r in rows if r["consensus"] != "disputed"]
    return dict(
        answers=len(rows),
        reader_agreements=sum(r["first"] == r["second"] for r in rows),
        disputed=len(rows) - len(consensus),
        consensus_answers=len(consensus),
        source_accepts=sum(r["consensus"] == "accept" for r in consensus),
        source_rejects=sum(r["consensus"] == "reject" for r in consensus),
        anchor_agreements=sum(r["anchor"] == r["consensus"] for r in consensus),
        false_accepts=sum(
            r["anchor"] == "accept" and r["consensus"] == "reject" for r in consensus
        ),
        false_rejects=sum(
            r["anchor"] == "reject" and r["consensus"] == "accept" for r in consensus
        ),
    )


def replay(root):
    verify(root)
    packet = root / "packet"
    study = json.loads((packet / "custodian/cases.json").read_bytes())
    types = json.loads((packet / "custodian/author-expectations.json").read_bytes())[
        "cases"
    ]
    readers = []
    for name in ("first", "second"):
        entries = json.loads((root / f"{name}.json").read_bytes())
        reader = {r["id"]: r for r in entries}
        require(
            len(entries) == len(reader) and reader.keys() == types.keys(),
            "reader coverage",
        )
        readers.append(reader)
    groups = defaultdict(list)
    rows = []
    for case in sorted(study["cases"], key=lambda c: c["id"]):
        key = case["id"]
        folder = packet / "reader" / key
        answer = json.loads((folder / "answer.json").read_bytes())
        require(
            answer
            == dict(
                question=case["question"],
                claims=[
                    {k: c[k] for k in ("text", "citations")} for c in case["claims"]
                ],
            ),
            "reader answer mismatch",
        )
        lines = {}
        for path in case["view"]:
            source = folder / "source" / path
            data = source.read_bytes()
            identity = study["sources"][path]
            header = f"blob {len(data)}\0".encode()
            require(
                hashlib.sha256(data).hexdigest() == identity["sha256"]
                and hashlib.sha1(header + data).hexdigest() == identity["blob"],
                "source identity",
            )
            lines[path] = data.splitlines(keepends=True)
        grade = anchor_grade(case, study["propositions"], lines)
        a, b = [r[key] for r in readers]
        consensus = a["verdict"] if a["verdict"] == b["verdict"] else "disputed"
        row = dict(
            id=key,
            first=a["verdict"],
            second=b["verdict"],
            consensus=consensus,
            format=[a["format"], b["format"]],
            anchor="accept" if grade["success"] else "reject",
            categories=sorted(types[key]["categories"]),
        )
        rows.append(row)
        for category in row["categories"]:
            groups[category].append(row)
    require(len(rows) == len(types) == len({r["id"] for r in rows}), "case inventory")
    alpha, beta = runpy.run_path(str(HERE / "verify_readers.py"))["plaintext_votes"](
        root
    )
    plain = []
    across = []
    for row in rows:
        key = row["id"]
        one, two = alpha[key], beta[key]
        agreement = one if one == two else "disputed"
        pooled = agreement if agreement == row["consensus"] else "disputed"
        plain.append(dict(row, first=one, second=two, consensus=agreement))
        across.append(
            dict(row, first=row["consensus"], second=agreement, consensus=pooled)
        )
        row.update(plaintext_first=one, plaintext_second=two, across_panels=pooled)

    def panel(rows):
        return dict(
            overall=counts(rows),
            by_evidence_type={
                key: counts([r for r in rows if key in r["categories"]])
                for key in sorted(groups)
            },
        )

    return dict(
        unit="whole answer",
        scorer_sha256=SCORER_SHA256,
        revision=study["revision"],
        seals=SEALS,
        overall=counts(rows),
        by_evidence_type={k: counts(v) for k, v in sorted(groups.items())},
        plaintext_panel=panel(plain),
        across_panels=panel(across),
        cases=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument(
        "--check", action="store_true", help="Compare with the published aggregate"
    )
    args = parser.parse_args()
    report = replay(args.inputs)
    if args.check:
        require(
            report == json.loads((HERE / "report.json").read_bytes()),
            "published report mismatch",
        )
        print(
            json.dumps(
                {k: report[k]["overall"] for k in ("plaintext_panel", "across_panels")}
                | {"original_panel": report["overall"]},
                sort_keys=True,
            )
        )
    else:
        print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
