"""Project private, unscored discovery receipts without publishing source or prompts."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from proxy import GUIDANCE


def walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def inspect(slot):
    files = sorted(slot.glob('traces/*/payloads/*.json'))
    if not files:
        raise ValueError('missing provider receipts')
    documents = [json.loads(p.read_bytes()) for p in files]
    objects = list(walk(documents))
    calls = [o['payload']['arguments'] for o in objects
             if o.get('tool_name') == 'tool_search']
    offers = [o['response_item'] for o in objects if o.get('type') == 'direct_response'
              and o.get('response_item', {}).get('type') == 'tool_search_output']
    offered = [[t['name'] for n in o['tools'] if n['name'] == 'mcp__astrograph'
                for t in n['tools']] for o in offers]
    # Inspect requests sent to the provider, not the model's retrospective answer.
    requests = [d for d in documents if 'input' in d and 'model' in d]
    visible = any(item.get('role') == 'developer' and any(
        GUIDANCE in o.get('description', '') for o in walk(item))
        for request in requests for item in request['input'])
    underlying = [o['tool_name'] for o in objects if 'tool_name' in o
                  and o['tool_name'] != 'tool_search']
    return dict(discovery_calls=calls, offers=offered, underlying_calls=underlying,
                guidance_in_provider_developer_input=visible,
                provider_payloads=len(files), scored=False,
                payload_sha256={str(p.relative_to(slot)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in files})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('discovery', type=Path)
    parser.add_argument('visibility', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    pins = json.loads((args.discovery / 'probe.json').read_bytes())['pins']
    assert pins == json.loads((args.visibility / 'probe.json').read_bytes())['pins']
    current = {'astrograph-codex': root / 'bin/astrograph-codex',
               'astrograph': root / 'target/replay-review/astrograph',
               'models.json': root / 'target/replay-review/models.json',
               'codex': Path(shutil.which('codex')).resolve()}
    assert all(hashlib.sha256(path.read_bytes()).hexdigest() == pins[name]
               for name, path in current.items()), 'probe/current launcher pins differ'
    behavior = inspect(args.discovery / 'slot-1')
    binding = inspect(args.discovery / 'slot-2')
    visibility = inspect(args.visibility / 'slot-1')
    assert behavior['discovery_calls'] == [{'query': '+astrograph search code', 'limit': 2}]
    assert binding['discovery_calls'] == [{'query': '+astrograph follow import local binding', 'limit': 2}]
    assert behavior['offers'] == [['search_code', 'read_selected']]
    assert binding['offers'] == [['follow_import', 'read_selected']]
    assert visibility['guidance_in_provider_developer_input']
    assert not any(row['underlying_calls'] for row in (behavior, binding, visibility))
    print(json.dumps(dict(behavior=behavior, explicit_binding=binding, visibility=visibility, pins=pins,
        observed_break='Behavior discovery with cap 2 omits follow_import; explicit binding intent offers it.',
        limit='Visibility is established; complete grounded answers and natural selection are untested.'), indent=2))


if __name__ == '__main__':
    main()
