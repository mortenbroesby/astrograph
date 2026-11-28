"""Replay two human-selected grep and bounded read workflows."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
PLANS = (
    ("tiny-unit-price", "tiny", "price", "price.ts", 2, 4),
    ("original-integrity-digest", "astrograph", 'case "integrity"', "src/hash.ts", 27, 28),
)


def main():
    questions = {q["id"]: q for q in json.loads((ROOT / "questions.json").read_text())}
    rows = []
    for task, corpus, query, path, start, end in PLANS:
        cwd = ROOT / "corpora" / corpus
        search = ["grep", "-rnF", "-e", query, "."]
        read = ["sed", "-n", f"{start},{end}p", path]
        found = subprocess.check_output(search, cwd=cwd)
        excerpt = subprocess.check_output(read, cwd=cwd)
        # These two fixed prompts ask for a literal. Keep expected answers in the
        # label set independent of this baseline's extraction from retrieved text.
        text = excerpt.decode().removesuffix("\n")
        if task == "tiny-unit-price":
            answer = text.split("units * ")[1].split(";")[0]
        else:
            answer = text.split('return "')[1].split('"')[0]
        rows.append({
            "id": task, "revision": questions[task]["revision"], "status": "answered",
            "answer": answer, "path": path, "start": start, "end": end, "excerpt": text,
            "calls": [{"argv": search, "output_bytes": len(found)},
                      {"argv": read, "output_bytes": len(excerpt)}],
        })
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
