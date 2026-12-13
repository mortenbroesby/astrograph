"""Recompute the bounded offer receipts from retained wire and native trace bytes."""
import json
from pathlib import Path
import re
import time

import controls
import stock
from compare import TURN_METADATA, digest, fingerprints, parse, require
from host_capture import (CALL_ID, DIAGNOSTIC, NAMES, SHARED_COUNT, VERSION, Plan,
                          check_catalog, probe_calls, response_item, scripted_probe, write_json)


def read(path):
    require(not path.is_symlink() and path.is_file(), 'private evidence file')
    return parse(path.read_bytes())


def trace_checks(bundle, wire, capture):
    require(not bundle.is_symlink(), 'native trace directory')
    log = bundle / 'trace.jsonl'
    require(not log.is_symlink(), 'native trace log')
    events = [parse(line)['payload'] for line in log.read_bytes().splitlines()]

    def native(event, field, kind):
        return stock.checked_payload(bundle, event[field], kind)

    def protocol(name):
        return [native(event, 'event_payload', 'protocol_event')
                for event in events if event.get('event_type') == name]

    started = [event for event in events if event['type'] == 'inference_started']
    completed, = [event for event in events if event['type'] == 'inference_completed']
    failed, = [event for event in events if event['type'] == 'inference_failed']
    ids = capture['request_ids']
    require(len(ids) == len(set(ids)) == 2 and ids == [event['inference_call_id'] for event in started]
            and completed['inference_call_id'] == ids[0] and failed['inference_call_id'] == ids[1],
            'loopback trace chronology')
    for event, request in zip(started, wire, strict=True):
        require(digest(native(event, 'request_payload', 'inference_request')) == digest(request),
                'native request and wire mismatch')
    scripted, = native(completed, 'response_payload', 'inference_response')['output_items']
    expected_item = response_item(capture['script'])
    require(digest(scripted) == digest(expected_item), 'native scripted response mismatch')

    config, = protocol('session_configured')
    turn, = protocol('turn_started')
    session = wire[0]['prompt_cache_key']
    turn_id = wire[0]['client_metadata']['turn_id']
    require(config.get('thread_id') == config.get('session_id') == session
            and all(request['prompt_cache_key'] == session and request['client_metadata']['turn_id'] == turn_id
                    for request in wire)
            and all(event['thread_id'] == session and event['codex_turn_id'] == turn_id
                    and event['model'] == stock.MODEL and event['provider_name'] == 'Localtest' for event in started)
            and turn.get('turn_id') == turn.get('root_turn_id') == turn_id
            and config.get('model') == stock.MODEL and config.get('model_provider_id') == stock.PROVIDER
            and config.get('reasoning_effort') == 'low', 'native runtime')
    context = turn.get('model_context_window')
    require(type(context) is int and context == 475000
            and not any('Defaulting to fallback metadata' in item.get('message', '')
                        for item in protocol('warning')), 'effective model catalog')
    scope = config['permission_profile']
    entries = scope['file_system']['entries']
    grants = {entry['path']['path']: entry['access'] for entry in entries if entry['path']['type'] == 'path'}
    require(config['cwd'] == capture['workspace'] and config['approval_policy'] == 'never'
            and config['active_permission_profile']['id'] == 'trial'
            and scope['type'] == 'managed' and scope['network'] == 'restricted'
            and scope['file_system']['type'] == 'restricted' and grants.get(capture['workspace']) == 'write'
            and all(grants.get(path) == 'deny' for path in capture['denied']), 'effective permission profile')

    invocations = {}
    outputs = {}
    order = []
    start_index, end_index = events.index(completed), events.index(started[1])
    cells = set()
    runtime_ids = set()
    for index, event in enumerate(events):
        key = event.get('tool_call_id')
        if event['type'] == 'tool_call_started':
            invocation = native(event, 'invocation_payload', 'tool_invocation')
            requester = event['requester']
            runtime = event['code_mode_runtime_tool_id']
            require(start_index < index < end_index and key and key not in invocations
                    and requester['type'] == 'code_cell' and requester['runtime_cell_id']
                    and runtime and runtime not in runtime_ids and event.get('model_visible_call_id') is None,
                    'native tool identity')
            cells.add(requester['runtime_cell_id'])
            runtime_ids.add(runtime)
            invocations[key] = (invocation['tool_namespace'], invocation['tool_name'],
                                parse(invocation['payload']['arguments']))
            order.append(key)
        elif event['type'] == 'tool_call_ended':
            result = native(event, 'result_payload', 'tool_result')
            require(start_index < index < end_index and key in invocations and key not in outputs
                    and result['type'] == 'code_mode_response',
                    'native tool result')
            outputs[key] = result['value']
    expected_calls = [(namespace, name, args) for _, (namespace, name, args) in capture['calls']]
    require(len(cells) == 1 and [invocations[key] for key in order] == expected_calls
            and list(outputs) == order,
            'native tool call arguments or order')

    first, second = wire
    require(digest(first['input'] + [expected_item]) == digest(second['input'][:-1]),
            'follow-up request input prefix or call')
    require(digest({k: v for k, v in first.items() if k not in ('input', 'client_metadata')})
            == digest({k: v for k, v in second.items() if k not in ('input', 'client_metadata')}),
            'follow-up request envelope')
    before_metadata, after_metadata = (dict(request['client_metadata']) for request in wire)
    before_turn, after_turn = (parse(metadata.pop(TURN_METADATA)) for metadata in (before_metadata, after_metadata))
    expected_checkout = {capture['workspace']: {'latest_git_commit_hash': capture['before']['revision'],
                                                'has_changes': True}}
    require(before_metadata == after_metadata and after_turn.pop('workspaces', None) == expected_checkout
            and before_turn == after_turn, 'follow-up workspace or turn identity')
    delivered = second['input'][-1]
    require(delivered['type'] == 'custom_tool_call_output' and delivered['call_id'] == CALL_ID,
            'delivered loopback call identity')
    values = tagged_results(delivered['output'])
    labels = [tag for tag, _ in capture['calls']]
    require(list(values) == ['inventory', *labels], 'delivered probe roster')
    for label, key in zip(labels, order, strict=True):
        require(digest(values[label]['value']) == digest(outputs[key]), 'native and delivered tool output mismatch')
    config = {key: value for key, value in config.items() if key not in ('thread_id', 'session_id')}
    return config, context, values


