"""Render launch counts from the published frontend-trace receipt extracts."""
import json
from collections import Counter
from pathlib import Path


def summarize(row):
    claims = {claim["id"]: claim for claim in row["claims"]}
    current = row["final_claim"]
    final = claims[current]["attempts"][-1]
    if (final["role"], final["outcome"], final["revision"]) != (
        "verifier", "exited", row["candidate"]
    ):
        raise ValueError(f"PR {row['pr']} has no matching final verification")
    counts = Counter()
    while current is not None:
        claim = claims.pop(current)
        counts["claims"] += 1
        for attempt in claim["attempts"]:
            counts[attempt["role"]] += 1
            counts["rejected"] += attempt["outcome"] == "review-rejected"
        current = claim["previous"]
    if claims or len(row["claims"]) != counts["claims"]:
        raise ValueError(f"PR {row['pr']} has disconnected or duplicate claims")
    return [counts["implementer"], counts["verifier"], counts["rejected"], counts["claims"] - 1]


if __name__ == "__main__":
    records = json.loads(Path(__file__).with_name("frontend-trace-deliveries.json").read_text())
    print("PR implementer verifier rejected reissued")
    totals = [0] * 4
    for row in records:
        counts = summarize(row)
        print(row["pr"], *counts)
        totals = [total + count for total, count in zip(totals, counts)]
    print("Total", *totals)
