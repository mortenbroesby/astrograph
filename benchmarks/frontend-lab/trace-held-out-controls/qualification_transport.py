"""Authenticate the request tool offer, subsequent delivery, and shell overlap."""
from hashlib import sha256
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape
import json
import re
import sys
from pathlib import Path
import shared_inputs
sys.path.append(str(Path(__file__).resolve().parents[1] / "trace-exact-lines-diagnostic"))
import assess



def capture_stage(plan, capture_copy=None):
    """Replay copied receipts while retaining the original immutable plan identity."""
    stage = Path(plan['stage'])
    if capture_copy is not None:
        stage = Path(capture_copy).resolve(strict=True) / stage.name
        if stage.is_symlink() or assess.trial.read(stage / 'plan.json') != plan:
            raise ValueError('Copied receipt differs from the frozen plan')
    return stage


def verify_offer(request, expected):
    tools = [*request.get("tools", []), *(tool for frame in request["input"] for tool in frame.get("tools", []))]
    canonical = json.dumps(tools, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if sha256(canonical).hexdigest() != expected:
        raise ValueError("Complete stock tool offer differs from the frozen arm")


# All eight predecessor first requests produced this digest before the held-out trial.
INITIAL_WRAPPER_SHA256 = 'd7295ca10311ffd3ff8742e66d91cd7d6c94ab22fef94d945e131b0a81c9f797'


def initial_wrapper_digest(request, plan, config):
    """Normalize only runtime fields of the pinned stock client's initial input."""
    entries = config['permission_profile']['file_system']['entries']
    rendered, denied = [], []
    for entry in entries:
        access, path = entry['access'], entry['path']
        attr = ' escalatable="false"' if access == 'deny' else ''
        if path['type'] == 'special':
            inner = '<special>:root</special>'
        else:
            name = path['path']
            inner = f'<path>{escape(name)}</path>'
            if access == 'deny':
                denied.append(f'- path `{name}`')
        rendered.append(f'<entry access="{access}"{attr}>{inner}</entry>')
    # scope_ok already checked this native configuration against the frozen plan.
    # Require the rendered scope (including sibling exclusions) in the actual frames.
    wrapper = json.loads(json.dumps(request))
    frames = wrapper['input']
    tools, _, developer, environment, question = frames
    del tools['tools']  # independently authenticated by verify_offer
    uuid = r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}'
    metadata = wrapper['client_metadata']
    turn, session = metadata['turn_id'], metadata['session_id']
    detail = json.loads(metadata['x-codex-turn-metadata'])
    metadata['x-codex-turn-metadata'] = detail
    for value, keys in (
            (turn, ('turn_id', 'root_turn_id')),
            (session, ('thread_id', 'session_id')),
            (metadata['x-codex-installation-id'], ('installation_id',)),
            (detail['context_window_id'], ('context_window_id',))):
        if not re.fullmatch(uuid, value):
            raise ValueError('Invalid initial wrapper identity')
        for key in keys:
            if detail.pop(key) != value:
                raise ValueError('Inconsistent initial wrapper identity')
    if (metadata['thread_id'] != session or metadata['root_turn_id'] != turn
            or wrapper.pop('prompt_cache_key') != session
            or metadata.pop('x-codex-window-id') != session + ':0'
            or detail.pop('window_id') != session + ':0'
            or type(detail.pop('turn_started_at_unix_ms')) is not int):
        raise ValueError('Inconsistent initial provider session')
    for key in ('thread_id', 'session_id', 'turn_id', 'root_turn_id', 'x-codex-installation-id'):
        del metadata[key]
    for index, frame in enumerate(frames):
        if not re.fullmatch(('at_' if frame is tools else 'msg_') + uuid, frame.pop('id')):
            raise ValueError('Invalid initial wrapper frame id')
        if index >= 2:
            meta = frame['internal_chat_message_metadata_passthrough']
            when = meta.pop('create_time')
            # Keep conversion in the range of ordinary positive Unix timestamps.
            if (meta.pop('turn_id') != turn or type(when) not in (float, int)
                    or not 0 < when < 2**32):
                raise ValueError('Invalid initial wrapper frame metadata')
            if frame is environment:
                date = datetime.fromtimestamp(when, ZoneInfo('Europe/Copenhagen')).date().isoformat()

    def normalize(part, actual, label):
        text = part['text']
        marker = '{' + label + '}'
        if marker in text or actual not in text:
            raise ValueError(f'Initial wrapper differs from frozen {label}')
        part['text'] = text.replace(actual, marker)

    normalize(developer['content'][0], plan['stage'], 'stage')
    normalize(developer['content'][1], '\n'.join(denied), 'denied paths')
    env = environment['content'][0]
    normalize(env, ''.join(rendered), 'filesystem entries')
    normalize(env, str(Path(plan['stage'])/'corpus'), 'corpus')
    normalize(env, date, 'date')
    normalize(question['content'][0], plan['argv'][-1], 'question')
    return sha256(json.dumps(wrapper, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode()).hexdigest()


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


def verify_output_frame(item, turn):
    # The wire adapter adds an output ID and timing metadata to native receipts.
    # Neither field can supply additional message content.
    if item.keys() - {'type', 'output', 'call_id', 'id', 'internal_chat_message_metadata_passthrough'}:
        raise ValueError('Unexpected continuation output fields')
    if 'id' in item and not re.fullmatch(r'fco_[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', item['id']):
        raise ValueError('Invalid continuation output ID')
    if 'internal_chat_message_metadata_passthrough' in item:
        metadata = item['internal_chat_message_metadata_passthrough']
        if (not isinstance(metadata, dict) or set(metadata) != {'turn_id', 'create_time'}
                or not turn or metadata['turn_id'] != turn or type(metadata['create_time']) not in (int, float)):
            raise ValueError('Invalid continuation output metadata')


ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, AssertionError)
PAYLOADS = {'request_payload': 'inference_request', 'response_payload': 'inference_response',
            'invocation_payload': 'tool_invocation', 'result_payload': 'tool_result',
            'event_payload': 'protocol_event'}


