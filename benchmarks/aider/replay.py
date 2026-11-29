"""Verify native Aider source presentation and grade the frozen two-task roster."""
import argparse
import json
from pathlib import Path
import re

from benchmarks.comparators.replay import require, targets
from benchmarks.comparators.source import source_bytes
from .capture import HERE, P, advertised, identifier, identity, sections, sha


def check_event(event, name, args):
    require(event["name"] == name and event["argv"] == args, "wrong command")
    require(type(event["elapsed_ns"]) is int and event["elapsed_ns"] >= 0, "invalid elapsed time")
    require((event["error"] is None and type(event["exit_code"]) is int)
            or (isinstance(event["error"], str) and event["error"] and event["exit_code"] is None),
            "invalid command outcome")
    for stream in ("stdout", "stderr"):
        stamp = event[stream]
        require(type(stamp["bytes"]) is int and stamp["bytes"] >= 0
                and re.fullmatch("[0-9a-f]{64}", stamp["sha256"]), "invalid stream identity")
        if stamp["bytes"] == 0:
            require(stamp == identity(b""), "invalid empty stream digest")


def replay(record, objects):
    require(record["schema"] == 1 and record["protocol_sha256"] == sha((HERE/"protocol.json").read_bytes()),
            "wrong protocol")
    checkpoint = record.get("checkpoint")
    tasks = [row["task"] for row in record["attempts"]]
    if checkpoint is None:
        require(tasks == P["order"], "incomplete task roster")
    else:
        require(tasks == P["order"][:len(tasks)], "invalid checkpoint roster")
        if tasks:
            require(checkpoint in (tasks[-1] + "-lookup-pending", tasks[-1] + "-context-pending"),
                    "invalid task checkpoint")
        else:
            index = len(record["setup"])
            require(index < len(P["map"]["schedule"])
                    and checkpoint == "map-" + P["map"]["schedule"][index] + "-pending",
                    "invalid map checkpoint")
    display = ""
    require(len(record["setup"]) <= len(P["map"]["schedule"]), "unexpected setup")
    for event, state in zip(record["setup"], P["map"]["schedule"]):
        require(not display, "unexpected setup retry")
        check_event(event, "map-" + state, P["common_argv"] + P["map"]["argv"])
        if "display" in event:
            display = event["display"]
            require(event["exit_code"] == 0 and display.splitlines()[0] == P["map"]["visible_start"]
                    and identity(display.encode()) == event["display_identity"]
                    and len(display.encode()) <= event["stdout"]["bytes"], "invalid map artifact")
    if checkpoint and not tasks:
        require(not display, "unexpected setup retry")
        return dict(status="incomplete", shared_setup_attempts=len(record["setup"]), attempts=[])
    require(display or len(record["setup"]) == len(P["map"]["schedule"]), "missing warm retry")
    paths = advertised(display)
    # In this public frozen map all advertised source paths are tracked; require their tree proofs.
    eligible = paths[:P["lookup"]["path_limit"]]
    sources = {p:source_bytes(objects,p) for p in eligible}
    reports = []
    for row in record["attempts"]:
        task = row["task"]
        require(row["setup_ref"] == "shared-map" and all(row[k] is None for k in
                ("os_cache","grounded_success","provider_tokens","agent_seconds")), "invalid observation boundary")
        path, facts = targets(task, objects)
        events = iter(row["events"])
        shown = []
        selected = []
        outcome = "no-eligible-path"
        if eligible:
            needle = identifier(P["prompts"][task])
            event = next(events,None)
            if event is None and checkpoint == task + "-lookup-pending":
                reports.append(dict(task=task, outcome="lookup-pending", selected=[], observed_source_paths=[],
                                    recovered_facts=[], total_facts=len(facts), map_contains_target=path in paths,
                                    provider_tokens=None, grounded_success=None, agent_seconds=None))
                continue
            require(event is not None, "missing lookup")
            check_event(event,task+"-lookup",[*P["lookup"]["argv"][:-2],needle,*eligible])
            matches = sorted(p for p, data in sources.items() if needle.encode() in data)
            if event["exit_code"] in (0,1):
                expected = "".join(p+"\n" for p in matches).encode()
                recorded_matches = event.get("matches", [] if not matches else None)
                require((recorded_matches == matches or (recorded_matches is None and
                        checkpoint == task + "-context-pending")) and event["stdout"] == identity(expected)
                        and event["exit_code"] == (0 if matches else 1), "lookup contradicts tracked source")
                selected = [p for p in matches if len(sources[p]) <= P["context"]["max_file_bytes"]][:P["context"]["file_limit"]]
                outcome = "no-match" if not matches else "no-bounded-source"
            else:
                require("matches" not in event, "failed lookup supplying matches")
                outcome = "lookup-failed"
        if selected:
            event = next(events,None)
            if event is None and checkpoint == task + "-context-pending":
                outcome = "context-pending"
                reports.append(dict(task=task,map_contains_target=path in paths,selected=selected,
                                    observed_source_paths=[],outcome=outcome,recovered_facts=[],
                                    total_facts=len(facts),provider_tokens=None,grounded_success=None,agent_seconds=None))
                continue
            require(event is not None, "missing selected-source operation")
            args = [word for p in selected for word in ("--read",p)] + ["--show-prompts"]
            check_event(event,task+"-context",P["common_argv"]+args)
            blocks = event["sections"]
            require(set(blocks) <= set(selected), "source section from unselected path")
            byte_count = 0
            for p, block in blocks.items():
                raw = block.encode()
                require(sections(raw,[p]) == {p:block}, "malformed USER source artifact")
                recovered = b"".join(line[5:] for line in raw.splitlines(keepends=True)[2:-1])
                require(recovered == sources[p], "wrong source bytes")
                byte_count += len(raw)
                if event["exit_code"] == 0:
                    shown.append(p)
            require(byte_count <= event["stdout"]["bytes"], "sections exceed output")
            outcome = "source-displayed" if shown else "context-failed-or-missing"
        require(next(events,None) is None,"unexpected trailing event")
        reports.append(dict(task=task,map_contains_target=path in paths,selected=selected,
                            observed_source_paths=sorted(shown),outcome=outcome,
                            recovered_facts=sorted(facts) if path in shown else [],
                            total_facts=len(facts),provider_tokens=None,grounded_success=None,agent_seconds=None))
    if checkpoint is not None:
        require(checkpoint == tasks[-1] + "-" + reports[-1]["outcome"], "invalid checkpoint state")
    return dict(status="incomplete" if checkpoint else "complete", shared_setup_attempts=len(record["setup"]),attempts=reports)


