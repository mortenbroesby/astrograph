"""Summarize private client events, request payloads and tool provenance."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shlex
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/frontend-lab/grounded-trace-pairs"))
from audit_live import EXPECTED_TOOLS, event_payload, export_matches, shell_scope


def load(path):
    return json.loads(path.read_bytes())


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def digest(raw):
    return sha256(raw).hexdigest()


def expected_paths(plan):
    field = next(x for x in plan["argv"] if x.startswith("permissions.trial.filesystem="))
    return dict(re.findall(r'"([^"]+)"=(?:"(read|write|deny)")', field))


def scope_ok(config, corpus, plan, slot):
    if (config["type"] != "session_configured" or config["cwd"] != str(corpus)
            or config["approval_policy"] != "never"
            or config["active_permission_profile"]["id"] != "trial"):
        return False
    permissions = config["permission_profile"]
    records = permissions["file_system"]["entries"]
    paths = {row["path"]["path"]: row["access"] for row in records if row["path"]["type"] == "path"}
    expected = expected_paths(plan)
    root = expected.pop(":root")
    special = [row for row in records if row["path"]["type"] != "path"]
    root_read = [{"path": {"type": "special", "value": {"kind": "root"}}, "access": "read"}]
    if (root != "read" or special != root_read or len(records) != len(paths) + len(special)
            or not all(paths.get(path) == access for path, access in expected.items())):
        return False
    if (permissions["type"] != "managed" or permissions["network"] != "restricted"
            or permissions["file_system"]["type"] != "restricted"):
        return False
    # Match audit_live's bundled helper and full arg0 pattern. This trial stages
    # source separately, so the client profile belongs to the receipt slot.
    executable = Path(shutil.which("codex")).resolve()
    helper = str(executable.parent.parent / "codex-resources/zsh/bin/zsh")
    arg0 = re.escape(str(slot / "client-config/tmp/arg0")) + r"/codex-arg0[A-Za-z0-9]+"
    extras = paths.keys() - expected.keys()
    return all(paths[p] == "read" and (p == helper or re.fullmatch(arg0, p))
               for p in extras)


RETRIEVAL_SUBCOMMANDS = {"search", "occurrences", "follow-import"}


def cli_argv(command, binary):
    """Recognize only a direct execution whose status belongs to Astrograph."""
    try:
        outer = shlex.split(command)
        if len(outer) != 3 or outer[0] != "/bin/zsh" or outer[1] not in ("-c", "-lc"):
            return None
        script = outer[2].strip()
        if "\n" in script:
            return None
        parser = shlex.shlex(script, posix=True, punctuation_chars=True)
        parser.whitespace_split = True
        argv = list(parser)
    except ValueError:
        return None
    if len(argv) < 2 or argv[0] != str(binary):
        return None
    if any(token and set(token) <= set("();|&<>") for token in argv):
        return None
    return argv


def cli_retrieval(argv):
    return argv[1] in RETRIEVAL_SUBCOMMANDS and not {"-h", "--help"}.intersection(argv[2:])


def inspect(root, plan, freeze):
    slot = root / f"slot-{plan['slot']}"
    corpus = Path(plan["stage"]) / "corpus"
    terminal = load(slot / "terminal.json")
    launch = load(slot / "launch.json")
    retained = rows(slot / "events")
    answer = slot / "answer"
    result = {
        "slot": plan["slot"], "state": terminal["state"], "task": plan["task"], "arm": plan["arm"],
        "seconds": terminal["seconds"], "returncode": terminal["exit_code"],
        "completed_turn": any(row["type"] == "turn.completed" for row in retained),
        "provider_usage": next((row.get("usage") for row in retained if row["type"] == "turn.completed"), None),
        "answer_sha256": digest(answer.read_bytes()) if answer.is_file() else None,
        "event_sha256": digest((slot / "events").read_bytes()),
        "launch_matches": plan == load(slot / "plan.json") == launch["plan"],
        "source_export_verified": export_matches(corpus, plan["source_pin"]),
    }
    traces = list((slot / "traces").rglob("trace.jsonl"))
    if len(traces) != 1:
        return result | {"trace": "missing or ambiguous"}
    trace = traces[0]
    frames = [row["payload"] for row in rows(trace)]
    requests = [event_payload(trace, e, "request_payload", "inference_request")
                for e in frames if e["type"] == "inference_started"]
    if not requests:
        return result | {"trace": "no provider inference"}
    first = requests[0]
    messages = [(item.get("role"), "".join(piece.get("text", "") for piece in item.get("content", [])))
                for item in first["input"] if item.get("type") == "message"]
    prompt = plan["argv"][-1]
    user_extra = [text for role, text in messages if role == "user" and text != prompt]
    wrapper_ok = (messages.count(("user", prompt)) == 1 and len(user_extra) == 1
                  and user_extra[0].startswith("<environment_context>") and str(corpus) in user_extra[0]
                  and not first.get("previous_response_id")
                  and all(r["model"] == freeze["model"] and r["reasoning"]["effort"] == freeze["reasoning"]
                          for r in requests))
    developer = []
    for role, text in messages:
        if role == "developer":
            text = text.replace(str(slot), "PRIVATE_SLOT")
            text = re.sub(r"/private/var/tmp/astro-cli-slot-[a-zA-Z0-9_]+", "STAGED_SLOT", text)
            developer.append(re.sub(r"/codex-arg0[A-Za-z0-9]+", "/codex-arg0REDACTED", text))
    namespace = "mcp__astrograph" if plan["arm"] == "mcp" else None
    offered = [tool for request in requests for tool in request.get("tools", []) + [
        nested for item in request["input"] for nested in item.get("tools", [])]]
    allowed = {"functions": EXPECTED_TOOLS[None]}
    if namespace:
        allowed[namespace] = EXPECTED_TOOLS[namespace]
    schema_ok = all(tool.get("type") == "tool_search" and namespace is not None
                    or tool.get("type") == "namespace" and tool.get("name") in allowed
                    and all(n.get("type") == "function" and n.get("name") in allowed[tool["name"]]
                            for n in tool["tools"]) for tool in offered)
    calls = [event_payload(trace, e, "invocation_payload", "tool_invocation")
             for e in frames if e["type"] == "tool_call_started"]
    configs = [event_payload(trace, e, "event_payload", "protocol_event")
               for e in frames if e.get("event_type") == "session_configured"]
    commands = [event["item"] for event in retained if event["type"] == "item.completed"
                and event["item"]["type"] == "command_execution"]
    binary = Path(plan["stage"]) / "tools/astrograph"
    cli_execs = [(command, argv) for command in commands
                 if plan["arm"] == "cli" and (argv := cli_argv(command.get("command", ""), binary))]
    mcp_calls = [call for call in calls if call.get("tool_namespace") == "mcp__astrograph"]
    return result | {
        "trace": "verified payload hashes",
        "model_inferences": len(requests),
        "wrapper_scope_verified": wrapper_ok,
        "neutral_developer_wrapper_sha256": digest(json.dumps(developer).encode()),
        "tool_inventory_verified": schema_ok and all(
            call.get("tool_namespace") in (None, "functions", namespace) and call.get("tool_name") in
            EXPECTED_TOOLS.get(None if call.get("tool_namespace") == "functions" else
                               call.get("tool_namespace"), set()) for call in calls),
        "shell_scope_verified": len(configs) == 1 and scope_ok(configs[0], corpus, plan, slot)
        and all(shell_scope(call, corpus) for call in calls),
        "first_tool": calls[0].get("tool_name") if calls else None,
        "cli_commands": len(cli_execs),
        "cli_successful_commands": sum(command["exit_code"] == 0 for command, _ in cli_execs),
        "cli_successful_retrievals": sum(command["exit_code"] == 0 and cli_retrieval(argv)
                                         for command, argv in cli_execs),
        "mcp_calls": len(mcp_calls),
        "shell_commands": len(commands) - len(cli_execs),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    args = parser.parse_args()
    root = args.private.resolve()
    freeze_path = ROOT / "benchmarks/native-cli-trial/freeze.json"
    freeze = load(freeze_path)
    for plan in load(root / "preparation.json")["plans"]:
        if not (root / f"slot-{plan['slot']}/terminal.json").is_file():
            continue
        if plan["freeze_sha256"] != digest(freeze_path.read_bytes()):
            raise ValueError("freeze differs")
        print(json.dumps(inspect(root, plan, freeze), sort_keys=True))


if __name__ == "__main__":
    main()
