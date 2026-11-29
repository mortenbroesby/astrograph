"""Count observed model-facing components from one private Codex rollout trace."""
import argparse
from contextlib import ExitStack
from importlib.metadata import version
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


if __package__:
    from . import fresh_native_replay
else:
    import fresh_native_replay


ROOT = Path(__file__).resolve().parent
ENCODING = "o200k_base"
TOKENIZER_VERSION = "0.14.0"


def require(condition):
    if not condition:
        raise ValueError("invalid or unsupported trace")


def private_json(path):
    require(not path.is_symlink() and path.is_file())
    return json.loads(path.read_bytes())


def referenced_payload(bundle, ref, expected_kind, digest):
    match = re.fullmatch(r"payloads/([0-9]+)\.json", ref["path"])
    require(match and ref["raw_payload_id"] == "raw_payload:" + match[1]
            and ref["kind"] == {"type": expected_kind})
    require(not (bundle / "payloads").is_symlink())
    path = bundle / ref["path"]
    require(not path.is_symlink() and path.is_file())
    raw = path.read_bytes()
    digest.update(hashlib.sha256(raw).digest())
    data = json.loads(raw)
    require(isinstance(data, dict))
    return data


def payload(bundle, event, role, digest):
    return referenced_payload(bundle, event[role + "_payload"], "inference_" + role, digest)


def result_parts(output, count, text_types=("input_text",)):
    if isinstance(output, str):
        return [count(output)]
    if isinstance(output, list) and all(isinstance(part, dict) and part.get("type") in text_types
                                        and isinstance(part.get("text"), str) for part in output):
        return [count(part["text"]) for part in output]
    return None


