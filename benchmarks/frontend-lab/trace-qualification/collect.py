"""Audit the private live receipts and project delivery indicators."""
import argparse
from collections import Counter
import json
import re
import shlex
from pathlib import Path

import qualification as q

LEGACY_AUDIT = q.ROOT / "benchmarks/native-cli-trial/audit.py"


def delivered_lines(output, command, root):
    """Authenticate each delivered row/block against its own source identity.

    Support the receipts' rg rows, numbered shell pipelines (bound through the
    call ID to their invocation), and JSON MCP excerpt rows. Unknown formats
    fail closed; an invocation path alone never establishes delivery.
    """
    found = set()

    def source(path):
        if not isinstance(path, str):
            return None
        relative = path.removeprefix('./')
        candidate = root / relative
        if (Path(relative).is_absolute() or '..' in Path(relative).parts
                or not candidate.resolve().is_relative_to(root.resolve())
                or not candidate.is_file()):
            return None
        return relative, candidate.read_text().splitlines()

    def row(path, first, last, excerpt):
        live = source(path)
        if (live is None or type(first) is not int or type(last) is not int
                or not 1 <= first <= last <= len(live[1]) or not isinstance(excerpt, str)):
            return
        if excerpt.splitlines() == live[1][first-1:last]:
            found.update((live[0], n) for n in range(first, last+1))

    def structured(value):
        if isinstance(value, str):
            try:
                structured(json.loads(value))
            except (ValueError, RecursionError):
                pass
        elif isinstance(value, list):
            for item in value:
                structured(item)
        elif isinstance(value, dict):
            if {'path', 'start_line', 'end_line', 'excerpt'} <= value.keys():
                row(value['path'], value['start_line'], value['end_line'], value['excerpt'])
            for key, item in value.items():
                if key != 'excerpt':
                    structured(item)

    structured(output)
    # Provider wrappers put JSON after Output:, rather than at byte zero.
    if '\nOutput:\n' in output:
        structured(output.split('\nOutput:\n', 1)[1])
    for match in re.finditer(r'(?m)^([^\n:]+):(\d+):(.*)$', output):
        row(match[1], int(match[2]), int(match[2]), match[3])

    numbered = [(int(m[1]), m[2]) for m in
                re.finditer(r'(?m)^ *([0-9]+)\t(.*)$', output)]
    # Only the literal read pipelines used in the retained receipts are parsed.
    # shlex preserves semicolons inside quoted sed ranges; no shell is executed.
    lexer = shlex.shlex(command.replace('\n', ';'), posix=True, punctuation_chars=';|')
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return found
    commands, current = [], []
    for token in tokens + [';']:
        if token == ';':
            commands.append(current)
            current = []
        else:
            current.append(token)
    cursor = 0
    rg_paths = []
    bare_rg_safe = True
    for tokens in commands:
        if not tokens:
            continue
        if tokens[:2] == ['rg', '-n'] and len(tokens) == 4 and not tokens[2].startswith('-'):
            path = tokens[3]
            if (not path.startswith('-') and re.fullmatch(r'[\w./-]+', path)
                    and source(path) is not None):
                rg_paths.append(path)
                continue
            # The retained multi-file brace search emits path-prefixed rows.
            # Require two existing literal alternatives; do not infer identity
            # from a glob, directory, option, or an unknown shell expression.
            brace = re.fullmatch(r'([\w./-]+)\{([\w.,*?-]+)\}', path)
            if (brace and source(path) is None and len({
                    brace[1] + name for name in brace[2].split(',')
                    if re.fullmatch(r'[\w.-]+', name)
                    and source(brace[1] + name) is not None}) >= 2):
                continue
            bare_rg_safe = False
            continue
        if len(tokens) < 3 or tokens[:2] not in (['nl', '-ba'], ['cat', '-n']):
            bare_rg_safe = False
            continue
        live = source(tokens[2])
        if live is None:
            return found
        indices = list(range(1, len(live[1])+1))
        pipeline = tokens[3:]
        if pipeline:
            if pipeline[:3] == ['|', 'sed', '-n'] and len(pipeline) == 4:
                ranges = pipeline[3].split(';')
                if not all(re.fullmatch(r'\d+(?:,\d+)?p', part) for part in ranges):
                    return found
                indices = []
                for part in ranges:
                    bounds = [int(n) for n in part[:-1].split(',')]
                    indices.extend(range(bounds[0], min(bounds[-1], len(live[1]))+1))
                # sed visits source lines in order, even when ranges are reversed.
                indices = sorted(set(indices))
            elif (pipeline[:2] == ['|', 'head'] and len(pipeline) == 3
                  and re.fullmatch(r'-\d+', pipeline[2])):
                indices = indices[:int(pipeline[2][1:])]
            else:
                return found
        for number in indices:
            if (cursor >= len(numbered) or number > len(live[1])
                    or numbered[cursor] != (number, live[1][number-1])):
                # Truncated or unrecognized blocks cannot lend identity to later text.
                return found
            found.add((live[0], number))
            cursor += 1
    # Bare number-colon rows have no path of their own. Bind them only when
    # exactly one literal single-file rg can have produced them, and all other
    # commands use the recognized, distinguishable output shapes above.
    if bare_rg_safe and len(rg_paths) == 1:
        for match in re.finditer(r'(?m)^([0-9]+):(.*)$', output):
            row(rg_paths[0], int(match[1]), int(match[1]), match[2])
    return found


