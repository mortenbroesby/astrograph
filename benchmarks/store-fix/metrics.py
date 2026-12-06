"""Summarize one independently graded cohort, charging every scheduled attempt."""
import json
from pathlib import Path
import sys

from replay import validate


def summarize(rows):
    by_arm = {}
    for arm in ("native", "astrograph", "jcodemunch"):
        attempts = [row for row in rows if row["arm"] == arm]
        successes = sum(row["success"] for row in attempts)
        usage = [row["usage"] for row in attempts]
        tokens = (sum(item["input_tokens"] + item["output_tokens"] for item in usage)
                  if all(item is not None for item in usage) else None)
        calls = [[e for e in row["events"] if e["type"] == "item.completed"] for row in attempts]
        wall = sum(row["wall_seconds"] for row in attempts)
        setup = sum(row["setup_seconds"] for row in attempts)
        by_arm[arm] = {
            "scheduled": len(attempts), "successful": successes,
            "shell_calls": sum(e["kind"] == "command_execution" for events in calls for e in events),
            "failed_shell_calls": sum(e["kind"] == "command_execution" and e.get("exit_code", 0) != 0
                                      for events in calls for e in events),
            "mcp_calls": sum(e["kind"] == "mcp_tool_call" for events in calls for e in events),
            "adopting_sessions": sum(any(e["kind"] == "mcp_tool_call" for e in events) for events in calls),
            "tokens": tokens, "tokens_per_success": tokens / successes if tokens is not None and successes else None,
            "wall_seconds": wall, "setup_seconds": setup,
            "seconds_per_success": (wall + setup) / successes if successes else None,
        }
    return by_arm


if __name__ == "__main__":
    path = Path(sys.argv[1])
    cohort = json.loads(path.read_text())
    validate(cohort, path.stem)
    print(json.dumps(summarize(cohort["slots"]), indent=2))
