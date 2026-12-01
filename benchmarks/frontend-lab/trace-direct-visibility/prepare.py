"""Rehearse matched plain-question launch plans without dispatch."""
import argparse
import json
from pathlib import Path
import sys
import shutil

# Reuse the launcher and trace readers from the preceding qualification.
sys.path.append(str(Path(__file__).resolve().parents[1] / "trace-connecting-source"))

import launch
import trial

DIRECT = 'mcp_servers.astrograph.omit_tools_from=["deferred"]'


def command(arm, slot, slots, binary, client, question):
    argv = trial.legacy.command(arm, slot, binary, client)
    argv[-1] = question
    runtime_arm = "shell" if arm == "shell" else "mcp"
    if runtime_arm == "mcp":
        argv[-1:-1] = ["-c", DIRECT]
    launch.native.scope(argv, slot / "corpus", [*slots, Path("/private/var/tmp")],
                        slot, runtime_arm)
    return argv


def plan_slot(slot, slots, index, interaction, variant, arm, question, source, pin,
              binary, client):
    slot.mkdir(mode=0o700)
    corpus = slot / "corpus"
    if source is None:
        corpus.mkdir(mode=0o700)
    else:
        launch.native.validate_source(source)
        shutil.copytree(source, corpus)
    if trial.source_pin(corpus) != pin:
        raise ValueError("Staged source differs from the frozen source manifest")
    tools = slot / "tools"
    tools.mkdir(mode=0o700)
    (slot / "cache").mkdir(mode=0o700)

    argv = command(arm, slot, slots, binary, client, question)
    pinned_tools = {}
    runtime_arm = "shell" if arm == "shell" else "mcp"
    if runtime_arm == "mcp":
        wrapper = tools / "astrograph-codex"
        shutil.copyfile(trial.ROOT / "bin/astrograph-codex", wrapper)
        wrapper.chmod(0o700)
        (tools / "astrograph-local").symlink_to(binary)
        (tools / "codex").symlink_to(client)
        pinned_tools["astrograph-codex"] = trial.sha(wrapper)
        pinned_tools["astrograph-local"] = trial.sha(binary)
    plan = dict(slot=index, interaction=interaction, variant=variant, arm=runtime_arm,
                frozen_arm=arm, stage=str(slot), task=f"{interaction}-{variant}", argv=argv,
                source_pin=pin, tool_pins=pinned_tools, question_sha256=trial.digest(question.encode()))
    trial.write(slot / "plan.json", plan)
    return plan


def ordered_roster(labels):
    controls = ("signal-garden", "pond")
    if set(labels["interactions"]) != set(controls):
        raise ValueError("Unexpected held-out control set")
    return [(control, version, arm) for control in controls
            for version, arms in (("original", ("shell", "candidate")),
                                  ("edited", ("candidate", "shell"))) for arm in arms]


def stages(labels, binary, client, root):
    root.mkdir(mode=0o700)
    roster = ordered_roster(labels)
    slots = [root / f"slot-{i}" for i in range(1, len(roster) + 1)]
    plans = []
    for index, ((interaction, variant, arm), slot) in enumerate(zip(roster, slots, strict=True), 1):
        case = labels["interactions"][interaction]
        source = Path(labels["fixture_root"]) / interaction / variant
        plans.append(plan_slot(slot, slots, index, interaction, variant, arm, case["question"],
                               source, case["source_pins"][variant], binary, client))
    return plans


def preflight_stages(binary, client, root):
    root.mkdir(mode=0o700)
    slots = [root / "slot-1", root / "slot-2"]
    empty = dict(files=0, manifest_sha256=trial.digest(b"{}"))
    question = "Reply READY without using any tools."
    return [plan_slot(slot, slots, index, "inventory", "unscored", arm, question,
                      None, empty, binary, client)
            for index, (slot, arm) in enumerate(zip(slots, ("shell", "candidate"), strict=True), 1)]


def verify_prepared(root, labels, binary, client):
    retained = trial.read(root / "dry-preparation.json")
    if (retained["dispatched"] is not False or retained["client_sha256"] != trial.sha(client)
            or retained["binary_sha256"] != trial.sha(binary)):
        raise ValueError("Preparation identity differs")
    plans = retained["plans"]
    roster = ordered_roster(labels)
    if len(plans) != 8 or [(p["interaction"], p["variant"], p["frozen_arm"]) for p in plans] != roster:
        raise ValueError("Prepared roster differs")
    slots = [root / f"slot-{i}" for i in range(1, len(roster) + 1)]
    for index, (plan, slot) in enumerate(zip(plans, slots, strict=True), 1):
        case = labels["interactions"][plan["interaction"]]
        variant = plan["variant"]
        arm = plan["frozen_arm"]
        question = case["question"]
        expected_task = f"{plan['interaction']}-{variant}"
        if (plan["slot"] != index or plan["stage"] != str(slot)
                or plan != trial.read(slot / "plan.json")
                or plan["task"] != expected_task
                or plan["source_pin"] != case["source_pins"][variant]
                or plan["question_sha256"] != trial.digest(question.encode())
                or plan["argv"] != command(arm, slot, slots, binary, client, question)):
            raise ValueError("Prepared command or source identity differs")
        trial.verify_source(slot / "corpus", variant, case)
        tools = slot / "tools"
        if arm == "shell":
            if plan["arm"] != "shell" or plan["tool_pins"] or any(tools.iterdir()):
                raise ValueError("Unexpected shell tool configuration")
            continue
        wrapper = tools / "astrograph-codex"
        if (plan["arm"] != "mcp" or {p.name for p in tools.iterdir()}
                != {"astrograph-codex", "astrograph-local", "codex"}
                or wrapper.is_symlink() or trial.sha(wrapper) != trial.sha(trial.ROOT / "bin/astrograph-codex")
                or not (tools / "astrograph-local").is_symlink()
                or (tools / "astrograph-local").resolve() != binary
                or not (tools / "codex").is_symlink() or (tools / "codex").resolve() != client
                or plan["tool_pins"] != {"astrograph-codex": trial.sha(wrapper),
                                          "astrograph-local": trial.sha(binary)}):
            raise ValueError("Prepared launcher or executable differs")
    return plans


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", type=Path)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    client = Path(shutil.which("codex")).resolve()
    binary = args.binary.resolve(strict=True)
    labels = trial.read(args.labels)
    root = args.output.resolve()
    plans = stages(labels, binary, client, root)
    for a, b in zip(plans[::2], plans[1::2], strict=True):
        assert {a["arm"], b["arm"]} == {"shell", "mcp"}
        assert all(a[k] == b[k] for k in ("interaction", "variant", "source_pin", "question_sha256"))
        for plan in (a, b):
            assert plan["argv"][-1] == labels["interactions"][plan["interaction"]]["question"]
            assert plan["argv"].count(DIRECT) == int(plan["arm"] == "mcp")
            assert not (Path(plan["stage"]) / "launch.json").exists()
    trial.write(root / "dry-preparation.json", dict(plans=plans, client_sha256=trial.sha(client),
                binary_sha256=trial.sha(binary), dispatched=False))
    print(json.dumps({"plans":len(plans), "matched_pairs":len(plans)//2, "provider_dispatches":0}))
