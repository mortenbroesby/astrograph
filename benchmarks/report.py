"""Summarize fresh client trials per question, including unsuccessful attempts."""
from collections import defaultdict
import json
from statistics import median

try:
    from .replay import ROOT, check_question, verified_source
except ImportError:
    from replay import ROOT, check_question, verified_source


def summarize(rows, questions, corpus=ROOT / "corpora"):
    sources = {key: verified_source(q, corpus) for key, q in questions.items()}
    groups = defaultdict(list)
    for row in rows:
        groups[row["client"], row["id"]].append(row)
    report = []
    for (client, task), trials in sorted(groups.items()):
        correct = 0
        for trial in trials:
            if trial.get("process_status") != 0 or "response" not in trial:
                continue
            response = dict(trial["response"], revision=trial["revision"], status="answered")
            try:
                check_question(questions[task], response, corpus, sources[task])
            except ValueError:
                continue
            correct += 1
        calls = sum(len(r["tool_calls"]) for r in trials)
        report.append({"client": client, "question": task, "trials": len(trials),
                       "grounded_answers": correct, "observed_tool_calls": calls,
                       "observed_calls_per_grounded_answer": calls / correct if correct else None,
                       "median_session_seconds": median(r["elapsed_seconds"] for r in trials)})
    return report


if __name__ == "__main__":
    questions = {q["id"]: q for q in json.loads((ROOT / "questions.json").read_text())}
    rows = json.loads((ROOT / "runs/native-pilot.json").read_text())
    print(json.dumps(summarize(rows, questions), indent=2))