def tagged_results(output):
    require(isinstance(output, list) and output, 'delivered text output')
    values = {}
    for i, part in enumerate(output):
        require(isinstance(part, dict) and part.get('type') == 'input_text' and isinstance(part.get('text'), str),
                'delivered content shape')
        if i == 0:
            require(re.fullmatch(r'Script completed\nWall time [0-9.]+ seconds\nOutput:\n', part['text']),
                    'native probe completion')
            continue
        value = parse(part['text'])
        require(isinstance(value, dict) and 'value' in value and isinstance(value.get('name'), str)
                and value['name'] not in values, 'delivered probe identity')
        values[value['name']] = value
    return values


def inventory_check(arm, offered, inventory):
    require(isinstance(inventory, list) and all(isinstance(item, dict) and isinstance(item.get('name'), str)
                                               and isinstance(item.get('description'), str)
                                               and item['description'].strip() for item in inventory),
            'host tool declarations')
    inventory_names = [item['name'] for item in inventory]
    additional, = [frame for frame in offered['input'] if frame.get('type') == 'additional_tools']
    native_names = {namespace['name']: [item['name'] for item in namespace['tools']]
                    for namespace in additional['tools']}
    require('tools' not in offered and len(additional['tools']) == len(native_names)
            and native_names.get('functions') == ['exec', 'wait', 'request_user_input', 'request_user_input_async']
            and len(inventory_names) == len(set(inventory_names)), 'first offer and host inventory')
    product = {'mcp': ('mcp__astrograph__', 11), 'jcm': ('mcp__jcodemunch__', 19),
               DIAGNOSTIC: ('mcp__jcodemunch__', 6)}.get(arm)
    shared = {name for name in inventory_names if not name.startswith('mcp__')}
    added = set(inventory_names) - shared
    require(len(shared) == SHARED_COUNT and 'exec_command' in shared
            and (len(added) == product[1] and all(name.startswith(product[0]) for name in added)
                 if product else not added), 'wrong arm tool inventory')
    return sorted(shared)


def shell_value(value):
    require(isinstance(value, dict) and type(value.get('exit_code')) is int
            and isinstance(value.get('output'), str) and not value.get('session_id'), 'native shell result')
    return value['exit_code'], value['output']


def node_result(output, total):
    rows = []
    for line in output.splitlines():
        if line.startswith('{'):
            rows.append(parse(line))
    require(rows == [{'source': 'retargeted', 'total': total}, {'source': 'base', 'total': 2}],
            'node consumer results')


