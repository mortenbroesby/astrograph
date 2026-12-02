"""Attribute exact source spans to authenticated provider-visible tool outputs."""
import hashlib
import json


def delivered_rows(tool, output, unpack):
    if isinstance(output, list):
        rows = []
        for part in output:
            if part.get("type") != "input_text":
                continue
            text = part["text"]
            if text.startswith("Wall time: ") and text.endswith("\nOutput:"):
                continue
            rows.extend(delivered_rows(tool, text, unpack))
        return rows
    text = output.split("Output:\n", 1)[-1]
    result = json.loads(text)
    if tool == "search_code":
        if isinstance(result, list):
            candidates = result
        elif "hits" in result:
            candidates = result["hits"]
        elif "packed_hits" in result:
            candidates = unpack(result["packed_hits"])["hits"]
        else:
            candidates = []
    elif tool == "follow_import":
        candidates = [result["import"], result["destination"]] if result["status"] == "resolved" else []
    elif tool == "read_selected":
        candidates = [result] if result["status"] == "current" else []
    else:
        raise ValueError(f"Unknown Astrograph function {tool}")
    fields = {"path", "start_byte", "end_byte", "start_line", "end_line", "excerpt"}
    return [row for row in candidates if fields <= row.keys()]


ASTROGRAPH_NAMESPACE = "mcp__astrograph"
ASTROGRAPH_FUNCTIONS = {"search_code", "read_selected", "follow_import"}


def attribute_events(events, root, unpack, authenticate):
    """Count only exact rows from provider outputs linked to an earlier tool call."""
    calls, outputs, spans = {}, {}, []
    duplicates = 0
    for event_type, payload in events:
        if event_type == "call":
            call_id, invocation = payload
            if not call_id or call_id in calls:
                raise ValueError("Missing or duplicate model-visible call ID")
            calls[call_id] = invocation
            continue
        for item in payload["input"]:
            if item.get("type") not in ("function_call_output", "custom_tool_call_output"):
                continue
            call_id = item.get("call_id")
            if call_id not in calls:
                raise ValueError("Provider output has no earlier authenticated call")
            invocation = calls[call_id]
            if invocation.get("tool_namespace") != ASTROGRAPH_NAMESPACE:
                continue
            tool = invocation.get("tool_name")
            if tool not in ASTROGRAPH_FUNCTIONS or item["type"] != "function_call_output":
                raise ValueError("Unknown Astrograph provider output format")
            output = item["output"]
            encoded = json.dumps(output, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
            digest = hashlib.sha256(encoded).hexdigest()
            if call_id in outputs:
                if outputs[call_id] != digest:
                    raise ValueError("Astrograph call has conflicting provider outputs")
                duplicates += 1
                continue
            outputs[call_id] = digest
            for row in delivered_rows(tool, output, unpack):
                span = {key: row[key] for key in ("path", "start_byte", "end_byte", "start_line", "end_line")}
                spans.append(dict(span, call_id=call_id, tool=tool, response_sha256=digest,
                                  span_sha256=authenticate(row, root)))
    names = {call_id: call["tool_name"] for call_id, call in calls.items()
             if call.get("tool_namespace") == ASTROGRAPH_NAMESPACE}
    return dict(astrograph_calls=names, output_calls=len(outputs), duplicate_outputs=duplicates,
                exact_spans=spans)


def trace_events(trace, audit):
    for row in audit.rows(trace):
        event = row["payload"]
        if event["type"] == "tool_call_started":
            invocation = audit.event_payload(trace, event, "invocation_payload", "tool_invocation")
            yield "call", (event["model_visible_call_id"], invocation)
        elif event["type"] == "inference_started":
            yield "request", audit.event_payload(trace, event, "request_payload", "inference_request")
