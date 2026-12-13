"""Compare complete request envelopes and expose content-free fingerprints."""

from copy import deepcopy
from hashlib import sha256
import json
import re


SECTIONS = ('input', 'tools')
UUID = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'
TURN_METADATA = 'x-codex-turn-metadata'


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def digest(value):
    return sha256(encode(value).encode()).hexdigest()


def require(condition, category):
    if not condition:
        raise ValueError(category)


def parse(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result

    def invalid(_):
        raise ValueError('invalid JSON constant')

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def normalize(request, started_ms, ended_ms, home):
    """Replace only the pinned client's validated fresh-turn identifiers."""
    data = deepcopy(request)
    require(isinstance(data, dict) and isinstance(data.get('input'), list)
            and ('tools' not in data or isinstance(data['tools'], list)), 'request shape')
    meta = data.get('client_metadata')
    require(isinstance(meta, dict) and isinstance(meta.get(TURN_METADATA), str), 'transport metadata')
    turn = parse(meta[TURN_METADATA])
    require(isinstance(turn, dict), 'transport metadata')
    session = data.get('prompt_cache_key')
    turn_id = meta.get('turn_id')
    install = meta.get('x-codex-installation-id')
    context = turn.get('context_window_id')
    values = (session, turn_id, install, context)
    require(all(isinstance(value, str) and re.fullmatch(UUID, value) for value in values)
            and len(set(values)) == len(values), 'transport identity')
    window = session + ':0'
    outer = {'session_id': session, 'thread_id': session, 'turn_id': turn_id,
             'root_turn_id': turn_id, 'x-codex-window-id': window, 'x-codex-installation-id': install}
    inner = {'session_id': session, 'thread_id': session, 'turn_id': turn_id, 'root_turn_id': turn_id,
             'window_id': window, 'installation_id': install, 'context_window_id': context}
    require(all(meta.get(key) == value for key, value in outer.items())
            and all(turn.get(key) == value for key, value in inner.items()), 'transport identity')
    timestamp = turn.get('turn_started_at_unix_ms')
    require(type(timestamp) is int and started_ms <= timestamp <= ended_ms, 'transport timestamp')
    substitutions = {session: '<session>', turn_id: '<turn>', install: '<installation>',
                     context: '<context>', window: '<session>:0'}
    data['prompt_cache_key'] = substitutions[session]
    for key, value in outer.items():
        meta[key] = substitutions[value]
    for key, value in inner.items():
        turn[key] = substitutions[value]
    turn['turn_started_at_unix_ms'] = '<turn-start>'
    meta[TURN_METADATA] = turn

    identifiers = set()
    skill_root = f'- `r0` = `{home}/skills/.system`'
    skills_roots = 0
    for frame in data['input']:
        require(isinstance(frame, dict), 'input frame')
        kind = frame.get('type')
        require(kind in ('message', 'additional_tools'), 'input frame')
        if kind == 'message':
            identity = frame.get('id')
            require(isinstance(identity, str) and re.fullmatch('msg_' + UUID, identity)
                    and identity not in identifiers, 'message identity')
            identifiers.add(identity)
            frame['id'] = '<message>'
            require(frame.get('role') in ('user', 'system', 'developer')
                    and isinstance(frame.get('content'), list) and frame['content'], 'message content')
            for part in frame['content']:
                require(isinstance(part, dict), 'message content')
                if frame.get('role') == 'developer' and part.get('type') == 'input_text':
                    text = part.get('text')
                    require(isinstance(text, str), 'message content')
                    lines = text.split('\n')
                    skills_roots += lines.count(skill_root)
                    part['text'] = '\n'.join('- `r0` = `<home>/skills/.system`' if line == skill_root else line
                                             for line in lines)
        else:
            require(isinstance(frame.get('tools'), list) and all(isinstance(tool, dict) for tool in frame['tools']),
                    'additional tools')
            if 'id' in frame or 'role' in frame:
                identity = frame.get('id')
                require(isinstance(identity, str) and re.fullmatch('at_' + UUID, identity)
                        and identity not in identifiers and frame.get('role') == 'developer',
                        'additional tools identity')
                identifiers.add(identity)
                frame['id'] = '<additional-tools>'
    require(skills_roots == 1, 'disposable skill root')
    require(bool(data.get('tools')) or any(frame.get('type') == 'additional_tools'
            and frame.get('id') == '<additional-tools>' and frame.get('tools') for frame in data['input']),
            'request shape' if 'tools' not in data else 'request tools')
    return data


def fingerprints(request, started_ms, ended_ms, home):
    data = normalize(request, started_ms, ended_ms, home)
    return {**{section: digest(data[section]) for section in SECTIONS if section in data},
            'envelope': digest({key: value for key, value in data.items() if key not in SECTIONS})}