def bounded_rows(path, errors):
    """Stop at malformed bytes; never eagerly decode a later line."""
    with path.open('rb') as stream:
        for number, line in enumerate(stream, 1):
            try:
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError('Expected an event object')
                yield value
            except ERRORS as error:
                errors.append(f'{path.name}:{number}: {type(error).__name__}: {error}')
                break


def authenticated_prefix(stage, plan, pins, schema, offer):
    """Authenticate events once; a late fault closes source proof, not inventory.

    Reuse the native audit's scope, invocation and export predicates. The frozen
    first-request validator supplies the wrapper/question/model/inventory checks.
    Raw capture payloads carry no digest in the historical format; when a replay
    reference supplies one it is checked in addition to the native reader.
    """
    audit = assess.audit
    logical_stage = Path(plan['stage'])
    corpus = logical_stage / 'corpus'
    if (audit.load(stage/'plan.json') != plan or audit.load(stage/'launch.json')['plan'] != plan
            or not audit.export_matches(stage/'corpus', plan['source_pin'])):
        raise ValueError('Native launch or immutable source differs')
    traces = list((stage/'traces').rglob('trace.jsonl'))
    if len(traces) != 1:
        raise ValueError('Missing or ambiguous trace')
    trace = traces[0]
    errors, events, calls = [], [], []
    native_calls, native_ids = {}, set()
    shell_calls, shell_receipts, shell = {}, {}, set()
    awaiting_delivery = {}
    first, preceding, thread, configs = None, None, None, 0
    active_inference = None
    seen_inferences, seen_responses = set(), set()
    manifest = audit.load(trace.with_name('manifest.json'))
    rollout = manifest['rollout_id']
    if (type(manifest['schema_version']) is not int or manifest['schema_version'] != 1
            or not isinstance(rollout, str) or not rollout):
        raise ValueError('Invalid native rollout manifest')
    issued, pending, seen_call_ids = {}, [], set()

    def record_native_event(event):
        # Observe well-formed native selections and terminals in capture order,
        # independently of whether a provider request later authenticates delivery.
        runtime = event.get('tool_call_id')
        if not isinstance(runtime, str) or not runtime:
            raise ValueError('Invalid native runtime identity')
        if event['type'] == 'tool_call_started':
            cid = event.get('model_visible_call_id')
            call = event['invocation_payload']
            if (not isinstance(cid, str) or not cid or cid in native_ids or runtime in native_calls
                    or not isinstance(call.get('tool_name'), str)):
                raise ValueError('Invalid or duplicate native tool start')
            native_ids.add(cid)
            native_calls[runtime] = dict(tool_call_id=runtime, call_id=cid, namespace=call.get('tool_namespace'),
                                         name=call['tool_name'])
            calls.append(call)
            events.append(dict(payload=event))
        else:
            start = native_calls.get(runtime)
            if start is None or 'terminal_state' in start:
                raise ValueError('Native terminal without one open runtime start')
            # Consume a paired terminal exactly once, including a malformed receipt.
            # The selected-tool report preserves its invalid state without source.
            start['terminal_state'] = 'invalid'
            events.append(dict(payload=event))
            result = event['result_payload']
            item = result['response_item']
            if (result['type'] != 'direct_response' or event['status'] not in ('completed', 'failed')
                    or item['type'] != 'function_call_output' or item['call_id'] != start['call_id']
                    or 'output' not in item):
                raise ValueError('Invalid native terminal receipt')
            start['terminal_state'] = event['status']

    def accept_tool_event(event):
        kind = event['type']
        if kind == 'tool_call_started':
            call = event['invocation_payload']
            cid = event['model_visible_call_id']
            emitted = issued.pop(cid, None)
            if (emitted is None or call.get('tool_name') != emitted['name']
                    or call.get('tool_namespace') != emitted.get('namespace')
                    or call['payload']['type'] != 'function'
                    or call['payload']['arguments'] != emitted['arguments']):
                raise ValueError('Tool start differs from the issuing provider response')
            namespace = call.get('tool_namespace')
            allowed = {None, 'functions'} | ({'mcp__astrograph'} if schema else set())
            if (namespace not in allowed or call.get('tool_name') not in audit.EXPECTED_TOOLS.get(
                    None if namespace == 'functions' else namespace, set())):
                raise ValueError('Unexpected tool namespace or function')
            if call.get('tool_name') == 'exec_command':
                args = json.loads(call['payload']['arguments'])
                cid = event.get('model_visible_call_id')
                if not isinstance(args, dict) or not isinstance(args.get('cmd'), str):
                    raise ValueError('Invalid shell command')
                if not isinstance(cid, str) or not cid or cid in shell_calls:
                    raise ValueError('Invalid shell call identity')
                shell_calls[cid] = call
            if not audit.shell_scope(call, corpus):
                raise ValueError('Shell call differs from frozen scope')
            awaiting_delivery[cid] = None
        elif kind == 'tool_call_ended':
            cid = native_calls[event['tool_call_id']]['call_id']
            awaiting_delivery[cid] = event['result_payload']['response_item']
            if cid in shell_calls:
                shell_receipts[cid] = (event['status'], event['result_payload']['response_item']['output'])

    for seq, row in enumerate(bounded_rows(trace, errors), 1):
        event = row.get('payload', {})
        try:
            if (type(row.get('schema_version')) is not int or row['schema_version'] != 1
                    or type(row.get('seq')) is not int or row['seq'] != seq
                    or row.get('rollout_id') != rollout):
                raise ValueError('Invalid native trace schema, sequence or rollout identity')
            if row.get('thread_id'):
                if not isinstance(row['thread_id'], str):
                    raise ValueError('Invalid thread identity')
                if thread is not None and thread != row['thread_id']:
                    raise ValueError('Expected exactly one fresh thread')
                thread = row['thread_id']
            if not isinstance(event, dict):
                raise ValueError('Expected a trace payload object')
            event = dict(event)
        except ERRORS as error:
            if first is None:
                raise ValueError(f'Initial session proof failed: {error}') from error
            errors.append(f'Invalid native envelope: {type(error).__name__}: {error}')
            break
        try:
            for field, kind in PAYLOADS.items():
                if field in event:
                    ref = event[field]
                    value = audit.event_payload(trace, event, field, kind)
                    if 'sha256' in ref and audit.digest((trace.parent/ref['path']).read_bytes()) != ref['sha256']:
                        raise ValueError('Payload digest differs')
                    if not isinstance(value, dict):
                        raise ValueError('Expected a captured payload object')
                    event[field] = value
            kind = event['type']
            if first is None and kind in ('tool_call_started', 'tool_call_ended'):
                raise ValueError('Tool event precedes the initial provider request')
            if kind in ('tool_call_started', 'tool_call_ended'):
                record_native_event(event)
                if errors:
                    continue
                # Streamed calls may start and finish before their inference completes.
                if active_inference is not None:
                    pending.append(event)
                else:
                    accept_tool_event(event)
                continue
            elif errors:
                continue
            elif event.get('event_type') == 'session_configured':
                configs += 1
                config = event['event_payload']
                if configs != 1 or not audit.scope_ok(event['event_payload'], corpus, plan, logical_stage):
                    raise ValueError('Session differs from frozen scope')
            elif kind == 'inference_started':
                identity = event.get('inference_call_id')
                if active_inference is not None or not isinstance(identity, str) or not identity or identity in seen_inferences:
                    raise ValueError('Missing, duplicate or overlapping inference')
                if issued:
                    raise ValueError('Provider-emitted tool call has no native start')
                active_inference = identity
                seen_inferences.add(identity)
                request = event['request_payload']
                if (not isinstance(request.get('input'), list)
                        or any(not isinstance(item, dict) for item in request['input'])):
                    raise ValueError('Invalid provider request input')
                if any(item.get('type') in ('function_call_output', 'custom_tool_call_output')
                       and not isinstance(item.get('call_id'), str) for item in request['input']):
                    raise ValueError('Invalid provider output identity')
                initial = first is None
                if initial:
                    if any(item.get('type') in ('function_call_output', 'custom_tool_call_output')
                           for item in request['input']):
                        raise ValueError('Initial provider request contains tool output')
                    if configs != 1 or not thread:
                        raise ValueError('Missing initial scope or thread')
                    assess.first_request.verify(request, plan['argv'][-1], pins['model'], pins['effort'], schema)
                    if initial_wrapper_digest(request, plan, config) != INITIAL_WRAPPER_SHA256:
                        raise ValueError('First wrapper differs from frozen scope')
                    verify_offer(request, offer)
                    first = request
                if request['model'] != pins['model'] or request['reasoning']['effort'] != pins['effort']:
                    raise ValueError('Continuation differs from frozen model or effort')
                if not initial and (not preceding or request.get('previous_response_id') != preceding):
                    raise ValueError('Continuation differs from preceding authenticated response')
                verify_continuation_offer(request, schema, offer)
                preceding = None
                if not initial:
                    # Only the response link, wire metadata and separately authenticated
                    # input / tool offer vary between requests in this captured protocol.
                    varying = {'input', 'tools', 'client_metadata', 'previous_response_id', 'type'}
                    if (request.get('type') != 'response.create' or
                            {k: v for k, v in request.items() if k not in varying}
                            != {k: v for k, v in first.items() if k not in varying}):
                        raise ValueError('Continuation changed the initial request settings')
                    linked = []
                    if not request['input']:
                        raise ValueError('Continuation has no tool output')
                    for item in request['input']:
                        if item.get('type') != 'function_call_output':
                            raise ValueError('Unexpected continuation input frame')
                        cid = item['call_id']
                        terminal = awaiting_delivery.pop(cid, None)
                        if (terminal is None or 'output' not in item or item['output'] != terminal['output']):
                            label = 'Shell' if cid in shell_calls else 'Tool'
                            raise ValueError(f'{label} provider output differs from terminal receipt')
                        verify_output_frame(item, event.get('codex_turn_id'))
                        if cid in shell_calls:
                            output = item.get('output')
                            if not isinstance(output, str) and not (
                                isinstance(output, list) and all(isinstance(part, dict)
                                    and part.get('type') == 'input_text' and isinstance(part.get('text'), str)
                                    for part in output)
                            ):
                                raise ValueError('Invalid shell output content')
                            if shell_receipts[cid][0] == 'completed':
                                linked.append(('call', (cid, shell_calls[cid])))
                    if awaiting_delivery:
                        raise ValueError('Continuation omitted an issued tool result')
                    if linked:
                        linked.append(('request', request))
                        shell.update(assess.shell_spans(linked, stage/'corpus'))
            elif kind == 'inference_completed':
                response = event['response_payload']
                if not response.get('response_id') or response['response_id'] != event['response_id']:
                    raise ValueError('Completed response identity differs from authenticated payload')
                if active_inference is None or event.get('inference_call_id') != active_inference:
                    raise ValueError('Completion does not match the active inference')
                if not isinstance(response['response_id'], str) or response['response_id'] in seen_responses:
                    raise ValueError('Duplicate or malformed completed response identity')
                active_inference = None
                seen_responses.add(response['response_id'])
                preceding = response['response_id']
                output = response['output_items']
                if not isinstance(output, list):
                    raise ValueError('Invalid provider response output items')
                for item in output:
                    if item['type'] == 'function_call':
                        cid = item['call_id']
                        if not isinstance(cid, str) or not cid or cid in seen_call_ids:
                            raise ValueError('Invalid or duplicate provider tool-call identity')
                        seen_call_ids.add(cid)
                        issued[cid] = item
                for tool_event in pending:
                    accept_tool_event(tool_event)
                pending.clear()
            events.append(dict(payload=event))
        except ERRORS as error:
            if first is None:
                raise ValueError(f'Initial session proof failed: {error}') from error
            label = event.get('type', 'unknown') if isinstance(event, dict) else 'malformed payload'
            errors.append(f'{label}: {type(error).__name__}: {error}')
            # Only native inventory is observed from here. No subsequent request
            # reaches delivery decoding or contributes shell source lines.
    if issued:
        errors.append('Provider-emitted tool call has no native start')
    if shell_calls.keys() - shell_receipts.keys():
        errors.append('Missing shell terminal receipt')
    if active_inference is not None:
        errors.append('Missing inference completion')
    if first is None:
        raise ValueError('No verified first request')
    return trace, events, calls, errors, shell, list(native_calls.values())