def verify_raw(record, directory):
    """Bind archived projections and both stream identities to private native bytes."""
    events = [*record["setup"], *(e for row in record["attempts"] for e in row["events"])]
    for event in events:
        # replay() first authenticates every event name and argv.
        for stream in ("stdout", "stderr"):
            data = (directory / (event["name"] + "." + stream)).read_bytes()
            require(identity(data) == event[stream], "native stream identity differs")
            if stream != "stdout":
                continue
            if event in record["setup"]:
                marker = P["map"]["visible_start"].encode()
                expected = None
                if event["exit_code"] == 0 and marker in data.splitlines():
                    expected = data[data.index(marker):].decode()
                require(event.get("display") == expected, "map differs from native output")
            if "sections" in event:
                args = event["argv"]
                selected = [args[i+1] for i, word in enumerate(args) if word == "--read"]
                require(sections(data, selected) == event["sections"], "source differs from native output")
    expected_files = {e["name"] + "." + stream for e in events for stream in ("stdout", "stderr")}
    actual_files = {path.name for path in directory.iterdir() if path.suffix in (".stdout", ".stderr")}
    pending = record.get("checkpoint")
    unfinished = ({pending.removesuffix("-pending") + "." + stream for stream in ("stdout", "stderr")}
                  if pending else set())
    require(expected_files <= actual_files <= expected_files | unfinished, "raw command roster differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",type=Path,default=HERE/"record.json")
    parser.add_argument("--extra-objects", type=Path, default=HERE/"extra-source-objects.json")
    parser.add_argument("--raw-dir", type=Path, help="verify private original native stdout and stderr")
    args = parser.parse_args()
    objects = json.loads((HERE.parent/"comparators/source-objects.json").read_bytes())
    objects.update(json.loads(args.extra_objects.read_bytes()))
    record = json.loads(args.record.read_bytes())
    result = replay(record, objects)
    if args.raw_dir:
        verify_raw(record, args.raw_dir)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
