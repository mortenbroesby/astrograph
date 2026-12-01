"""Audit the existing unscored installed-client receipt; never launches a model."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
from proxy import GUIDANCE

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('ordinary_guidance_audit', ROOT / 'benchmarks/native-cli-trial/audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def inspect(private):
    pins = json.loads((private / 'probe.json').read_bytes())['pins']
    current = {'astrograph-codex': ROOT / 'bin/astrograph-codex',
               'astrograph': ROOT / 'target/replay-review/astrograph',
               'models.json': ROOT / 'target/replay-review/models.json',
               'codex': Path(shutil.which('codex')).resolve()}
    if not all(hashlib.sha256(path.read_bytes()).hexdigest() == pins[name] for name, path in current.items()):
        raise ValueError('probe/current executable or catalogue mismatch')
    traces = list((private / 'slot-1/traces').rglob('trace.jsonl'))
    if len(traces) != 1:
        raise ValueError('ambiguous receipt')
    requests, calls, visible = [], [], []
    for row in audit.rows(traces[0]):
        event = row['payload']
        if event['type'] == 'tool_call_started':
            calls.append(audit.event_payload(traces[0], event, 'invocation_payload', 'tool_invocation'))
        if event['type'] != 'inference_started':
            continue
        request = audit.event_payload(traces[0], event, 'request_payload', 'inference_request')
        requests.append(request)
        visible.extend(o['description'] for item in request['input'] if item.get('role') == 'developer'
                       for o in walk(item) if GUIDANCE in o.get('description', ''))
    if len(requests) != 1 or calls or not visible:
        raise ValueError('expected one unscored request, exact guidance and no tool calls')
    return dict(scored=False, requests=1, tool_calls=0, exact_guidance_visible=True,
                surface='developer-role tool source description', pins=pins,
                trace_sha256=hashlib.sha256(traces[0].read_bytes()).hexdigest(),
                guidance_sha256=hashlib.sha256(GUIDANCE.encode()).hexdigest(),
                model=requests[0]['model'],
                limits='No study question or source. Verifies delivery, not natural selection or answer improvement.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    print(json.dumps(inspect(parser.parse_args().private.resolve()), indent=2))