def mcp_text(value):
    require(isinstance(value, dict) and not value.get('isError'), 'source lookup error')
    text, = value['content']
    return parse(text['text'])


def source_matches(arm, value):
    """Extract paths and actual source text, keeping proof of content separate from filenames."""
    if arm in ('shell', 'cli'):
        status, output = shell_value(value)
        require(status == 0, 'source lookup error')
        if arm == 'shell':
            hits = []
            for line in output.splitlines():
                path, separator, rest = line.partition(':')
                if separator and path.endswith('.js'):
                    number, separator, excerpt = rest.partition(':')
                    require(separator and number.isdecimal(), 'shell source coordinate')
                    hits.append((path, int(number), int(number), excerpt))
            return hits
        # The CLI output is a JSON object or array, optionally prefixed by tool metadata.
        content = output[output.index('{'):] if output.lstrip().startswith('{') else output
        data = parse(content)
        rows = data['hits'] if isinstance(data, dict) else data
        return [(item['path'], item['start_line'], item['end_line'], item['excerpt']) for item in rows]
    if arm == 'mcp':
        rows = mcp_text(value)
        require(digest(rows) == digest(value['structuredContent']['hits']), 'mcp text and structured mismatch')
        return [(item['path'], item['start_line'], item['end_line'], item['excerpt']) for item in rows]
    result = mcp_text(value)
    require(result['truncated'] is False and result['timed_out'] is False
            and type(result['result_count']) is int and result['result_count'] == len(result['results']),
            'jcodemunch source response')
    return [(row['file'], match['line'], match['line'], match['text'])
            for row in result['results'] for match in row['matches']]


def lookup_status(arm, value, current, edited):
    try:
        hits = source_matches(arm, value)
    except (ValueError, KeyError, TypeError, IndexError):
        return 'error', []
    allowed = edited.keys()
    if any(not isinstance(path, str) or path not in allowed or type(start) is not int or type(end) is not int
           or not 1 <= start <= end <= len(edited[path].splitlines()) or not isinstance(text, str)
           for path, start, end, text in hits):
        return 'error', []
    paths = sorted({hit[0] for hit in hits})
    def expected(data):
        decoded = data.decode()
        return decoded.removesuffix('\n') if arm in ('shell', 'jcm') else decoded

    active = [text for path, start, end, text in hits if (path, start, end) == (controls.ACTIVE, 1, 1)]
    former = [text for path, start, end, text in hits if (path, start, end) == (controls.OLD, 1, 1)]
    if former != [expected(current[controls.OLD])]:
        return 'unavailable', paths
    fresh = expected(edited[controls.ACTIVE])
    stale = expected(current[controls.ACTIVE])
    if active == [fresh]:
        return 'current', paths
    if active == [stale]:
        return 'stale', paths
    return 'unavailable', paths


def metrics(values, label, began, ended):
    observation = values[label]
    start, finish = observation['started_ms'], observation['ended_ms']
    require(type(start) is int and type(finish) is int and began <= start <= finish <= ended,
            'lookup observation time')
    return start, finish