def calls_for_attempt(stage, decode, assess, events=None):
    """Retain each observed call independently; invalid bytes supply no source."""
    if events is None:
        trace, _, _ = assess.first_request.guidance.requests(stage)
        events = assess.audit.rows(trace)
        payload = lambda event, field, kind: assess.audit.event_payload(trace, event, field, kind)
    else:
        payload = lambda event, field, kind: event[field]
    runtime, calls, receipts, invalid = {}, {}, {}, {}
    def invalidate(cid, message):
        invalid.setdefault(cid, []).append(message)
    for row in events:
        event = row['payload']
        kind = event['type']
        if kind == 'tool_call_started':
            invocation = payload(event, 'invocation_payload', 'tool_invocation')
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
        elif kind == 'tool_call_ended' and event.get('tool_call_id') in runtime:
            cid = runtime[event['tool_call_id']]
            try:
                result = payload(event, 'result_payload', 'tool_result')
                item = result['response_item']
                if (cid in receipts or result['type'] != 'direct_response' or item['call_id'] != cid
                        or 'output' not in item or item['type'] != 'function_call_output' or event['status'] not in ('failed','completed')):
                    raise ValueError('Invalid terminal tool-call receipt')
                receipts[cid] = dict(state=event['status'], item=item, seen=False)
            except (ValueError, KeyError, TypeError) as error:
                invalidate(cid, str(error))
        elif kind == 'inference_started':
            request = payload(event, 'request_payload', 'inference_request')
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
            if receipt is not None:
                report['terminal_state'] = receipt['state']
            report['error'] = 'No terminal output delivered in a subsequent provider request'
        reports.append(report)
    return reports


