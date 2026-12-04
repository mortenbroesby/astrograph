"""Attribute source only to a model-selected continuation in the frozen capture."""
import json
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
# Both the prospective launcher and a predecessor helper are named qualification.
# Load the historical module with its original import paths, then restore callers.
saved_paths = sys.path.copy()
launcher = sys.modules.pop('qualification', None)
try:
    sys.path[:] = [str(HERE.parent / 'trace-held-out-controls'),
                   *(p for p in saved_paths if Path(p or '.').resolve() != HERE)]
    import qualification_transport as historical
finally:
    sys.path[:] = saved_paths
    if launcher is None:
        sys.modules.pop('qualification', None)
    else:
        sys.modules['qualification'] = launcher

NAMESPACE = historical.assess.delivery.ASTROGRAPH_NAMESPACE


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def result_parts(output):
    """Use only the delivered response text; ignore stock timing-only parts."""
    if isinstance(output, list):
        for part in output:
            if part.get('type') == 'input_text':
                yield from result_parts(part['text'])
        return
    if output.startswith('Wall time: ') and output.endswith('\nOutput:'):
        return
    yield json.loads(output.split('Output:\n', 1)[-1])


def action_key(name, arguments):
    if name not in historical.assess.delivery.ASTROGRAPH_FUNCTIONS or not isinstance(arguments, dict):
        raise ValueError('Malformed Astrograph continuation')
    return name, canonical(arguments)


def continuation_evidence(events, reports, root):
    """Requests expose suggestions; only later provider-issued functions can select one."""
    results = {r['call_id']: r for r in reports}
    suggestions, chosen, delivered = {}, {}, set()
    eligible, links = [], []
    for row in events:
        event = row['payload']
        if event['type'] == 'inference_completed':
            for item in event['response_payload']['output_items']:
                if item['type'] != 'function_call' or item.get('namespace') != NAMESPACE:
                    continue
                args = json.loads(item['arguments'])
                key = action_key(item['name'], args)
                if key in suggestions:
                    chosen[item['call_id']] = suggestions[key]
                if item['call_id'] in results:
                    results[item['call_id']]['arguments'] = args
        elif event['type'] == 'inference_started':
            for item in event['request_payload']['input']:
                if item['type'] != 'function_call_output':
                    continue
                cid = item['call_id']
                delivered.add(cid)
                report = results.get(cid)
                if not report or report['state'] != 'completed':
                    continue
                # calls_for_attempt already authenticated the native pair and
                # identical provider payload, including ordinary hits/endpoints.
                more, offered = [], []
                for result in result_parts(item['output']):
                    if not isinstance(result, dict):
                        continue
                    endpoints = []
                    if report['tool'] == 'follow_import' and result.get('status') == 'resolved' and 'use_site' in result:
                        endpoints.append(result['use_site'])
                    if report['tool'] == 'search_code':
                        for action in result.get('continuations', []):
                            call = action['call']
                            offered.append(action_key(call['name'], call['arguments']))
                            endpoints.extend(action[k] for k in ('local_binding', 'source_use') if k in action)
                    for ep in endpoints:
                        digest = historical.assess.trial.authenticate(ep, root)
                        more.append({k: ep[k] for k in ('path', 'start_byte', 'end_byte', 'start_line', 'end_line')}
                                    | dict(call_id=cid, tool=report['tool'], span_sha256=digest,
                                           response_sha256=report['output_sha256']))
                report['exact_spans'].extend(more)
                for key in offered:
                    suggestions[key] = dict(suggesting_call_id=cid, suggesting_output_sha256=report['output_sha256'],
                                            suggestion_request=event['inference_call_id'])
                if cid in chosen:
                    links.append(dict(call_id=cid, delivered_inference=event['inference_call_id'], **chosen[cid]))
                    eligible.extend(report['exact_spans'])
    return links, eligible, delivered


def assess_plan(plan, freeze, decode):
    """Return JSON-safe evidence for one slot, including observed failures."""
    if freeze != json.loads((HERE / 'qualification-freeze.json').read_bytes()):
        raise ValueError('Supplied freeze differs from the committed protocol')
    root = Path(plan['stage'])
    rows = [r for r in freeze['slots'] if r['slot'] == plan['slot']]
    if (len(rows) != 1 or sha256((root / 'plan.json').read_bytes()).hexdigest() != rows[0]['plan_sha256']
            or json.loads((root / 'plan.json').read_bytes()) != plan):
        raise ValueError('Launch plan differs from frozen slot')
    errors = []
    summary = dict(first_request=False, first_tool=None, calls=[], selected_tools=[], continuation_links=[],
                   eligible_spans=[], shell_delivered_lines=[], provider_usage=None, protocol_errors=errors)
    try:
        schema = freeze['schema_and_offer']['available_schema_sha256']
        offer = freeze['schema_and_offer']['full_offer_sha256']
        trace, events, calls, faults, shell, inventory = historical.authenticated_prefix(root, plan, freeze, schema, offer)
        errors.extend(faults)
        summary.update(first_request=True, schema_sha256=schema, full_offer_sha256=offer,
                       trace_sha256=historical.assess.trial.sha(trace), native_inventory=inventory,
                       first_tool=calls[0]['tool_name'] if calls else None, shell_delivered_lines=sorted(shell),
                       selected_tools=[dict(namespace=c.get('tool_namespace'), name=c['tool_name']) for c in calls])
        reports = historical.calls_for_attempt(root, decode, historical.assess, events=events)
        summary['calls'] = reports
        if any(r['state'] in ('invalid', 'unobserved', 'undecodable') for r in reports):
            errors.append('Incomplete or invalid selected-tool evidence')
        links, spans, delivered = continuation_evidence(events, reports, root / 'corpus')
        summary.update(continuation_links=links, eligible_spans=spans)
        for call in inventory:
            if call.get('terminal_state') not in ('failed', 'completed'):
                errors.append('Missing valid terminal receipt for ' + call['call_id'])
            elif call['call_id'] not in delivered:
                errors.append('Missing subsequent provider delivery for ' + call['call_id'])
    except historical.ERRORS as exc:
        errors.append(f'{type(exc).__name__}: {exc}')
    terminal = root / 'terminal.json'
    summary['terminal_state'] = 'reserved-without-terminal' if (root / 'launch.json').exists() else 'not-launched'
    summary['final_present'] = (root / 'answer').is_file() and (root / 'answer').stat().st_size > 0
    if terminal.is_file():
        try:
            summary['terminal_state'] = json.loads(terminal.read_bytes())['state']
        except historical.ERRORS as exc:
            errors.append(f'Invalid session terminal receipt: {exc}')
    if (root / 'events').is_file():
        for event in historical.bounded_rows(root / 'events', errors):
            if event.get('type') == 'turn.completed':
                summary['provider_usage'] = event.get('usage')
    summary['protocol_verified'] = summary['first_request'] and not errors
    return summary