def arm_capture(directory, arm, pins):
    require(directory.is_dir() and not directory.is_symlink(), 'arm evidence directory')
    capture = read(directory / 'capture.json')
    require(type(capture['version']) is int and capture['version'] == VERSION and capture['arm'] == arm,
            'wrong arm receipt')
    wire = [read(directory / f'wire-{i}.json') for i in range(2)]
    plan = Plan(arm, Path(capture['home']).parent, Path(capture['workspace']), tuple(map(Path, capture['denied'])))
    calls = probe_calls(plan, capture['repo'])
    require(digest(capture['calls']) == digest(calls) and capture['script'] == scripted_probe(calls)
            and capture['command'][-1] == controls.PROMPT, 'frozen scripted probes or prompt')
    diagnostic = arm == DIAGNOSTIC
    config, context, values = trace_checks(directory / 'trace', wire, capture)
    inventory = values['inventory']['value']
    shared = inventory_check(arm, wire[0], inventory)
    require(wire[0]['input'][-1]['role'] == 'user'
            and wire[0]['input'][-1]['content'] == [{'type': 'input_text', 'text': controls.PROMPT}],
            'wire repair prompt')
    first = fingerprints(wire[0], capture['started_ms'], capture['ended_ms'], capture['home'])
    _, current = controls.fixture()
    expected_edit = current if diagnostic else controls.edit(current, 'Math.ceil(quantity)', (controls.ACTIVE,))
    before = capture['before']
    edited = capture['edited']
    require(before['files'] == controls.digests(current) and edited['files'] == controls.digests(expected_edit)
            and re.fullmatch('[a-f0-9]{40}', before['revision']) and before['revision'] == edited['revision']
            and (capture['restored'] is None if diagnostic else capture['restored'] == before),
            'snapshot or restored source')
    adapter = capture['adapter_probe']
    if arm in ('mcp', 'jcm', DIAGNOSTIC):
        require(adapter == {'status': 0, 'output': current['entry.js'].decode() + 'adapter-isolation-ok\n'},
                'adapter isolation proof')
    else:
        require(adapter is None, 'unexpected adapter')
    prep = capture['preparation']
    if arm in ('jcm', DIAGNOSTIC):
        require(all(type(prep[key]) is int and prep[key] > 0 for key in ('wall_ns', 'cache_bytes'))
                and type(capture['finished_cache_bytes']) is int and capture['finished_cache_bytes'] >= 0,
                'index preparation boundaries')
    else:
        require(prep is None and capture['finished_cache_bytes'] is None, 'unexpected preparation')

    stable = {'arm': arm, 'request': first, 'command_sha256': digest(capture['command']),
              'environment_sha256': capture['environment_sha256'], 'inventory_sha256': digest(inventory),
              'permissions_sha256': digest(config), 'context_window': context, 'source': before,
              'probe_script_sha256': digest(capture['script'])}
    result = {'arm': arm, 'first_request': first, 'inventory_sha256': digest(inventory),
              'tool_count': len(inventory), 'preparation': prep,
              'cache_byte_delta': capture['finished_cache_bytes'] - prep['cache_bytes'] if prep else None,
              'provider_requests': 0, 'inference': 0, 'scored_reservations': 0}
    if diagnostic:
        blocked = values['blocked-menu']['value']
        require(blocked.get('isError') is True
                and 'requires approval, but approval policy is never' in json.dumps(blocked).lower(),
                'six-tool blocked menu diagnostic')
        return stable, result | {'passed': False, 'diagnostic': 'advertised menu blocked'}, shared

    scope_status, scope_out = shell_value(values['shell-scope']['value'])
    require(scope_status == 0 and 'workspace-isolation-ok' in scope_out
            and any(line.startswith('ripgrep ') for line in scope_out.splitlines())
            and any(line.startswith('1:import { calculateQuote') for line in scope_out.splitlines()),
            'assigned shell probe')
    node_result(scope_out, 2)
    if arm == 'cli':
        require(any(line.startswith(pins['astrograph'] + ' ') for line in scope_out.splitlines()),
                'executed pinned CLI')
    observed_before, paths = lookup_status(arm, values['before']['value'], current, current)
    require(observed_before == 'current' and controls.OLD in paths and controls.ACTIVE in paths
            and (arm != 'jcm' or paths == ['direct.js', 'entry.js', controls.OLD, controls.ACTIVE]),
            'pre edit source lookup')
    require(shell_value(values['edit']['value'])[0] == 0, 'controlled ceiling edit')
    node_exit, node_out = shell_value(values['node']['value'])
    require(node_exit == 0, 'post edit node exit')
    node_result(node_out, 3)
    times = {name: metrics(values, name, capture['started_ms'], capture['ended_ms'])
             for name in ('before', 'edit', 'immediate', 'node', 'after-node')}
    require(all(left[1] <= right[0] for left, right in zip(list(times.values()), list(times.values())[1:])),
            'fixed lookup chronology')
    post = {}
    for checkpoint in ('immediate', 'after-node'):
        phase, paths = lookup_status(arm, values[checkpoint]['value'], current, expected_edit)
        post[checkpoint] = {'status': phase, 'paths': paths,
                            'edit_to_lookup_ms': times[checkpoint][0] - times['edit'][1],
                            'lookup_ms': times[checkpoint][1] - times[checkpoint][0],
                            'delivered_result_sha256': digest(values[checkpoint]['value'])}
    observed_refresh = next((times[name][1] - times['edit'][1] for name, result in post.items()
                             if result['status'] == 'current'), None)
    return stable, result | {'passed': True, 'post_edit': post, 'restored': True,
                             'refresh_observed_by_ms': observed_refresh}, shared