def verify(plan, pins, decode, capture_copy=None):
    stage = capture_stage(plan, capture_copy)
    candidate = plan['frozen_arm']=='candidate'
    schema = pins['available_schema_sha256'] if candidate else None
    offer = pins['full_offer_sha256'][plan['frozen_arm']]
    trace, events, calls, errors, shell, inventory = authenticated_prefix(stage, plan, pins, schema, offer)
    outcomes = calls_for_attempt(stage, decode, assess, events=events)
    if any(row['state'] in ('unobserved','invalid','undecodable') for row in outcomes):
        errors.append('Incomplete or invalid selected-tool evidence')
    spans = [span for row in outcomes for span in row['exact_spans']]
    # Client terminal/usage receipts are independent of later provider delivery.
    retained = list(bounded_rows(stage/'events', errors))
    usage = next((row.get('usage') for row in retained if row.get('type')=='turn.completed'), None)
    return dict(first_request=True, protocol_verified=not errors, protocol_errors=errors, schema_sha256=schema,
                trace_sha256=assess.trial.sha(trace),
                question_sha256=assess.trial.digest(plan['argv'][-1].encode()),
                first_tool=calls[0].get('tool_name') if calls else None, provider_usage=usage,
                full_offer_sha256=offer, selected_tools=[dict(namespace=c.get('tool_namespace'),
                name=c.get('tool_name')) for c in calls],
                astrograph_calls={row['call_id']:row['tool'] for row in outcomes},
                calls=outcomes, exact_spans=spans, shell_delivered_lines=sorted(shell),
                event_sha256=assess.trial.sha(stage/'events'),
                **({'native_inventory': inventory} if errors else {})), shell
