"""Verify actual Codex provider trace and accounting without launching a client."""
import hashlib
import shlex

import stock
from compare import digest, fingerprints, parse, require
from plan import BUDGET, ANSWER_BYTES
import native_trial


def event_payload(bundle, event, field, kind):
    return stock.checked_payload(bundle, event[field], kind)


def find_events(events, kind):
    return [event for event in events if event['type'] == kind]


def first_request(bundle, events, slot, started_ms, ended_ms):
    first, *_ = find_events(events, 'inference_started')
    request = event_payload(bundle, first, 'request_payload', 'inference_request')
    record = slot['descriptor']
    expected = slot['preflight']
    require(request['model'] == first['model'] == stock.MODEL and request['reasoning']['effort'] == 'low'
            and fingerprints(request, started_ms, ended_ms, record['home']) == expected['request'],
            'live first request parity')

    def protocol(name):
        return [event_payload(bundle, event, 'event_payload', 'protocol_event')
                for event in events if event.get('event_type') == name]

    config, = protocol('session_configured')
    turn, = protocol('turn_started')
    session = request['prompt_cache_key']
    turn_id = request['client_metadata']['turn_id']
    require(config.get('thread_id') == config.get('session_id') == first['thread_id'] == session
            and first['codex_turn_id'] == turn.get('turn_id') == turn.get('root_turn_id') == turn_id
            and config['model'] == stock.MODEL and config['model_provider_id'] == 'openai'
            and first['provider_name'] == 'OpenAI', 'live provider or session identity')
    require(type(turn.get('model_context_window')) is int
            and turn['model_context_window'] == BUDGET['effective_context']
            and not any('Defaulting to fallback metadata' in item.get('message', '')
                        for item in protocol('warning')), 'live effective model context')
    # Only the approved local transport to existing provider transport change
    # is allowed in the configured native session.
    normalized = {key: value for key, value in config.items() if key not in ('thread_id', 'session_id')}
    normalized['model_provider_id'] = stock.PROVIDER
    require(digest(normalized) == expected['permissions_sha256'], 'live permission parity')
    return {'request_sha256': digest(request), 'session_sha256': digest(session),
            'offer': expected['request'], 'context_window': BUDGET['effective_context']}


def json_text_value(item):
    if not isinstance(item, dict):
        return None
    text = item.get('text')
    if not isinstance(text, str):
        return None
    try:
        return parse(text)
    except ValueError:
        return text


def exact_delivery(value, candidates):
    observed = digest(value)
    if any(digest(candidate) == observed for candidate in candidates):
        return 'exact-native-value'
    if any(isinstance(candidate, dict) and 'value' in candidate and digest(candidate['value']) == observed
           for candidate in candidates):
        return 'wrapped-native-value'
    if isinstance(value, dict):
        text = [part.get('text') for part in value.get('content', [])
                if isinstance(part, dict) and isinstance(part.get('text'), str)]
        if isinstance(value.get('output'), str):
            text.append(value['output'])
        if any(part and part in candidates for part in text):
            return 'projected-native-text'
    return None


def cli_command(invocation):
    if invocation['tool_name'] != 'exec_command':
        return False
    arguments = invocation.get('payload', {}).get('arguments')
    if not isinstance(arguments, str):
        return False
    try:
        parsed = parse(arguments)
        if not isinstance(parsed, dict) or not isinstance(parsed.get('cmd'), str):
            return False
        command = parsed['cmd']
        tokens = shlex.split(command)
    except (ValueError, KeyError, TypeError):
        return False
    return bool(tokens and tokens[0].rsplit('/', 1)[-1] == 'astrograph')


def shell_lookup(invocation):
    if invocation['tool_name'] != 'exec_command':
        return False
    arguments = invocation.get('payload', {}).get('arguments')
    if not isinstance(arguments, str):
        return False
    try:
        parsed = parse(arguments)
        if not isinstance(parsed, dict) or not isinstance(parsed.get('cmd'), str):
            return False
        words = shlex.split(parsed['cmd'])
    except ValueError:
        return False
    return bool(words and (words[0].rsplit('/', 1)[-1] in ('rg', 'grep', 'cat', 'head', 'tail')
                           or words[:2] in (['sed', '-n'], ['git', 'show'])))


def budget_override(invocation):
    arguments = invocation.get('payload', {}).get('arguments')
    if not isinstance(arguments, str):
        return None
    parsed = parse(arguments)
    if not isinstance(parsed, dict):
        return None
    fields = ('max_output_tokens', 'max_result_bytes', 'max_tokens', 'max_output_bytes', 'max_bytes')
    caps = {key: parsed[key] for key in fields if type(parsed.get(key)) is int}
    if invocation.get('tool_name') == 'exec' and isinstance(parsed.get('input'), str):
        header, _, _ = parsed['input'].partition('\n')
        if header.startswith('// @exec:'):
            settings = parse(header.removeprefix('// @exec:').strip())
            if isinstance(settings, dict) and type(settings.get('max_output_tokens')) is int:
                caps['max_output_tokens'] = settings['max_output_tokens']
    return caps or None


