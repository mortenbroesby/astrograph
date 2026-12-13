#!/usr/bin/env python3
"""Verify the frozen shell stop from retained private evidence, read-only."""
import json
from types import SimpleNamespace

import pilot  # Initialize the shared benchmark import paths.
from compare import TURN_METADATA, digest, fingerprints, normalize, parse, require
from observation import event_payload, find_events, first_request
from pilot_replay import report
from plan import BUDGET, HERE, PILOT, read, stock

TRACE_SHA = '91be803ccdf2fee206b1924aa3da2e5fb2ebdcedfbb941c55da93fbd86042a68'
FIRST_SHA = '552a8c0e9153c8f09bbb9114bea198ed210eed21bfa62060fbfd94a08631bdca'
PASSTHROUGH = 'internal_chat_message_metadata_passthrough'
MESSAGE_KINDS = (
    ('developer', ['model.base_instructions']),
    ('developer', ['host_skills.instructions', 'permissions.instructions', 'collaboration_mode.instructions']),
    ('developer', ['multi_agent.role_instructions']),
    ('developer', ['multi_agent.mode_instructions']),
    ('user', ['environments.environment_context']),
    ('user', ['user.text']),
)


def verify():
    replay = report(SimpleNamespace(pilot=PILOT, freeze=HERE / 'freeze.json',
                                   publication=PILOT / 'publication.json', grades=None, execution=None))
    require(replay['outcome']['name'] == 'stopped' and [row['status'] for row in replay['slots']]
            == ['launch-parity', 'undispatched', 'undispatched', 'undispatched'], 'pilot stop')
    slot = read(PILOT / 'plan.json')['slots']['shell']
    desc, pin = slot['descriptor'], slot['preflight']
    directory = PILOT / 'slot-1'
    started, ended = read(directory / 'reservation.json')['started_ms'], read(directory / 'terminal.json')['ended_ms']
    bundle = directory / 'trace'
    trace = bundle / 'trace.jsonl'
    require(not trace.is_symlink() and stock.file_digest(trace) == TRACE_SHA, 'native trace digest')
    events = [parse(line)['payload'] for line in trace.read_bytes().splitlines()]
    first, = find_events(events, 'inference_started')
    require(not any(event['type'].startswith('tool_call_') or event['type'] == 'inference_completed'
                    or (event.get('event_type') or '').startswith('turn_complet') for event in events),
            'tool or completion event')
    request = event_payload(bundle, first, 'request_payload', 'inference_request')
    require(stock.file_digest(bundle / first['request_payload']['path']) == FIRST_SHA, 'live request digest')
    try:
        first_request(bundle, events, slot, started, ended)
    except ValueError as error:
        require(str(error) == 'live first request parity', 'unexpected rejection')
    else:
        raise ValueError('frozen matcher accepted request')

    def protocol(kind):
        return [event_payload(bundle, event, 'event_payload', 'protocol_event')
                for event in events if event.get('event_type') == kind]

    config, = protocol('session_configured')
    turn, = protocol('turn_started')
    session, turn_id = request['prompt_cache_key'], request['client_metadata']['turn_id']
    require(request['model'] == first['model'] == config['model'] == stock.MODEL
            and request['reasoning']['effort'] == 'low' and first['provider_name'] == 'OpenAI'
            and config.pop('model_provider_id') == 'openai'
            and config.pop('session_id') == config.pop('thread_id') == first['thread_id'] == session
            and first['codex_turn_id'] == turn['turn_id'] == turn['root_turn_id'] == turn_id
            and turn['model_context_window'] == BUDGET['effective_context']
            and not any('Defaulting to fallback metadata' in item.get('message', '')
                        for item in protocol('warning')), 'live runtime')
    require(digest(config | {'model_provider_id': stock.PROVIDER}) == pin['permissions_sha256'], 'live permissions')

    expected = read(PILOT.with_name(PILOT.name + '-preflight') / 'shell/wire-0.json')
    timing = (desc['started_ms'], desc['ended_ms'], desc['home'])
    require(fingerprints(expected, *timing) == pin['request'], 'frozen preflight request')
    observed = normalize(request, started, ended, desc['home'])
    metadata = observed['client_metadata']
    require(parse(metadata.pop('mcp_attribution')) == {'status': 'none'}
            and metadata[TURN_METADATA].pop('workspaces')
            == {desc['workspace']: {'latest_git_commit_hash': desc['before']['revision'], 'has_changes': True}},
            'added client metadata')
    for index, (frame, (role, kinds)) in enumerate(zip(observed['input'][1:], MESSAGE_KINDS, strict=True)):
        added = frame.pop(PASSTHROUGH)
        require(frame['type'] == 'message' and frame['role'] == role
                and added['content_item_kinds'] == kinds, 'added message metadata kinds')
        if index == 0:
            require(set(added) == {'content_item_kinds'}, 'base instruction metadata')
        else:
            require(set(added) == {'content_item_kinds', 'turn_id', 'create_time'}
                    and added['turn_id'] == turn_id and type(added['create_time']) is float
                    and started <= added['create_time'] * 1000 <= ended, 'message turn metadata')
    require(digest(observed) == digest(normalize(expected, *timing)), 'additional request drift')
    return {'outcome': 'stopped', 'boundary': 'live first request parity', 'trace_sha256': TRACE_SHA,
            'first_request_payload_sha256': FIRST_SHA, 'runtime_and_permissions_match': True,
            'only_added_metadata': True, 'native_tool_events': 0, 'completed_inference_events': 0,
            'undispatched_slots': 3}


if __name__ == '__main__':
    try:
        print(json.dumps(verify(), sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError):
        raise SystemExit('Retained pilot stop verification failed.') from None
