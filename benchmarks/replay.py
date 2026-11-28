"""Validate complete answer sets against independently labeled, pinned source."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def verified_source(question, corpus):
    # Only trusted labels select a file. Candidate-supplied paths are never opened.
    data = (corpus / question["corpus"] / question["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != question["sha256"]:
        raise ValueError(f"{question['id']}: source fingerprint changed")
    return data


def check_question(question, row, corpus, data=None):
    task_id = question["id"]

    def require(condition, message):
        if not condition:
            raise ValueError(f"{task_id}: {message}")

    if data is None:
        data = verified_source(question, corpus)
    require(row.get("status") == "answered", "missing completed answer")
    for key in ("revision", "path", "answer"):
        require(row.get(key) == question[key], f"wrong {key}")
    start, end = row.get("start"), row.get("end")
    lines = data.decode("utf-8").splitlines(keepends=True)
    require(type(start) is int and type(end) is int, "invalid line coordinates")
    require(1 <= start <= end <= len(lines) and end - start < 8, "citation outside allowed range")
    first, last = question["required_lines"]
    require(start <= first <= last <= end, "citation misses required evidence")
    excerpt = "".join(lines[start - 1:end]).removesuffix("\n")
    require(row.get("excerpt") == excerpt, "excerpt differs from source")
    return {"id": task_id, "status": "passed", "citation_bytes": len(excerpt.encode())}


def score(rows, corpus=ROOT / "corpora"):
    questions = json.loads((ROOT / "questions.json").read_text())
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("expected a list of answer records")
    by_id = {row.get("id"): row for row in rows}
    if len(by_id) != len(rows) or set(by_id) != {q["id"] for q in questions}:
        raise ValueError("expected exactly one answer for every question")
    sources = [verified_source(q, corpus) for q in questions]
    return [check_question(q, by_id[q["id"]], corpus, data)
            for q, data in zip(questions, sources)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(score(json.loads(args.answers.read_text())), indent=2))
    except (OSError, TypeError, ValueError) as error:
        print(f"failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
