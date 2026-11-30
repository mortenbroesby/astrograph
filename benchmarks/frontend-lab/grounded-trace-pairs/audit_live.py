"""Reconstruct completed slot launch, source export and wire constraints without quoting private evidence."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import shutil

import study

HOME_HINT = re.compile(r'astrograph|grounded-trace|#225', re.I)
EXPECTED_TOOLS = {
    None: {'exec_command', 'write_stdin', 'tool_search', 'read_mcp_resource',
           'list_mcp_resources', 'list_mcp_resource_templates', 'request_user_input', 'update_plan'},
    'mcp__astrograph': {'search_code', 'read_selected', 'follow_import'},
    'mcp__jcodemunch': {'order', 'menu', 'route', 'set_tool_tier', 'jcodemunch_guide', 'announce_model'},
}
CHECKS = ('source_scope', 'source_in_view', 'wrapper_clean', 'tool_inventory_verified',
          'client_binary_verified', 'source_export_verified')


def event_payload(trace, event, field, kind):
    return study.prior_collect.checked_payload(trace.parent, event[field], kind)


def export_matches(root, pin):
    entries = list(root.rglob('*'))
    if any(entry.is_symlink() for entry in entries):
        return False
    blobs = {entry.relative_to(root).as_posix(): study.blob(entry.read_bytes())
             for entry in entries if entry.is_file()}
    return len(blobs) == pin['files'] and study.sha(
        json.dumps(blobs, sort_keys=True).encode()) == pin['manifest_sha256']


def scope_matches(config, root):
    if (config['type'] != 'session_configured' or config['cwd'] != str(root) or
            config['approval_policy'] != 'never' or config['active_permission_profile']['id'] != 'trial'):
        return False
    permissions = config['permission_profile']
    records = permissions['file_system']['entries']
    entries = {item['path']['path']: item['access'] for item in records if item['path']['type'] == 'path'}
    special = [item for item in records if item['path']['type'] != 'path']
    if special != [{'path': {'type': 'special', 'value': {'kind': 'root'}}, 'access': 'read'}]:
        return False
    if len(entries) + len(special) != len(records):
        return False
    expected = {'/Users': 'deny', '/private/tmp': 'deny', '/private/var/folders': 'deny', str(root): 'read'}
    extras = {path: mode for path, mode in entries.items() if path not in expected}
    executable = Path(shutil.which('codex')).resolve()
    helper = str(executable.parent.parent / 'codex-resources' / 'zsh' / 'bin' / 'zsh')
    arg0 = re.escape(str(root.parent / 'client-config' / 'tmp' / 'arg0')) + r'/codex-arg0[A-Za-z0-9]+'
    return (permissions['type'] == 'managed' and permissions['file_system']['type'] == 'restricted'
            and permissions['network'] == 'restricted'
            and all(entries.get(path) == mode for path, mode in expected.items())
            and all(mode == 'read' and (path == helper or re.fullmatch(arg0, path)) for path, mode in extras.items()))


def shell_scope(call, source):
    if call.get('tool_name') != 'exec_command':
        return True
    args = json.loads(call['payload']['arguments'])
    working_directory = source / args.get('workdir', '.')
    return (args.get('sandbox_permissions', 'use_default') == 'use_default'
            and working_directory.resolve().is_relative_to(source.resolve()))


def audit_slot(root, row, binary, lower_ns):
    result = dict.fromkeys(CHECKS, False)
    directory = root / 'roster' / f"slot-{row['slot']}"
    if not (directory / 'terminal.json').is_file():
        return result | {'state': 'pending'}
    state = study.read(directory / 'terminal.json')['state']
    if not (directory / 'launch.json').is_file():
        return result | {'state': state}
    source = directory / 'corpus'
    launch, plan = (study.read(directory / name) for name in ('launch.json', 'plan.json'))
    manifest_sha = study.sha((study.HERE / 'manifest.json').read_bytes())
    expected = study.command(row['task'], row['arm'], source, binary, directory / 'cache', directory / 'answer')
    result['client_binary_verified'] = (
        launch['argv'] == plan['argv'] == expected and launch['manifest_sha256'] == plan['manifest_sha256'] == manifest_sha
        and launch['started_unix_ns'] > lower_ns and
        study.sha((directory / 'client-config' / 'models.json').read_bytes()) ==
        study.read(study.HERE / 'input-pins.json')['model_catalog_sha256'])
    result['source_export_verified'] = export_matches(source, plan['source_pin'])
    trace, = (directory / 'traces').rglob('trace.jsonl')
    rows = [json.loads(line) for line in trace.read_bytes().splitlines()]
    frames = [r['payload'] for r in rows]
    request_frames = [r for r in frames if r['type'] == 'inference_started']
    requests = [event_payload(trace, r, 'request_payload', 'inference_request') for r in request_frames]
    first = requests[0]
    messages = [(item.get('role'), ''.join(p.get('text', '') for p in item.get('content', [])))
                for item in first['input'] if item.get('type') == 'message']
    other = [(role, text) for role, text in messages if text != expected[-1]]
    user_extra = [text for role, text in other if role == 'user']
    result['wrapper_clean'] = (
        messages.count(('user', expected[-1])) == 1 and len(user_extra) == 1
        and user_extra[0].startswith('<environment_context>') and str(source) in user_extra[0]
        and not any(HOME_HINT.search(text) for _, text in other)
        and not first.get('previous_response_id')
        and all(r['model'] == study.MODEL and r['reasoning']['effort'] == 'low' for r in requests)
        and len({r.get('thread_id') for r in rows if r.get('thread_id')}) == 1)
    expected_namespace = ('mcp__astrograph' if row['arm'] in ('available', 'directed')
                          else 'mcp__jcodemunch' if row['arm'] == 'jcodemunch' else None)
    tool_rows = first.get('tools', []) + [tool for item in first['input'] for tool in item.get('tools', [])]
    broker_available = any(t.get('type') == 'tool_search' for t in tool_rows)
    offered = [tool for request in requests for tool in request.get('tools', []) +
               [nested for item in request['input'] for nested in item.get('tools', [])]]
    allowed = {'functions': EXPECTED_TOOLS[None]}
    if expected_namespace:
        allowed[expected_namespace] = EXPECTED_TOOLS[expected_namespace]
    schema_ok = all(
        tool.get('type') == 'tool_search' and expected_namespace is not None
        or tool.get('type') == 'namespace' and tool.get('name') in allowed
        and all(nested.get('type') == 'function' and nested.get('name') in allowed[tool['name']]
                for nested in tool['tools'])
        for tool in offered)

    calls = [event_payload(trace, r, 'invocation_payload', 'tool_invocation')
             for r in frames if r['type'] == 'tool_call_started']
    result['tool_inventory_verified'] = (schema_ok and broker_available == (expected_namespace is not None) and
        all(call.get('tool_namespace') in (None, 'functions', expected_namespace) and
            call.get('tool_name') in EXPECTED_TOOLS.get(
                None if call.get('tool_namespace') == 'functions' else call.get('tool_namespace'), set())
            for call in calls))
    configs = [event_payload(trace, r, 'event_payload', 'protocol_event')
               for r in frames if r.get('event_type') == 'session_configured']
    result['source_scope'] = (len(configs) == 1 and scope_matches(configs[0], source)
                              and all(shell_scope(call, source) for call in calls))
    result['source_in_view'] = result['source_scope'] and result['source_export_verified'] and result['tool_inventory_verified']
    normalized = [text.replace(str(directory), 'SLOT') for role, text in other if role == 'developer']
    wrapper_sha = study.sha(json.dumps(normalized, ensure_ascii=False, separators=(',', ':')).encode())
    return result | {'state': state, 'inferences': len(requests), 'calls': len(calls),
                     'neutral_developer_wrapper_sha256': wrapper_sha}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = study.private_directory(args.private)
    binary = args.binary.resolve()
    study.require(study.sha(binary.read_bytes()) == study.BINARY, 'release differs from freeze')
    study.verify_freeze()
    freeze = study.read(root / 'freeze-receipt.json')
    lower = int(datetime.fromisoformat(freeze['created_at'].replace('Z', '+00:00')).timestamp() * 1_000_000_000)
    rows = {}
    for plan in study.roster():
        slot = plan['slot']
        try:
            rows[str(slot)] = audit_slot(root, plan, binary, lower)
        except (ValueError, KeyError, TypeError, OSError):
            rows[str(slot)] = dict.fromkeys(CHECKS, False) | {'state': 'evidence unavailable'}
    if args.output:
        study.require(args.output.resolve().is_relative_to(root), 'raw audit stays in the private bundle')
        study.write(args.output, rows)
    terminal = [r for r in rows.values() if r['state'] != 'pending']
    print(json.dumps({key: sum(r[key] for r in terminal) for key in CHECKS} | {'terminals': len(terminal)},
                     sort_keys=True))


if __name__ == '__main__':
    main()
