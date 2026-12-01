"""Replay the frozen assessor with the inherited-shell inventory correction."""
from pathlib import Path
from unittest.mock import patch

import assess
import first_request

_frozen_inventory = first_request.inventory
_frozen_transport = assess.observe_transport


def continuation_inventory(request, available):
    frames = request["input"]
    if (not available and request.get("previous_response_id") and frames and not request.get("tools")
            and all(item.get("type") in ("function_call_output", "custom_tool_call_output")
                    and not item.get("tools") for item in frames)):
        return None
    return _frozen_inventory(request, available)


def verify_response_chain(stage):
    """An inherited inventory must come from an earlier response in this trace."""
    trace, requests, _ = first_request.guidance.requests(stage)
    audit = first_request.guidance.audit
    preceding = None
    count = 0
    for row in audit.rows(trace):
        event = row["payload"]
        if event["type"] == "inference_started":
            request = audit.event_payload(trace, event, "request_payload", "inference_request")
            prior = request.get("previous_response_id")
            if prior is not None and prior != preceding:
                raise ValueError("Continuation differs from the preceding authenticated response")
            count += 1
        elif event["type"] == "inference_completed":
            response = audit.event_payload(trace, event, "response_payload", "inference_response")
            if not response.get("response_id") or response["response_id"] != event["response_id"]:
                raise ValueError("Completed response identity differs from authenticated payload")
            preceding = response["response_id"]
    if count != len(requests):
        raise ValueError("Response chain does not cover every retained request")


def corrected_transport(private, plan, settings, unpack):
    if plan["arm"] != "shell":
        return _frozen_transport(private, plan, settings, unpack)
    verify_response_chain(Path(plan["stage"]))
    with patch.object(first_request, "inventory", continuation_inventory):
        return _frozen_transport(private, plan, settings, unpack)


if __name__ == "__main__":
    with patch.object(assess, "observe_transport", corrected_transport):
        assess.main()