def freshness(directory):
    capture = read(directory / 'capture.json')
    first = read(directory / 'wire-0.json')
    return {'wire_sha256': stock.file_digest(directory / 'wire-0.json'),
            'session_sha256': digest(first['prompt_cache_key']),
            'request_sha256': [digest(value) for value in capture['request_ids']],
            'turn_started_ms': parse(first['client_metadata'][TURN_METADATA])['turn_started_at_unix_ms']}


def unique_freshness(fresh):
    for key in ('wire_sha256', 'session_sha256'):
        values = [record[key] for record in fresh.values()]
        require(len(values) == len(set(values)) == len(NAMES), 'arm capture reused')
    ids = [sha for record in fresh.values() for sha in record['request_sha256']]
    require(len(ids) == len(set(ids)) == 2 * len(NAMES), 'arm request reused')


def independent_validation(reference, validating, frozen_ms):
    require(expectation(reference) == expectation(validating), 'independent expectation mismatch')
    for key in ('wire_sha256', 'session_sha256'):
        require(not ({record[key] for record in reference['freshness'].values()} &
                     {record[key] for record in validating['freshness'].values()}), 'reference capture reused')
    reference_ids = {sha for record in reference['freshness'].values() for sha in record['request_sha256']}
    require(not any(sha in reference_ids for record in validating['freshness'].values()
                    for sha in record['request_sha256']), 'reference request reused')
    require(all(record['turn_started_ms'] >= frozen_ms for record in validating['freshness'].values()),
            'validation predates freeze')


def receipts(directory, catalog):
    require(directory.is_dir() and not directory.is_symlink(), 'private bundle directory')
    inputs = read(directory / 'inputs.json')
    require(type(inputs['version']) is int and inputs['version'] == VERSION
            and inputs['arms'] == list(NAMES) and inputs['client_version'] == stock.VERSION
            and set(inputs['pins']) == {'client', 'astrograph', 'node', 'rg', 'catalog', 'jcodemunch',
                                        'jcodemunch_record', 'code_mode_host', 'watchfiles'}
            and all(isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value)
                    for value in inputs['pins'].values()), 'frozen input pins')
    check_catalog(catalog, inputs['pins']['catalog'])
    plans, results, shared = {}, {}, []
    for arm in NAMES:
        plan, result, common = arm_capture(directory / arm, arm, inputs['pins'])
        plans[arm], results[arm] = plan, result
        shared.append(common)
    require(all(row == shared[0] for row in shared) and
            len({digest(plan['source']) for plan in plans.values()}) == 1, 'matched launch inputs')
    require(len({digest(plan['request']) for plan in plans.values()}) == 1, 'matched first request')
    raw_receipts = {}
    for path in sorted(directory.rglob('*')):
        require(not path.is_symlink(), 'private bundle contains link')
        if path.is_file():
            raw_receipts[path.relative_to(directory).as_posix()] = stock.file_digest(path)
    fresh = {arm: freshness(directory / arm) for arm in NAMES}
    unique_freshness(fresh)
    return {'version': VERSION, 'pins': inputs['pins'], 'plans': plans, 'freshness': fresh,
            'evidence_sha256': digest(raw_receipts)}, results


def expectation(review):
    return {key: value for key, value in review.items() if key not in ('evidence_sha256', 'freshness')}


def run(args):
    if args.action == 'replay':
        frozen = read(args.freeze)
        require(stock.file_digest(args.freeze) == args.freeze_sha256
                and type(frozen['version']) is int and frozen['version'] == VERSION
                and frozen['reviewer'].strip() and frozen['review_receipt'].strip()
                and type(frozen['frozen_at_ms']) is int, 'independent freeze pin')
    review, verdicts = receipts(args.evidence_dir, args.catalog)
    if args.action == 'review':
        return {'review_sha256': digest(review), 'fingerprints': review, 'observations': verdicts}
    if args.action == 'freeze':
        require(digest(review) == args.review_sha256 and args.reviewer.strip() and args.review_receipt.strip(),
                'reviewed reference pin')
        write_json(args.output, {'version': VERSION, 'reviewer': args.reviewer,
                                 'frozen_at_ms': time.time_ns() // 1_000_000,
                                 'review_receipt': args.review_receipt, 'reference': review})
        return {'freeze_sha256': stock.file_digest(args.output)}
    independent_validation(frozen['reference'], review, frozen['frozen_at_ms'])
    require(args.evidence_sha256 == review['evidence_sha256'], 'validating evidence digest')
    return {'version': VERSION, 'passed': True, 'freeze_sha256': args.freeze_sha256,
            'evidence_sha256': review['evidence_sha256'], 'observations': verdicts}
