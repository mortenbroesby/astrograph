"""Aggregate separately scored hops by question and unique query."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def report(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["question"], row["limit"], row["query"])].append(row)

    for question, limit in sorted({key[:2] for key in groups}):
        probes = [group for key, group in groups.items() if key[:2] == (question, limit)]
        hops = [row for group in probes for row in group]
        print(f"{question} limit={limit}:")
        print(f"  direct coverage {sum(row['required_rank'] is not None for row in hops)}/{len(hops)}")
        print(f"  first result coverage {sum(row['required_rank'] == 1 for row in hops)}/{len(hops)}")
        best_one = sum(max(Counter(row["required_rank"] for row in group
                                   if row["required_rank"] is not None).values(), default=0)
                       for group in probes)
        print(f"  best possible with one read per query {best_one}/{len(hops)}")
        print(f"  JSON {sum(group[0]['direct_json'] for group in probes)}"
              f" auto {sum(group[0]['direct_auto'] for group in probes)}")
        for field in ("locations", "with_match"):
            # Read each distinct successful rank once. Even this idealized total
            # pays for the shortlist when no acceptable hit was returned.
            total = 0
            for group in probes:
                shortlist = group[0][field]["shortlist_only"]
                reads = {row["required_rank"]: row[field]["oracle_plus_read"] - shortlist
                         for row in group if row["required_rank"] is not None}
                total += shortlist + sum(reads.values())
            print(f"  {field} oracle {total}")


if __name__ == "__main__":
    report(json.loads(Path(sys.argv[1]).read_text())["rows"])
