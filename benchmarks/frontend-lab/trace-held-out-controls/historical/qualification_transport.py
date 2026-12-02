"""Authenticate the request tool offer, subsequent delivery, and shell overlap."""
from hashlib import sha256
import json
import sys
from pathlib import Path
import shared_inputs
sys.path.append(str(Path(__file__).resolve().parents[1] / "trace-exact-lines-diagnostic"))
import assess
from continuation_replay import verify_response_chain
from wording_transport import ReceiptDirectory
from wording_replay import calls_for_attempt


def verify_offer(request, expected):
    tools = [*request.get("tools", []), *(tool for frame in request["input"] for tool in frame.get("tools", []))]
    canonical = json.dumps(tools, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if sha256(canonical).hexdigest() != expected:
        raise ValueError("Complete stock tool offer differs from the frozen arm")


def verify_continuation_offer(request, schema, expected):
    frames = request["input"]
    inherits_offer = (request.get("previous_response_id") and frames
                      and not request.get("tools")
                      and all(frame.get("type") in ("function_call_output", "custom_tool_call_output")
                              and not frame.get("tools") for frame in frames))
    if inherits_offer:
        return "inherited"
    verify_offer(request, expected)
    observed = assess.first_request.inventory(request, available=schema is not None)
    if observed != schema:
        raise ValueError("Continuation changed the frozen tool offer")
    return "explicit"


def verify(plan, pins, decode):
    stage = Path(plan['stage'])
    directory = ReceiptDirectory(stage, plan['slot'])
    summary = assess.audit.inspect(directory, plan, {'model':pins['model'], 'reasoning':pins['effort']})
    required = ('launch_matches', 'source_export_verified', 'wrapper_scope_verified',
                'tool_inventory_verified', 'shell_scope_verified')
    if summary.get('trace') != 'verified payload hashes' or not all(summary.get(k) is True for k in required):
        raise ValueError('Native session scope or payload hashes differ')
    trace, requests, calls = assess.first_request.guidance.requests(stage)
    candidate = plan['frozen_arm']=='candidate'
    schema = pins['available_schema_sha256'] if candidate else None
    assess.first_request.verify(requests[0], plan['argv'][-1], pins['model'], pins['effort'], schema)
    offer = pins['full_offer_sha256'][plan['frozen_arm']]
    verify_offer(requests[0], offer)
    verify_response_chain(stage)
    for request in requests[1:]:
        verify_continuation_offer(request, schema, offer)
    outcomes = calls_for_attempt(stage, decode, assess)
    selected = [c['tool_name'] for c in calls if c.get('tool_namespace')=='mcp__astrograph']
    if (selected!=[row['tool'] for row in outcomes] or (selected and not candidate)
            or any(row['state']=='unobserved' for row in outcomes)):
        raise ValueError('Incomplete selected-tool evidence')
    spans = [span for row in outcomes for span in row['exact_spans']]
    events = assess.delivery.trace_events(trace, assess.audit)
    shell = assess.shell_spans(events, stage/'corpus')
    return dict(first_request=True, schema_sha256=schema, trace_sha256=assess.trial.sha(trace),
                question_sha256=assess.trial.digest(plan['argv'][-1].encode()),
                first_tool=summary['first_tool'], provider_usage=summary['provider_usage'],
                full_offer_sha256=offer, selected_tools=[dict(namespace=c.get('tool_namespace'),
                name=c.get('tool_name')) for c in calls],
                astrograph_calls={row['call_id']:row['tool'] for row in outcomes},
                calls=outcomes, exact_spans=spans, event_sha256=summary['event_sha256']), shell
