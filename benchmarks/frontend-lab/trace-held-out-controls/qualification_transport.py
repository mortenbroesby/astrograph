"""Authenticate the request tool offer, subsequent delivery, and shell overlap."""
from hashlib import sha256
import json
import sys
from pathlib import Path
import shared_inputs
sys.path.append(str(Path(__file__).resolve().parents[1] / "trace-exact-lines-diagnostic"))
import assess
from wording_transport import ReceiptDirectory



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


def request_digest(request):
    return sha256(json.dumps(request, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':')).encode()).hexdigest()


def verified_request_prefix(stage, schema, offer):
    """Keep valid requests before a broken continuation; never credit beyond it."""
    trace, requests, _ = assess.first_request.guidance.requests(stage)
    preceding, valid, errors, count = None, set(), [], 0
    for row in assess.audit.rows(trace):
        event = row['payload']
        try:
            if event['type'] == 'inference_started':
                request = assess.audit.event_payload(trace, event, 'request_payload', 'inference_request')
                count += 1
                if request.get('previous_response_id') is not None and request['previous_response_id'] != preceding:
                    raise ValueError('Continuation differs from the preceding authenticated response')
                verify_continuation_offer(request, schema, offer)
                if not errors:
                    valid.add(request_digest(request))
            elif event['type'] == 'inference_completed':
                response = assess.audit.event_payload(trace, event, 'response_payload', 'inference_response')
                if not response.get('response_id') or response['response_id'] != event['response_id']:
                    raise ValueError('Completed response identity differs from authenticated payload')
                preceding = response['response_id']
        except (ValueError, KeyError, TypeError) as error:
            errors.append(str(error))
    if count != len(requests):
        errors.append('Response chain does not cover every retained request')
    return valid, errors


def calls_for_attempt(stage, decode, assess, verified_requests=None):
    """Retain each observed call independently; invalid bytes supply no source."""
    trace, _, _ = assess.first_request.guidance.requests(stage)
    runtime, calls, receipts, invalid = {}, {}, {}, {}
    def invalidate(cid, message):
        invalid.setdefault(cid, []).append(message)
    for row in assess.audit.rows(trace):
        event = row['payload']
        kind = event['type']
        if kind == 'tool_call_started':
            invocation = assess.audit.event_payload(trace, event, 'invocation_payload', 'tool_invocation')
            if invocation.get('tool_namespace') != assess.delivery.ASTROGRAPH_NAMESPACE:
                continue
            key, cid = event.get('tool_call_id'), event.get('model_visible_call_id')
            if type(key) is not str:
                key = None
            if type(cid) is not str:
                cid = None
            if not key or not cid or key in runtime or cid in calls:
                # Ambiguous identities invalidate both sides, never overwrite a call.
                for affected in (cid, runtime.get(key)):
                    if affected:
                        invalidate(affected, 'Duplicate or missing tool-call identity')
                if not cid:
                    cid = f'invalid-missing-id-{len(calls)}'
                    invalidate(cid, 'Missing model-visible call identity')
            runtime[key] = cid
            calls.setdefault(cid, invocation)
            if invocation.get('tool_name') not in assess.delivery.ASTROGRAPH_FUNCTIONS:
                invalidate(cid, 'Unknown Astrograph function')
        elif kind == 'tool_call_ended' and event['tool_call_id'] in runtime:
            cid = runtime[event['tool_call_id']]
            try:
                result = assess.audit.event_payload(trace, event, 'result_payload', 'tool_result')
                item = result['response_item']
                if (cid in receipts or result['type'] != 'direct_response' or item['call_id'] != cid
                        or 'output' not in item or item['type'] != 'function_call_output' or event['status'] not in ('failed','completed')):
                    raise ValueError('Invalid terminal tool-call receipt')
                receipts[cid] = dict(state=event['status'], item=item, seen=False)
            except (ValueError, KeyError, TypeError) as error:
                invalidate(cid, str(error))
        elif kind == 'inference_started':
            request = assess.audit.event_payload(trace, event, 'request_payload', 'inference_request')
            if verified_requests is not None and request_digest(request) not in verified_requests:
                continue
            for item in request['input']:
                cid = item.get('call_id')
                if item.get('type') in ('function_call_output','custom_tool_call_output') and cid in calls:
                    receipt = receipts.get(cid)
                    if (receipt is None or item['type'] != 'function_call_output'
                            or item.get('output') != receipt['item']['output']):
                        invalidate(cid, 'Provider-visible output differs from the terminal receipt')
                    else:
                        receipt['seen'] = True
    reports = []
    for cid, invocation in calls.items():
        receipt = receipts.get(cid)
        report = dict(call_id=cid, tool=invocation.get('tool_name'), state='unobserved', exact_spans=[])
        if cid in invalid:
            report.update(state='invalid', errors=invalid[cid], error='; '.join(invalid[cid]))
        elif receipt is not None and receipt['seen']:
            report['state'] = receipt['state']
            output = receipt['item']['output']
            report['output_sha256'] = sha256(json.dumps(output, sort_keys=True, ensure_ascii=False,
                                                        separators=(',', ':')).encode()).hexdigest()
            if receipt['state'] == 'completed':
                try:
                    events = [('call', (cid, invocation)), ('request', {'input': [receipt['item']]})]
                    report['exact_spans'] = assess.delivery.attribute_events(
                        events, stage / 'corpus', decode, assess.trial.authenticate)['exact_spans']
                except Exception as error:
                    # Decoder plugins are a fallible boundary. No partially decoded call is credited.
                    report.update(state='undecodable', error=f'{type(error).__name__}: {error}')
            else:
                report['error'] = 'Tool failed; output retained in authenticated capture'
        else:
            report['error'] = 'No terminal output delivered in a subsequent provider request'
        reports.append(report)
    return reports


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
    valid_requests, errors = verified_request_prefix(stage, schema, offer)
    outcomes = calls_for_attempt(stage, decode, assess, valid_requests)
    selected = [c.get('tool_name') for c in calls if c.get('tool_namespace')=='mcp__astrograph']
    if (selected!=[row['tool'] for row in outcomes] or (selected and not candidate)
            or any(row['state'] in ('unobserved','invalid','undecodable') for row in outcomes)):
        errors.append('Incomplete or invalid selected-tool evidence')
    spans = [span for row in outcomes for span in row['exact_spans']]
    events = ((kind, value) for kind, value in assess.delivery.trace_events(trace, assess.audit)
              if kind != 'request' or request_digest(value) in valid_requests)
    shell = assess.shell_spans(events, stage/'corpus')
    return dict(first_request=True, protocol_verified=not errors, protocol_errors=errors, schema_sha256=schema, trace_sha256=assess.trial.sha(trace),
                question_sha256=assess.trial.digest(plan['argv'][-1].encode()),
                first_tool=summary['first_tool'], provider_usage=summary['provider_usage'],
                full_offer_sha256=offer, selected_tools=[dict(namespace=c.get('tool_namespace'),
                name=c.get('tool_name')) for c in calls],
                astrograph_calls={row['call_id']:row['tool'] for row in outcomes},
                calls=outcomes, exact_spans=spans, shell_delivered_lines=sorted(shell),
                event_sha256=summary['event_sha256']), shell