def wire_diagnostics(audit, slot, plan):
    """Match path- and coordinate-authenticated provider-visible source."""
    traces = list((slot / "traces").rglob("trace.jsonl"))
    if len(traces) != 1:
        return None
    trace = traces[0]
    delivered = []
    commands = {}
    offered = set()
    called = Counter()
    broker_limits = []
    for row in audit.rows(trace):
        event = row["payload"]
        if event["type"] == "tool_call_started":
            call = audit.event_payload(trace, event, "invocation_payload", "tool_invocation")
            if call.get("tool_name") == "exec_command":
                arguments = call.get("payload", {}).get("arguments", {})
                if isinstance(arguments, str):
                    arguments = json.loads(arguments)
                commands[event["model_visible_call_id"]] = arguments.get("cmd", "")
            if call.get("tool_namespace") == "mcp__astrograph":
                called[call["tool_name"]] += 1
            if call.get("tool_name") == "tool_search":
                arguments = call.get("payload", {}).get("arguments")
                if isinstance(arguments, dict):
                    broker_limits.append(arguments.get("limit"))
        if event["type"] != "inference_started":
            continue
        request = audit.event_payload(trace, event, "request_payload", "inference_request")
        tools = request.get("tools", []) + [
            tool for item in request["input"] for tool in item.get("tools", [])
        ]
        for group in tools:
            if group.get("name") == "mcp__astrograph":
                offered.update(tool["name"] for tool in group["tools"])
        for item in request["input"]:
            if item.get("type") not in ("function_call_output", "custom_tool_call_output"):
                continue
            output = item.get("output")
            if isinstance(output, str):
                delivered.append((output, commands.get(item.get("call_id"), "")))
            elif isinstance(output, list):
                delivered.extend((part.get("text", ""), commands.get(item.get("call_id"), ""))
                                 for part in output if isinstance(part, dict))
    root = Path(plan["stage"]) / "corpus" / "demos/birthday-house"
    active = "game.ts" if plan["variant"] == "original" else "projector-game.ts"
    anchors = {
        "dialog_forwards_callback": ("index.tsx", 262),
        "overlay_forwards_callback": ("index.tsx", 174),
        "project_action": ("inspection.tsx", 311),
        "active_rule": (active, 60),
        "ui_active_import": ("inspection.tsx", 5),
        "round_active_import": ("use-house-round.ts", 2),
    }
    lines = set().union(*(delivered_lines(output, command, root.parent.parent)
                          for output, command in delivered))
    present = {}
    for key, (path, line) in anchors.items():
        present[key] = (q.PREFIX + path, line) in lines
    return dict(delivery_indicators=present, offered_mcp_tools=sorted(offered),
                mcp_calls_by_tool=dict(called), broker_search_limits=broker_limits)


def split_citations(answer):
    """Split long citations for diagnostics while preserving their source coverage."""
    claims = []
    for claim in answer["claims"]:
        citations = []
        for citation in claim["citations"]:
            start, end = citation["start"], citation["end"]
            if type(start) is int and type(end) is int and 1 <= start <= end and end - start >= 8:
                citations.extend(dict(citation, start=i, end=min(end, i + 7))
                                 for i in range(start, end + 1, 8))
            else:
                citations.append(citation)
        claims.append(dict(claim, citations=citations))
    return dict(answer, claims=claims)


def collect(private):
    audit = q.load("qualification_receipt_audit", LEGACY_AUDIT)
    freeze_path = q.HERE / "freeze.json"
    freeze = q.read(freeze_path)
    settings = freeze["settings"]
    view = {"model": settings["model"], "reasoning": settings["effort"]}
    plans = q.read(private / "preparation.json")["plans"]
    q.require([(p["slot"], p["variant"], p["frozen_arm"]) for p in plans] ==
              [(p["slot"], p["variant"], p["arm"]) for p in freeze["roster"]], "unexpected roster")
    result = []
    for plan in plans:
        slot = private / f"slot-{plan['slot']}"
        q.require(plan["freeze_sha256"] == q.sha(freeze_path), "receipt freeze differs")
        q.require((slot / "terminal.json").is_file(), "missing terminal receipt")
        q.verify_source(Path(plan["stage"]) / "corpus", plan["variant"], freeze)
        observed = audit.inspect(private, plan, view)
        observed["variant"] = plan["variant"]
        observed["treatment"] = plan["frozen_arm"]
        result.append(observed | (wire_diagnostics(audit, slot, plan) or {}))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private", type=Path)
    args = parser.parse_args()
    print(json.dumps(collect(args.private.resolve()), indent=2))
