"""Run and inspect the four approved ordinary TypeScript qualification slots."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent / "matched"))
from check_private import checked_payload
from visible_tokens import payload


ENVIRONMENT_KEYS = ("PATH", "HOME", "TMPDIR", "TERM", "LANG")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def offer_digest(request):
    tools = list(request.get("tools", []))
    for item in request["input"]:
        if item.get("type") == "additional_tools":
            require(isinstance(item.get("tools"), list), "invalid nested tool offer")
            tools.extend(item["tools"])
    canonical = json.dumps(tools, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def verify_first_request(request, slot):
    require(offer_digest(request) == slot["expected_offer_sha256"], "unexpected tool offer")
    require(request["model"] == slot["model"] and request["tool_choice"] == "auto", "wrong model settings")
    require(request.get("reasoning", {}).get("effort") == "low", "wrong reasoning effort")
    require(not request.get("previous_response_id"), "unexpected previous response")
    items = request["input"]
    user = [item for item in items if item.get("type") == "message" and item.get("role") == "user"]
    require(len(user) == 2 and items[-1] == user[-1]
            and all(item.get("type") in ("message", "additional_tools")
                    and item.get("role") in ("developer", "user") for item in items),
            "unexpected prior conversation")
    context = "".join(part["text"] for part in user[0]["content"])
    require(context.startswith("<environment_context>") and slot["cwd"] in context, "wrong task environment")
    require([part["text"] for part in user[-1]["content"]] == [slot["argv"][-1]], "wrong question")


def native_payload(bundle, event, field, kind, hashed):
    value = checked_payload(bundle, event[field], kind)
    with (bundle / event[field]["path"]).open("rb") as stream:
        hashed.update(hashlib.file_digest(stream, "sha256").digest())
    return value


def verify_trial_permissions(config, slot):
    permissions = config["permission_profile"]
    records = permissions["file_system"]["entries"]
    entries = {entry["path"]["path"]: entry["access"] for entry in records
               if entry["path"]["type"] == "path"}
    special = [entry for entry in records if entry["path"]["type"] != "path"]
    root_read = [{"path": {"type": "special", "value": {"kind": "root"}}, "access": "read"}]
    expected = {"/Users": "deny", "/private/tmp": "deny", "/private/var/folders": "deny", slot["cwd"]: "read"}
    helper = Path(slot["argv"][0]).resolve().parent.parent / "codex-resources/zsh/bin/zsh"
    arg0 = re.escape(str(Path.home() / ".codex/tmp/arg0")) + r"/codex-arg0[A-Za-z0-9]+"
    require(config["cwd"] == slot["cwd"] and config["approval_policy"] == "never"
            and config["active_permission_profile"]["id"] == "trial"
            and permissions["type"] == "managed" and permissions["network"] == "restricted"
            and permissions["file_system"]["type"] == "restricted"
            and special == root_read and len(records) == len(entries) + len(special)
            and all(entries.get(path) == access for path, access in expected.items())
            and all(entries[path] == "deny" or
                    (entries[path] == "read" and (path == str(helper) or re.fullmatch(arg0, path)))
                    for path in entries.keys() - expected.keys()), "unexpected trial permissions")


def inspect_trace(slot, frozen_plan_sha256):
    """Match emitted tools and native terminal results to the next provider input."""
    root = Path(slot["trace_destination"])
    reservation = read(root.parent / "reservation.json")
    terminal = read(root.parent / "terminal.json")
    require(reservation["slot"] == terminal["slot"] == slot["slot"]
            and reservation["freeze_sha256"] == frozen_plan_sha256, "slot reservation mismatch")
    trace, = list(root.rglob("trace.jsonl"))
    bundle = trace.parent
    require(not trace.is_symlink() and not bundle.is_symlink(), "linked trace")
    manifest = read(bundle / "manifest.json")
    require(manifest["schema_version"] == 1, "unsupported trace")
    lower = reservation["started_unix_ns"] // 1_000_000
    upper = terminal["finished_unix_ns"] // 1_000_000
    require(type(manifest["started_at_unix_ms"]) is int and lower <= manifest["started_at_unix_ms"] <= upper,
            "trace outside slot attempt")
    hashed = hashlib.sha256()
    for path in (root.parent / "reservation.json", root.parent / "terminal.json", bundle / "manifest.json", trace):
        hashed.update(bytes.fromhex(digest(path)))
    requests, emitted, terminals, deliveries = set(), {}, {}, []
    native_starts = {}
    configs = 0
    active = None
    ended = False
    for index, raw in enumerate(trace.read_bytes().splitlines(), start=1):
        row = json.loads(raw)
        require(row["schema_version"] == 1 and row["seq"] == index
                and row["rollout_id"] == manifest["rollout_id"]
                and type(row["wall_time_unix_ms"]) is int
                and lower <= row["wall_time_unix_ms"] <= upper, "trace identity mismatch")
        require(row.get("thread_id") in (None, manifest["root_thread_id"]), "unexpected child trace")
        event = row["payload"]
        kind = event["type"]
        if kind == "inference_started":
            identity = event["inference_call_id"]
            require(active is None and identity not in requests, "unexpected inference start")
            request = payload(bundle, event, "request", hashed)
            if not requests:
                require(configs == 1, "missing initial permission config")
                verify_first_request(request, slot)
            require(request["model"] == slot["model"] and request["reasoning"]["effort"] == "low",
                    "model drifted in continuation")
            for item in request["input"]:
                if item.get("type") != "function_call_output":
                    continue
                call = item["call_id"]
                require(call in emitted and call in terminals
                        and terminals[call]["output"] == item["output"], "unverified provider tool delivery")
                if call not in deliveries:
                    deliveries.append(call)
            active = identity
            requests.add(identity)
        elif kind == "inference_completed":
            require(active is not None and event["inference_call_id"] == active, "inference completion mismatch")
            response = payload(bundle, event, "response", hashed)
            for item in response["output_items"]:
                if item.get("type") != "function_call":
                    require(not item["type"].endswith("_call"), "unexpected tool routing")
                    continue
                call = item["call_id"]
                require(call not in emitted, "duplicate provider tool call")
                emitted[call] = item
            active = None
        elif event.get("event_type") == "session_configured":
            config = native_payload(bundle, event, "event_payload", "protocol_event", hashed)
            verify_trial_permissions(config, slot)
            configs += 1
        elif kind == "tool_call_started":
            call = native_payload(bundle, event, "invocation_payload", "tool_invocation", hashed)
            runtime = event["tool_call_id"]
            require(runtime not in native_starts, "duplicate native tool invocation")
            native_starts[runtime] = (event["model_visible_call_id"], call)
        elif kind == "tool_call_ended":
            terminal = native_payload(bundle, event, "result_payload", "tool_result", hashed)
            require(terminal["type"] == "direct_response", "unexpected native tool result")
            item = terminal["response_item"]
            call, invocation = native_starts.pop(event["tool_call_id"])
            require(item["type"] == "function_call_output" and item["call_id"] == call
                    and call not in terminals, "unverified native tool output")
            terminals[call] = item | {"native_invocation": invocation}
        elif kind == "rollout_ended":
            ended = event["status"] == "completed"
    require(requests, "no actual provider request captured")
    result = []
    for call, item in emitted.items():
        if call in deliveries:
            invocation = terminals[call]["native_invocation"]
            expected = item.get("namespace")
            require(invocation.get("tool_namespace") == expected and invocation["tool_name"] == item["name"]
                    and invocation["payload"]["arguments"] == item["arguments"],
                    "native invocation differs from provider choice")
        result.append({
            "namespace": item.get("namespace"), "name": item["name"],
            "arguments": item["arguments"], "output": terminals[call]["output"] if call in deliveries else None,
            "delivered": call in deliveries,
        })
    return {
        "complete_trace": ended and active is None, "request_count": len(requests),
        "trace_payload_sha256": hashed.hexdigest(), "tool_calls": result,
    }


def verify_inputs(plan):
    require(plan["claim"] == "2bb1a54d1b8c428a923af7847d0522d2", "wrong controller claim")
    slots = plan["slots"]
    require([slot["slot"] for slot in slots] == [1, 2, 3, 4], "incorrect slot order")
    require(all(slot["deadline_seconds"] == 100 and slot["max_launches"] == 1 for slot in slots),
            "attempt limits changed")
    for slot in slots:
        cwd = Path(slot["cwd"])
        manifest_path = cwd.parent / f'{slot["source"]}-source-manifest.json'
        require(digest(manifest_path) == slot["source_manifest_sha256"], "source manifest changed")
        files = list(cwd.rglob("*"))
        require(not any(path.is_symlink() for path in files), "linked content in source export")
        hashes = {path.relative_to(cwd).as_posix(): digest(path) for path in files if path.is_file()}
        require(hashes == read(manifest_path), "source export changed")
        require(digest(Path(slot["argv"][0])) == plan["codex_sha256"], "client changed")
        require(digest(Path(slot["binary"])) == plan["astrograph_sha256"], "installed product changed")
        require(digest(Path(slot["catalog"])) == plan["model_catalog_sha256"], "model catalog changed")


def run(plan, freeze_digest):
    verify_inputs(plan)
    for slot in plan["slots"]:
        directory = Path(slot["trace_destination"]).parent
        require(not any((directory / name).exists() for name in
                        ("reservation.json", "terminal.json", "events.jsonl", "stderr.log", "trace", "answer")),
                "slot artifacts already exist")
    for slot in plan["slots"]:
        directory = Path(slot["trace_destination"]).parent
        write(directory / "reservation.json", {"slot": slot["slot"], "freeze_sha256": freeze_digest,
                                                "started_unix_ns": time.time_ns()})
        env = {name: os.environ[name] for name in ENVIRONMENT_KEYS if name in os.environ}
        env["CODEX_ROLLOUT_TRACE_ROOT"] = slot["trace_destination"]
        started = time.monotonic()
        result = {"slot": slot["slot"], "status": "not_launched"}
        try:
            with (directory / "events.jsonl").open("xb") as stdout, (directory / "stderr.log").open("xb") as stderr:
                child = subprocess.Popen(slot["argv"], cwd=slot["cwd"], env=env, stdout=stdout, stderr=stderr,
                                         start_new_session=True)
                result["status"] = "launched"
                try:
                    code = child.wait(timeout=slot["deadline_seconds"])
                    result.update(status="completed" if code == 0 else "failed", exit_code=code)
                except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    status = "interrupted" if isinstance(error, KeyboardInterrupt) else "timeout"
                    result.update(status=status, exit_code=child.wait())
                    if isinstance(error, KeyboardInterrupt):
                        raise
        except OSError as error:
            result["error_type"] = type(error).__name__
        finally:
            result["elapsed_seconds"] = round(time.monotonic() - started, 3)
            result["finished_unix_ns"] = time.time_ns()
            write(directory / "terminal.json", result)
            print(json.dumps(result), flush=True)


def verify_freeze_receipt(receipt, review_bytes, plan_path):
    require(receipt["plan_sha256"] == digest(plan_path), "private plan differs from published freeze")
    require(receipt["launcher_sha256"] == digest(Path(__file__)), "launcher differs from published freeze")
    evidence = {
        "isolation_sha256": "focused-ordinary-native-isolation.json",
        "matcher_controls_sha256": "focused-ordinary-matcher-controls.json",
        "one_shot_controls_sha256": "focused-ordinary-launch-controls.json",
    }
    for key, name in evidence.items():
        require(receipt[key] == digest(plan_path.parent / name), "freeze evidence changed")
    require(receipt["review_sha256"] == hashlib.sha256(review_bytes).hexdigest(),
            "independent acceptance changed")
    review = json.loads(review_bytes)
    checked = ("plan_sha256", "launcher_sha256", *evidence)
    require(review["reviewer"] == "admission_review_inventory" and review["verdict"] == "accepted"
            and all(review[key] == receipt[key] for key in checked)
            and receipt["scored_dispatches"] == 0, "missing acceptance of exact freeze evidence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "run", "inspect"))
    parser.add_argument("plan", type=Path)
    parser.add_argument("--publication")
    args = parser.parse_args()
    plan = read(args.plan)
    if args.action == "verify":
        verify_inputs(plan)
    elif args.action == "inspect":
        for slot in plan["slots"]:
            directory = Path(slot["trace_destination"]).parent
            try:
                write(directory / "transport-inspection.json", inspect_trace(slot, digest(args.plan)))
            except (OSError, ValueError, KeyError, TypeError) as error:
                write(directory / "transport-inspection.json", {"verified": False, "reason": str(error)[:240]})
    else:
        publication = args.publication
        require(publication and len(publication) == 40 and all(c in "0123456789abcdef" for c in publication),
                "exact published freeze commit required")
        receipt = json.loads(subprocess.check_output(
            ["git", "show", f"{publication}:{HERE.relative_to(HERE.parents[2])}/freeze.json"]
        ))
        review_bytes = subprocess.check_output(
            ["git", "show", f"{publication}:{HERE.relative_to(HERE.parents[2])}/freeze-review.json"]
        )
        verify_freeze_receipt(receipt, review_bytes, args.plan)
        remote = subprocess.check_output(
            ["gh", "api", "repos/mortenbroesby/astrograph/git/ref/heads/bench/qualify-focused-typescript-tool-offer",
             "--jq", ".object.sha"], text=True
        ).strip()
        require(remote == publication, "freeze commit is not the published trial head")
        run(plan, receipt["plan_sha256"])


if __name__ == "__main__":
    main()
