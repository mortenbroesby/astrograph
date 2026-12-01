"""Reproduce CLI/MCP evidence at the public boundary; keep excerpts private."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from mcp_client import batch_requests, batch_replies


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def require(value, message):
    if not value:
        raise ValueError(message)


def exact(root, row):
    path = (root / row['path']).resolve()
    require(path.is_relative_to(root.resolve()), 'endpoint escapes checkout')
    data = path.read_bytes()
    a, b = row['start_byte'], row['end_byte']
    require(0 <= a < b <= len(data), 'invalid byte range')
    require(data[a:b] == row['excerpt'].encode(), 'excerpt differs from live bytes')
    require(data[:a].count(b'\n') + 1 == row['start_line'], 'start line differs')
    require(data[:b-1].count(b'\n') + 1 == row['end_line'], 'end line differs')


def cli(binary, root, command, *args, budget=8192):
    argv = [str(binary), command, *args, '--root', str(root), '--max-result-bytes', str(budget)]
    start = time.monotonic()
    result = subprocess.run(argv, capture_output=True, timeout=30,
                            env=dict(os.environ, ASTROGRAPH_NO_CACHE='1'))
    return dict(argv=argv, exit_code=result.returncode, stdout=result.stdout.decode(),
                stderr=result.stderr.decode(), seconds=time.monotonic()-start)


def mcp(binary, root, requests):
    rows = [dict(jsonrpc='2.0', id=i, method=method, params=params)
            for i, (method, params) in enumerate(requests)]
    start = time.monotonic()
    result = subprocess.run([str(binary), 'serve', '--root', str(root)],
        input=batch_requests(rows), capture_output=True, text=True, timeout=30,
        env=dict(os.environ, ASTROGRAPH_NO_CACHE='1'))
    require(result.returncode == 0, 'MCP process failed: ' + result.stderr)
    replies = batch_replies(result.stdout)
    require([r['id'] for r in replies] == list(range(len(rows))), 'MCP IDs differ')
    return replies, time.monotonic()-start


def request(tool, **args):
    return ('tools/call', dict(name=tool, arguments=args))


def unpack(reply):
    require(not error(reply), 'tool error')
    result = reply['result']
    return json.loads(result['content'][0]['text']), result


def error(reply):
    return 'error' in reply or reply.get('result', {}).get('isError') is True


def check_pair(binary, root, path, name, private):
    calls = [cli(binary, root, 'search', name, '--limit', '10'),
             cli(binary, root, 'occurrences', path, name, '--limit', '10'),
             cli(binary, root, 'follow-import', path, name)]
    requests = [request('search_code', query=name, limit=10, max_result_bytes=8192),
                request('search_code', mode='occurrences', path=path, query=name,
                        limit=10, max_result_bytes=8192),
                request('follow_import', path=path, name=name, max_result_bytes=8192)]
    replies, seconds = mcp(binary, root, requests)
    for i, (observation, reply) in enumerate(zip(calls, replies, strict=True)):
        require(observation['exit_code'] == 0, 'CLI failed')
        direct = json.loads(observation['stdout'])
        body, result = unpack(reply)
        require(len(observation['stdout'].rstrip('\n').encode()) <= 8192, 'CLI budget')
        require(len(encoded(result)) <= 8192, 'MCP budget')
        if i < 2:
            require(direct['hits'] == body, 'CLI/MCP ordered hits differ')
            require(direct['source_coverage'] == result['structuredContent']['source_coverage'], 'coverage differs')
            for row in body:
                exact(root, row)
        else:
            require(direct == body, 'CLI/MCP binding differs')
            if body['status'] == 'resolved':
                for endpoint in ('import', 'destination'):
                    exact(root, body[endpoint])
    private.write_text(json.dumps(dict(cli=calls, mcp=replies), indent=2)+'\n')
    return dict(ordered_hits_equal=True, exact_bytes=True, binding_equal=True,
                cli_seconds=[c['seconds'] for c in calls],
                mcp_batch_process_seconds=seconds,
                binding=unpack(replies[-1])[0]['status'])


def boundaries(binary, private):
    with tempfile.TemporaryDirectory(prefix='native-cli-boundary-') as tmp:
        parent = Path(tmp).resolve()
        for sibling, literal in [('left', '73'), ('right', '91')]:
            root = parent / sibling
            root.mkdir()
            (root / '.git').mkdir()
            (root / 'view.ts').write_bytes(("// café 🍐 " + "x"*180 +
                "\r\nimport { color as paint } from './palette';\r\npaint();\r\n").encode())
            (root / 'palette.ts').write_bytes(('export function color() { /* '+
                "é"*90+' */ return '+literal+'; }\r\n').encode())
            check_pair(binary, root, 'view.ts', 'paint', private / (sibling+'.json'))
            resolved = json.loads(cli(binary, root, 'follow-import', 'view.ts', 'paint')['stdout'])
            require(literal in resolved['destination']['excerpt'], 'wrong checkout')
        root = parent / 'left'
        bad = cli(binary, root, 'occurrences', 'view.ts', 'paint', '--include', '**/*.ts')
        require(bad['exit_code'] == 2 and not bad['stdout'], 'invalid CLI request accepted')
        requests = [('tools/list', {}),
            request('search_code', mode='occurrences', path='view.ts', query='paint', include='**/*.ts'),
            request('search_code', mode='occurrences', path='view.ts', query='paint'),
            request('search_code', query='paint', max_result_bytes=319),
            request('search_code', query='paint', max_result_bytes=320)]
        replies, _ = mcp(binary, root, requests)
        require(error(replies[1]) and error(replies[3]), 'invalid MCP request accepted')
        require(len(unpack(replies[2])[0]) == 2, 'same-process recovery failed')
        require(len(encoded(unpack(replies[4])[1])) <= 320, 'MCP tight cap exceeded')
        schema = replies[0]['result']['tools']
        statuses = []
        for condition in ('missing', 'ambiguous'):
            if condition == 'ambiguous':
                (root / 'palette.tsx').write_text('export function color() { return 12; }\n')
            name = 'absent' if condition == 'missing' else 'paint'
            direct = json.loads(cli(binary, root, 'follow-import', 'view.ts', name)['stdout'])
            rows, _ = mcp(binary, root, [request('follow_import', path='view.ts', name=name)])
            require(direct == unpack(rows[0])[0] and direct['status'] == 'unresolved', condition+' falsely resolved')
            statuses.append(dict(case=condition, status=direct['status'], reason=direct['reason']))
        # Restore a resolvable import before testing the endpoint response budget.
        (root / 'palette.tsx').unlink()
        budgets = []
        for command, args, tool_args in [
            ('search', ['paint'], dict(query='paint')),
            ('occurrences', ['view.ts', 'paint'], dict(mode='occurrences', path='view.ts', query='paint')),
            ('follow-import', ['view.ts', 'paint'], dict(path='view.ts', name='paint'))]:
            tool = 'follow_import' if command == 'follow-import' else 'search_code'
            full = cli(binary, root, command, *args)
            total = len(full['stdout'].rstrip('\n').encode())
            require(total > 320, 'fixture must exercise an exact legal budget')
            require(cli(binary, root, command, *args, budget=max(320, total))['stdout'] == full['stdout'], 'CLI exact cap changed body')
            for cap in set((320, max(320, total-1))):
                limited = cli(binary, root, command, *args, budget=cap)
                require(limited['exit_code'] == 0 and len(limited['stdout'].rstrip('\n').encode()) <= cap, 'CLI cap exceeded')
            rows, _ = mcp(binary, root, [request(tool, **tool_args)])
            original = unpack(rows[0])[1]
            total_mcp = len(encoded(original))
            caps = (max(320, total_mcp), max(320, total_mcp-1), 320)
            rows, _ = mcp(binary, root, [request(tool, **tool_args, max_result_bytes=cap) for cap in caps])
            require(unpack(rows[0])[1] == original, 'MCP exact cap changed result')
            for row, cap in zip(rows, caps, strict=True):
                require(len(encoded(unpack(row)[1])) <= cap, 'MCP cap exceeded')
            budgets.append(dict(command=command, cli_full_bytes=total, mcp_full_bytes=total_mcp))
        (private / 'errors-schema.json').write_text(json.dumps(dict(cli=bad, mcp=replies), indent=2)+'\n')
        return dict(checkout_isolation=True, unicode_crlf_exact_bytes=True,
                    invalid_cli=dict(exit_code=bad['exit_code'], stderr=bad['stderr'], stdout=bad['stdout']),
                    invalid_mcp=replies[1], same_process_recovery=True,
                    bindings=statuses, budgets=budgets, schema_sha256=sha(encoded(schema)),
                    schema_bytes=len(encoded(schema)))


def source_probe(binary, root, task, freeze, private):
    facts = freeze['tasks'][task]['facts']
    for fact in facts:
        data = (root / fact['path']).read_bytes()
        require(hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest() == fact['blob'], 'labeled blob differs')
    result = check_pair(binary, root, 'demos/birthday-house/inspection.tsx', 'beamDistance', private / (task+'.json'))
    path = 'demos/birthday-house/inspection.tsx'
    invalid_cli = cli(binary, root, 'occurrences', path, 'beamDistance',
                      '--include', 'demos/birthday-house/**')
    replies, _ = mcp(binary, root, [
        request('search_code', mode='occurrences', path=path, query='beamDistance',
                include='demos/birthday-house/**', limit=10, max_result_bytes=8192),
        request('search_code', mode='occurrences', path=path, query='beamDistance',
                limit=10, max_result_bytes=8192)])
    require(invalid_cli['exit_code'] == 2 and not invalid_cli['stdout'], 'current CLI failure missing')
    require(error(replies[0]), 'current MCP failure missing')
    recovered, recovered_result = unpack(replies[1])
    require(len(recovered) == 3, 'current corrected occurrences differ')
    for row in recovered:
        exact(root, row)
    (private / (task+'-recovery.json')).write_text(json.dumps(
        dict(cli=invalid_cli, mcp=replies), indent=2)+'\n')
    saved = json.loads((private / (task+'.json')).read_bytes())
    occurrences = json.loads(saved['cli'][1]['stdout'])['hits']
    binding = json.loads(saved['cli'][2]['stdout'])
    endpoints = [binding['import'], binding['destination'], *occurrences]
    require(binding['destination']['path'] == facts[-1]['path'], 'wrong active sibling')
    for fact in facts:
        require(any(r['path'] == fact['path'] and r['start_line'] <= fact['lines'][0]
            and r['end_line'] >= fact['lines'][1] for r in endpoints), 'labeled span not delivered')
    return dict(task=task, **result, all_three_frozen_spans_delivered=True,
                active_destination=binding['destination']['path'],
                invalid_cli_exit=invalid_cli['exit_code'], invalid_mcp=replies[0],
                corrected_occurrence_rows=len(recovered),
                corrected_mcp_result_bytes=len(encoded(recovered_result)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('private', type=Path)
    parser.add_argument('--original', type=Path)
    parser.add_argument('--edited', type=Path)
    args = parser.parse_args()
    binary = args.binary.resolve()
    freeze = json.loads((HERE / 'freeze.json').read_bytes())
    require(sha(binary.read_bytes()) == freeze['binary_sha256'], 'binary pin differs')
    private = args.private.resolve()
    require(private.is_relative_to(Path(tempfile.gettempdir()).resolve()) or private.is_relative_to(Path('/private/tmp')), 'private outputs require temp path')
    private.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = dict(binary_sha256=sha(binary.read_bytes()), freeze_sha256=sha((HERE / 'freeze.json').read_bytes()),
                  boundaries=boundaries(binary, private), source_probes=[])
    for kind in ('original', 'edited'):
        if getattr(args, kind):
            report['source_probes'].append(source_probe(binary, getattr(args, kind).resolve(),
                'birthday-'+kind, freeze, private))
    report['measurement'] = 'scripted boundary checks; no provider/model tokens or grounded-answer claim'
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
