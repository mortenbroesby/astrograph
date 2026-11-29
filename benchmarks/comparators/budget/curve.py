"""Replay frozen comparator payloads at complete-event content-token budgets."""
import json
from importlib.metadata import version
from pathlib import Path

from benchmarks.comparators import replay
from benchmarks.comparators.replay import HERE

PROTOCOL_PATH = Path(__file__).with_name("protocol.json")


def cutoff(events, denominator, budget):
    seen, duplicates = set(), set()
    total = 0
    delivered = 0
    for event in events:
        if budget is not None and total + event["cost"] > budget:
            break
        total += event["cost"]
        delivered += 1
        facts = set(event["facts"])
        duplicates.update(seen & facts)
        seen.update(facts)
    return {"delivered_events": delivered, "cumulative_tokens": total,
            "recovered": sorted(seen), "missed": sorted(denominator - seen),
            "duplicate_evidence": sorted(duplicates)}


def measure(record, objects, encoder, protocol):
    # The original scorer authenticates source ranges and emits their labels per event.
    evidence = {}

    def record_labels(event, labels):
        evidence.setdefault(id(event), set()).update(labels)

    grades = replay.replay(record, objects, on_coverage=record_labels)
    output = []
    for attempt, grade in zip(record["attempts"], grades):
        _, spans = replay.targets(attempt["task"], objects)
        events, first, seen = [], {}, set()
        total = 0
        for index, event in enumerate(attempt["events"], 1):
            components = protocol["components"]["source-read" if event["stage"] == "source-read" else "command"]
            names = [name.split(" if present")[0] for name in components]
            costs = {name: len(encoder.encode_ordinary(replay.decode(event[name]).decode("utf-8")))
                     for name in names if name in event}
            cost = sum(costs.values())
            total += cost
            facts = evidence.get(id(event), set())
            for fact in sorted(facts - seen):
                first[fact] = {"event": index, "cumulative_tokens": total}
            events.append({"index": index, "stage": event["stage"], "component_tokens": costs,
                           "cost": cost, "cumulative_tokens": total, "facts": sorted(facts),
                           "duplicate_evidence": sorted(facts & seen), "error": event.get("error"),
                           "returncode": event.get("returncode")})
            seen.update(facts)
        denominator = set(spans)
        unlimited_facts = set(grade["native_expansion"]) | set(grade["source_read"])
        replay.require(seen == unlimited_facts, "unlimited coverage differs from original replay")
        budgets = {str(b): cutoff(events, denominator, b) for b in protocol["budgets"]}
        budgets["unlimited"] = cutoff(events, denominator, None)
        output.append({"tool": attempt["tool"], "task": attempt["task"], "events": events,
                       "first_delivery": first, "budgets": budgets, "errors": grade["errors"],
                       "setup_error": attempt["setup_error"], "workflow_error": attempt.get("workflow_error"),
                       "grounded_success": None, "monetary_cost": None,
                       "provider_tokens": None, "model_visible_tokens": None})
    return output


def main():
    import tiktoken
    protocol = json.loads(PROTOCOL_PATH.read_bytes())
    replay.require(version("tiktoken") == protocol["tokenizer"]["version"], "wrong tokenizer version")
    for name, expected in protocol["inputs"].items():
        replay.require(replay.digest((HERE / name).read_bytes()) == expected, "wrong frozen input: " + name)
    objects = json.loads((HERE / "source-objects.json").read_bytes())
    encoder = tiktoken.get_encoding(protocol["tokenizer"]["encoding"])
    reports = {name: measure(json.loads((HERE / name).read_bytes()), objects, encoder, protocol)
               for name in ("first-capture.json", "attempts.json")}
    print(json.dumps({"protocol": protocol, "captures": reports}, indent=2))


if __name__ == "__main__":
    main()