def deliveries(bundle, events):
    """Distinguish native tool execution from output actually present in a later request."""
    requests, emitted, active = [], {}, None
    invocations, results, delivered = {}, {}, {}
    host_delivered = {}
    provider_error = False
    for index, event in enumerate(events):
        kind = event['type']
        if kind == 'inference_started':
            request = event_payload(bundle, event, 'request_payload', 'inference_request')
            active = event['inference_call_id']
            require(isinstance(active, str) and active and all(item['id'] != active for item in requests),
                    'live request identity')
            requests.append({'id': active, 'sha256': digest(request)})
            for item in request['input']:
                if item.get('type') not in ('function_call_output', 'custom_tool_call_output'):
                    continue
                call = item['call_id']
                require(call in emitted, 'output without a provider tool call')
                identity = digest(item)
                require(call not in delivered or delivered[call] == identity, 'tool delivery changed')
                if call not in delivered:
                    delivered[call] = identity
                    contents = item['output']
                    if isinstance(contents, str):
                        contents = [{'text': contents}]
                    require(isinstance(contents, list), 'delivered tool output shape')
                    candidates = [json_text_value(part) for part in contents]
                    for native_id, observed in results.items():
                        if not emitted[call]['at'] < observed['at'] < index:
                            continue
                        proof = exact_delivery(observed['value'], candidates)
                        response = observed['response_item']
                        if response is not None and response['call_id'] == call and digest(response) == identity:
                            proof = 'exact-response-item'
                        if proof and native_id not in host_delivered:
                            host_delivered[native_id] = proof
        elif kind == 'inference_completed':
            require(event['inference_call_id'] == active and active is not None, 'inference completion identity')
            payload = event_payload(bundle, event, 'response_payload', 'inference_response')
            for item in payload['output_items']:
                if item.get('type') in ('function_call', 'custom_tool_call'):
                    call = item['call_id']
                    require(call not in emitted, 'duplicate provider tool call')
                    argument = item.get('arguments')
                    code = item.get('input')
                    if isinstance(code, str):
                        import json
                        argument = json.dumps({'input': code})
                    emitted[call] = {'namespace': item.get('namespace'), 'name': item['name'], 'at': index,
                                     'budget_override': budget_override({'tool_name': item['name'],
                                                                         'payload': {'arguments': argument}})}
            active = None
        elif kind == 'inference_failed':
            require(event['inference_call_id'] == active and active is not None, 'inference failure identity')
            provider_error = True
            active = None
        elif kind == 'tool_call_started':
            identity = event['tool_call_id']
            require(identity not in invocations, 'duplicate native tool invocation')
            inv = event_payload(bundle, event, 'invocation_payload', 'tool_invocation')
            invocations[identity] = {'name': inv['tool_name'], 'namespace': inv['tool_namespace'],
                                     'invocation_sha256': digest(inv), 'astrograph_cli_command': cli_command(inv),
                                     'shell_lookup_command': shell_lookup(inv),
                                     'budget_override': budget_override(inv)}
        elif kind == 'tool_call_ended':
            identity = event['tool_call_id']
            require(identity in invocations and identity not in results, 'invalid native tool result')
            result = event_payload(bundle, event, 'result_payload', 'tool_result')
            response = result.get('response_item')
            value = result.get('value', response.get('output') if isinstance(response, dict) else None)
            results[identity] = {'at': index, 'value': value, 'response_item': response,
                                 'result_sha256': digest(result)}
    tools = []
    for identity, inv in invocations.items():
        result = results.get(identity)
        value = result['value'] if result else None
        failed = (value.get('isError') is True or (type(value.get('exit_code')) is int and value['exit_code'] != 0)
                  if isinstance(value, dict) else None)
        tools.append(inv | {'failed': failed, 'result_sha256': result['result_sha256'] if result else None,
                            'delivery_evidence': host_delivered.get(identity)})
    provider_calls = [{key: value for key, value in call.items() if key != 'at'} |
                      {'delivered_output_sha256': delivered.get(identity)} for identity, call in emitted.items()]
    return {'requests': requests, 'native_tools': tools, 'provider_calls': provider_calls,
            'provider_error': provider_error}


def trace_record(trace_path, slot, started_ms, ended_ms):
    require(not trace_path.is_symlink() and not trace_path.parent.is_symlink(), 'private native trace path')
    events = [parse(line)['payload'] for line in trace_path.read_bytes().splitlines()]
    first = first_request(trace_path.parent, events, slot, started_ms, ended_ms)
    return first | deliveries(trace_path.parent, events) | {'trace_sha256': stock.file_digest(trace_path)}


def usage(events_path, process_status):
    observations = []
    complete, final, seen_thread = True, False, False
    for line in events_path.read_bytes().splitlines():
        try:
            event = parse(line)
            kind = event['type']
            if kind == 'thread.started':
                complete = complete and not seen_thread
                seen_thread = True
            if kind in ('turn.started', 'turn.failed', 'thread.started', 'error',
                        'item.started', 'item.completed', 'item.updated'):
                final = False
            if kind in ('turn.failed', 'error'):
                complete = False
            if kind == 'turn.completed':
                observed = event.get('usage')
                observations.append({key: native_trial.counter(value) for key, value in observed.items()
                                     if key in native_trial.USAGE_FIELDS} if isinstance(observed, dict) else {})
                final = True
        except (ValueError, KeyError, TypeError):
            complete = False
    tracked = {'client': 'codex', 'version': stock.VERSION, 'process_status': process_status,
               'event_stream_complete': complete, 'final_usage_observed': final, 'usage_observations': observations}
    return {'observed': observations, 'normalized': native_trial.normalized_tokens(tracked), 'money': None}


def answer_record(answer):
    raw = answer.encode('utf-8') if isinstance(answer, str) else answer
    utf8 = None
    if raw is not None:
        try:
            raw.decode('utf-8')
            utf8 = True
        except UnicodeDecodeError:
            utf8 = False
    return {'bytes': len(raw) if raw is not None else None,
            'within_cap': len(raw) <= ANSWER_BYTES if raw is not None else None,
            'utf8': utf8,
            'sha256': hashlib.sha256(raw).hexdigest() if raw is not None else None}
