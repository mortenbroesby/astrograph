"""Audit all retained native wire files before replaying the frozen study."""
import argparse
import json
from pathlib import Path
import re
import runpy
from types import SimpleNamespace


study = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('study.py'))))
ENVELOPE = {'schema_version', 'seq', 'rollout_id', 'wall_time_unix_ms',
            'thread_id', 'codex_turn_id', 'payload'}
EVENT_FIELDS = {
    'rollout_started': {'trace_id', 'root_thread_id'},
    'thread_started': {'thread_id', 'agent_path', 'metadata_payload'},
    'protocol_event_observed': {'event_type', 'event_payload'},
    'codex_turn_started': {'codex_turn_id', 'thread_id'},
    'inference_started': {'inference_call_id', 'thread_id', 'codex_turn_id',
                          'model', 'provider_name', 'request_payload'},
    'inference_completed': {'inference_call_id', 'response_id', 'upstream_request_id', 'response_payload'},
    'codex_turn_ended': {'codex_turn_id', 'status'},
    'thread_ended': {'thread_id', 'status'},
    'rollout_ended': {'status'},
}
REFERENCES = {
    'metadata_payload': 'session_metadata',
    'request_payload': 'inference_request',
    'response_payload': 'inference_response',
    'event_payload': 'protocol_event',
}
LIFECYCLE = {
    'session_configured': 'session_configured',
    'warning': 'warning',
    'turn_started': 'task_started',
    'turn_complete': 'task_complete',
    'shutdown_complete': 'shutdown_complete',
}


def native_inventory(root):
    """Return exact digests for a retained Codex 0.162.1 trace and its references."""
    trace = study.read_regular(root, 'trace.jsonl')
    files = {'trace.jsonl': study.sha(trace)}
    study.require(not (root / 'payloads').is_symlink(), 'symlinked native payloads')
    for line in trace.splitlines():
        event = study.decode(line)
        study.require(set(event) == ENVELOPE and event['schema_version'] == 1, 'unknown native envelope')
        data = event['payload']
        name = data['type']
        study.require(name in EVENT_FIELDS and set(data) == EVENT_FIELDS[name] | {'type'},
                      'unknown native event schema')
        if name == 'protocol_event_observed':
            lifecycle = LIFECYCLE.get(data['event_type'])
            study.require(lifecycle is not None, 'unexpected native protocol event')
        for field in sorted(data.keys() & REFERENCES.keys()):
            ref = data[field]
            study.require(set(ref) == {'raw_payload_id', 'kind', 'path'} and
                          ref['kind'] == {'type': REFERENCES[field]}, 'unknown native payload reference')
            path = ref['path']
            study.require(isinstance(path, str) and re.fullmatch(r'payloads/[A-Za-z0-9_.-]+\.json', path),
                          'unsafe native payload path')
            study.require(path not in files, 'duplicate native payload reference')
            raw = study.read_regular(root, path)
            captured = study.decode(raw)
            study.require(isinstance(captured, dict), 'unknown native payload schema')
            if field == 'event_payload':
                study.require(captured.get('type') == lifecycle, 'native protocol event payload mismatch')
            files[path] = study.sha(raw)
    return files


def replay(root, fetch):
    receipts = study.decode(study.read_regular(root, 'receipts.json'))
    comparison = receipts['comparison']
    comparison_time = study.check_receipt(
        comparison, 'comparison', {'comparison.json': study.read_regular(root, 'comparison.json')}, fetch)
    audit_raw = study.read_regular(root, 'wire-audit.json')
    audit = study.decode(audit_raw)
    audit_receipt = study.decode(study.read_regular(root, 'wire-audit-receipt.json'))
    audit_time = study.check_receipt(audit_receipt, 'wire-audit', {'wire-audit.json': audit_raw}, fetch)
    study.require(audit_time > comparison_time, 'wire audit must follow the comparison receipt')
    study.require(set(audit) == {'comparison_receipt_sha256', 'inventories'} and
                  audit['comparison_receipt_sha256'] == comparison['sha256'],
                  'wire audit refers to a different study comparison')
    roles = ['first', 'second']
    roles += [role + '-failed' for role in roles if role + '-failure' in receipts]
    inventories = {role: study.sha(study.canonical(native_inventory(root / (role + '-wire')))) for role in roles}
    study.require(inventories == audit['inventories'], 'wire inventory differs from the custody audit')
    return study.replay(root, fetch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--publications', type=Path, help='publication bundle authenticated by the trusted controller')
    args = parser.parse_args()
    try:
        fetch = study.publication_lookup(args.publications) if args.publications else study.fetch_comment
        report = replay(args.bundle, fetch)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f'STOP: {exc}\n')
    print(json.dumps(report, indent=2))
    parser.exit(2, 'STOP: consistency report only; independent platform-event reconstruction is still required\n')


if __name__ == '__main__':
    main()