def measure(root, count, *, runtime_attribution=False):
    """Read a single bundle. Only ordinals, fixed labels and counts leave this function."""
    root = Path(root)
    bundles = [root] if (root / "manifest.json").is_file() else list(root.glob("trace-*"))
    require(len(bundles) == 1)
    bundle, = bundles
    require(not root.is_symlink() and not bundle.is_symlink())
    manifest = private_json(bundle / "manifest.json")
    require(manifest["schema_version"] == 1)
    log = bundle / "trace.jsonl"
    require(log.is_file() and not log.is_symlink())
    requests, completed, calls, cells, nested = {}, set(), {}, {}, {}
    schemas, messages, omissions = [], [], set()
    schema_list_observed = False
    tool_rounds = set()
    ended = False

    attribution = None
    if runtime_attribution:
        if __package__:
            from .runtime_delivery_attribution import Attribution
        else:
            from runtime_delivery_attribution import Attribution
        attribution = Attribution(bundle, referenced_payload)

    def schemas_for(tools, request):
        nonlocal schema_list_observed
        if not isinstance(tools, list):
            omissions.add("tool_schema")
            return
        schema_list_observed = True
        for tool in tools:
            require(isinstance(tool, dict))
            rendered = json.dumps(tool, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            schemas.append(dict(request=request, tokens=count(rendered)))

    digest = hashlib.sha256()
    def message(item, ordinal, direction):
        role = item.get("role")
        counts = result_parts(item.get("content"), count, ("input_text", "output_text", "text"))
        messages.append(dict(request=ordinal, direction=direction,
                             role=role if role in ("system", "developer", "user", "assistant", "tool") else "other",
                             part_tokens=counts))
        if counts is None:
            omissions.add("message_content")

    with log.open("rb") as stream:
        for seq, line in enumerate(stream, 1):
            digest.update(line)
            event = json.loads(line)
            require(event["schema_version"] == 1 and event["seq"] == seq
                    and event["rollout_id"] == manifest["rollout_id"])
            p = event["payload"]
            kind = p["type"]
            # Child conversations have distinct call/request identities.
            if event.get("thread_id") not in (None, manifest["root_thread_id"]):
                omissions.add("child_thread")
                continue
            if attribution is not None:
                attribution.observe(p, seq)
            if kind == "inference_started":
                key = p["inference_call_id"]
                require(key not in requests)
                ordinal = len(requests) + 1
                requests[key] = ordinal
                if attribution is not None:
                    attribution.requests[ordinal] = seq
                data = payload(bundle, p, "request", digest)
                if "tools" in data:
                    schemas_for(data["tools"], ordinal)
                items = data.get("input")
                if not isinstance(items, list):
                    omissions.add("request_input")
                    continue
                for item in items:
                    item_type = item.get("type")
                    if item_type == "message":
                        message(item, ordinal, "input")
                    elif item_type == "additional_tools":
                        schemas_for(item.get("tools"), ordinal)
                    elif item_type in ("function_call_output", "custom_tool_call_output"):
                        call = calls.get(item.get("call_id"))
                        if call is None:
                            omissions.add("unmatched_result")
                            if attribution is not None:
                                attribution.unlinked_deliveries.append(dict(request=ordinal, event=seq,
                                    part_tokens=result_parts(item.get("output"), count)))
                            continue
                        counts = result_parts(item.get("output"), count)
                        call["deliveries"].append(dict(request=ordinal, part_tokens=counts))
                        if counts is None:
                            omissions.add("result_content")
            elif kind == "inference_completed":
                key = p["inference_call_id"]
                require(key in requests and key not in completed)
                completed.add(key)
                items = payload(bundle, p, "response", digest).get("output_items")
                if not isinstance(items, list):
                    omissions.add("response_items")
                    continue
                for item in items:
                    tool = item.get("type")
                    if tool == "message":
                        message(item, requests[key], "output")
                        continue
                    if tool not in ("custom_tool_call", "function_call"):
                        if isinstance(tool, str) and tool.endswith("_call"):
                            tool_rounds.add(key)
                            omissions.add("unsupported_call")
                        continue
                    call_id = item["call_id"]
                    require(isinstance(call_id, str) and call_id and call_id not in calls)
                    if attribution is not None:
                        attribution.parents[call_id] = seq
                    arguments = item.get("input" if tool == "custom_tool_call" else "arguments")
                    size = count(arguments) if isinstance(arguments, str) else None
                    if size is None:
                        omissions.add("call_arguments")
                    tool_rounds.add(key)
                    calls[call_id] = dict(call=len(calls) + 1, request=requests[key], kind=tool,
                                          argument_tokens=size, deliveries=[], runtime_outcomes=[])
            elif kind == "code_cell_started":
                if attribution is not None and not isinstance(p.get("runtime_cell_id"), str):
                    continue
                cells[p["runtime_cell_id"]] = p.get("model_visible_call_id")
            elif kind == "tool_call_started":
                if attribution is not None and (not isinstance(p.get("tool_call_id"), str)
                        or not p.get("model_visible_call_id") and not isinstance(p.get("requester"), dict)):
                    continue
                nested[p["tool_call_id"]] = p.get("model_visible_call_id") or cells.get(
                    p["requester"].get("runtime_cell_id"))
            elif kind == "tool_call_runtime_ended":
                if attribution is not None and not isinstance(p.get("tool_call_id"), str):
                    continue
                call = calls.get(nested.get(p["tool_call_id"]))
                if call:
                    status = p.get("status")
                    call["runtime_outcomes"].append(status if status in ("completed", "failed") else "unknown")
            elif kind == "rollout_ended":
                ended = p.get("status") == "completed"
    require(requests)
    if not ended or len(requests) != len(completed):
        omissions.add("incomplete_rollout")
    if not schema_list_observed:
        omissions.add("tool_schema")
    for call in calls.values():
        deliveries = call["deliveries"]
        if not deliveries:
            omissions.add("missing_result_delivery")
        call["observed_result_tokens"] = (sum(sum(d["part_tokens"]) for d in deliveries)
                                          if deliveries and all(d["part_tokens"] is not None for d in deliveries)
                                          else None)
    report = dict(schema_version=1, scope="root-thread observed components", inference_requests=len(requests),
                model_tool_rounds=len(tool_rounds), calls=list(calls.values()), schemas=schemas, messages=messages,
                evidence_sha256=digest.hexdigest(),
                schema_representation="sorted compact JSON, UTF-8, unescaped Unicode",
                observed_schema_tokens=sum(s["tokens"] for s in schemas) if schema_list_observed else None,
                omissions=sorted(omissions), complete_context_tokens=None, portable_transcript_tokens=None,
                context_limitation="Protocol framing, hidden content and server-retained context are unmeasured.")
    if attribution is not None:
        report["runtime_attribution"] = attribution.finish(calls, omissions)
    return report


def capture(args, directory):
    env = dict(os.environ, CODEX_ROLLOUT_TRACE_ROOT=str(directory))
    process = subprocess.run([sys.executable, "-B", str(ROOT / "native_trial.py"), "codex",
                              args.question, str(args.trial)], env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL)
    # Retain only non-content metrics from the trial. No response text, commands or diagnostics.
    record = json.loads(process.stdout)
    questions = {q["id"]: q for q in private_json(ROOT / "questions.json")}
    fresh_native_replay.verify(record, questions)
    require(record["client"] == "codex" and record["question"] == args.question and record["trial"] == args.trial)
    # Verification checks raw counters, scores, and timing. Publish no answer, arguments or payloads.
    fields = ("schema_version", "suite", "client", "version", "launcher_sha256", "question", "trial",
              "source_revision", "source_sha256", "scorer_revision", "platform", "architecture",
              "verdict", "reason", "process_status", "timing_boundary", "probe_and_command_seconds",
              "model_command_seconds", "usage_complete", "usage_semantics_revision", "normalized_tokens")
    return {field: record[field] for field in fields}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    live = commands.add_parser("capture")
    live.add_argument("question", choices=[q["id"] for q in private_json(ROOT / "questions.json")])
    live.add_argument("trial", type=int)
    live.add_argument("--retain", type=Path, help="create a new private directory outside the checkout")
    replay = commands.add_parser("replay")
    replay.add_argument("directory", type=Path)
    replay.add_argument("--runtime-attribution", action="store_true")
    args = parser.parse_args()
    try:
        import tiktoken
        require(version("tiktoken") == TOKENIZER_VERSION)
        encoder = tiktoken.get_encoding(ENCODING)
        with ExitStack() as stack:
            trial = None
            if args.action == "capture":
                require(args.trial > 0)
                if args.retain is None:
                    directory = Path(stack.enter_context(tempfile.TemporaryDirectory()))
                else:
                    directory = args.retain.resolve()
                    require(not directory.is_relative_to(ROOT.parent))
                    directory.mkdir(mode=0o700, exist_ok=False)
                trial = capture(args, directory)
            else:
                directory = args.directory
            try:
                report = measure(directory, lambda text: len(encoder.encode_ordinary(text)),
                                 runtime_attribution=getattr(args, "runtime_attribution", False))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                if trial is None:
                    raise
                print(json.dumps(dict(portable=None, reason="unavailable or malformed trace", native=trial)))
                return 1
            report.update(tokenizer="tiktoken", tokenizer_version=TOKENIZER_VERSION, encoding=ENCODING)
            print(json.dumps(dict(portable=report, native=trial), indent=2))
            return int(trial is not None and trial["verdict"] != "passed")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError, RuntimeError):
        print("Portable measurement unavailable: invalid trace, capture or tokenizer.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
