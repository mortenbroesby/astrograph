"""Prepare and authenticate the two source-free tool-inventory probes."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

import first_request
import prepare
from slots import run_slot

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PINS = HERE / "preflight-inputs.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def revisions(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args])


def committed_inputs():
    for name in (PINS.name, "source-labels.json", "browser-witness.json", "preflight.py",
                 "first_request.py", "prepare.py", "slots.py"):
        path = HERE / name
        require(path.read_bytes() == revisions("show", f"HEAD:{path.relative_to(ROOT)}"),
                f"Uncommitted preflight input: {name}")


def pins(binary, catalog):
    client = Path(shutil.which("codex")).resolve(strict=True)
    settings = prepare.trial.read(PINS)
    checked = {"client_sha256": client, "adapter_sha256": binary,
               "model_catalog_sha256": catalog, "launcher_sha256": ROOT / "bin/astrograph-codex",
               "source_labels_sha256": HERE / "source-labels.json",
               "browser_witness_sha256": HERE / "browser-witness.json"}
    for key, path in checked.items():
        require(settings[key] == prepare.trial.sha(path), f"Changed pin: {key}")
    require(subprocess.check_output([client, "--version"]).decode().strip() == settings["client_version"],
            "Client version changed")
    return settings, client


def check(private, binary, catalog):
    require(private.parent == Path("/private/tmp") and not private.stat().st_mode & 0o077,
            "Use a private preflight directory directly under /private/tmp")
    settings, client = pins(binary, catalog)
    record = prepare.trial.read(private / "preparation.json")
    require(record["input_sha256"] == prepare.trial.sha(PINS), "Input manifest changed")
    plans = record["plans"]
    slots = [private / "slot-1", private / "slot-2"]
    require(len(plans) == 2, "Two preflight slots required")
    for index, (plan, stage, arm) in enumerate(zip(plans, slots, ("shell", "candidate"), strict=True), 1):
        runtime = "shell" if arm == "shell" else "mcp"
        question = settings["inventory_prompt"]
        require(plan["slot"] == index and plan["frozen_arm"] == arm and plan["arm"] == runtime
                and plan["stage"] == str(stage) and plan == prepare.trial.read(stage / "plan.json")
                and plan["argv"] == prepare.command(arm, stage, slots, binary, client, question)
                and plan["question_sha256"] == prepare.trial.digest(question.encode()), "Changed preflight plan")
        require(not any((stage / "corpus").iterdir()) and
                prepare.trial.source_pin(stage / "corpus") == plan["source_pin"], "Preflight supplied source")
        tools = stage / "tools"
        if runtime == "shell":
            require(not plan["tool_pins"] and not any(tools.iterdir()), "Shell wrapper differs")
        else:
            wrapper = tools / "astrograph-codex"
            require(set(p.name for p in tools.iterdir()) == {wrapper.name, "astrograph-local", "codex"}
                    and not wrapper.is_symlink() and prepare.trial.sha(wrapper) == settings["launcher_sha256"]
                    and (tools / "astrograph-local").is_symlink()
                    and (tools / "astrograph-local").resolve(strict=True) == binary
                    and (tools / "codex").is_symlink() and (tools / "codex").resolve(strict=True) == client
                    and plan["tool_pins"] == {wrapper.name: settings["launcher_sha256"],
                                              "astrograph-local": settings["adapter_sha256"]},
                    "Available wrapper differs")
    return plans, settings


def observe(private, plans, settings):
    rows = []
    for plan in plans:
        stage = Path(plan["stage"])
        audit = first_request.guidance.audit.inspect(private, plan,
                    {"model": settings["model"], "reasoning": settings["effort"]})
        checks = ("completed_turn", "launch_matches", "source_export_verified", "wrapper_scope_verified",
                  "tool_inventory_verified", "shell_scope_verified")
        require(audit["state"] == "completed" and audit["returncode"] == 0
                and all(audit.get(key) is True for key in checks)
                and audit["trace"] == "verified payload hashes", "Preflight receipt failed")
        trace, requests, calls = first_request.guidance.requests(stage)
        require(len(requests) == 1 and not calls and
                (stage / "answer").read_bytes() == b"READY", "Preflight did not finish in one source-free turn")
        available = plan["frozen_arm"] == "candidate"
        schema = settings["available_schema_sha256"] if available else None
        first_request.verify(requests[0], settings["inventory_prompt"], settings["model"],
                             settings["effort"], schema)
        rows.append(dict(available=available, schema_sha256=schema, trace_sha256=prepare.trial.sha(trace),
                         event_sha256=audit["event_sha256"], answer_sha256=audit["answer_sha256"],
                         inference_count=len(requests), tool_calls=len(calls)))
    return dict(scored=False, input_sha256=prepare.trial.sha(PINS), rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "dispatch", "verify"))
    parser.add_argument("private", type=Path)
    parser.add_argument("binary", type=Path)
    parser.add_argument("catalog", type=Path)
    args = parser.parse_args()
    private, binary, catalog = (item.resolve() for item in (args.private, args.binary, args.catalog))
    if args.action == "prepare":
        settings, client = pins(binary, catalog)
        require(private.parent == Path("/private/tmp"), "Unexpected preflight directory")
        plans = prepare.preflight_stages(binary, client, private)
        prepare.trial.write(private / "preparation.json", dict(plans=plans, input_sha256=prepare.trial.sha(PINS)))
        check(private, binary, catalog)
        return
    plans, settings = check(private, binary, catalog)
    if args.action == "dispatch":
        committed_inputs()
        for plan in plans:
            stage = Path(plan["stage"])
            if (stage / "terminal.json").exists():
                continue
            run_slot(stage, plan, catalog, settings["inventory_deadline_seconds"],
                     Path.home() / ".codex/auth.json")
    print(json.dumps(observe(private, plans, settings), indent=2))


if __name__ == "__main__":
    main()
