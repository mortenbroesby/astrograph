#!/usr/bin/env python3
"""Public stdio MUNCH acceptance and measurement; pass binary and pinned upstream src."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, sys.argv[2])
from jcodemunch_mcp.encoding.decoder import decode
import tiktoken

binary = str(Path(sys.argv[1]).resolve())
tokenizer = tiktoken.get_encoding('cl100k_base')
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    source = 'export function pear() {\n  const s = "🍐, quoted";\n\n  return s;\n}\n'
    for i in range(8):
        (root / f'file{i}.ts').write_text(source)
    (root / 'oversize.ts').write_text('pear\n' * 400000)
    env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
    proc = subprocess.Popen([binary, 'serve', '--root', str(root)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)
    proc.stdin.write(json.dumps({'jsonrpc':'2.0', 'id':1, 'method':'tools/list', 'params':{}}) + '\n'); proc.stdin.flush()
    listing = json.loads(proc.stdout.readline())['result']['tools'][0]
    schema_text = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    with_format = len(tokenizer.encode(schema_text(listing)))
    del listing['inputSchema']['properties']['format']
    print('tool schema tokens with/without format', with_format, len(tokenizer.encode(schema_text(listing))))
    def call(args, name='search_code'):
        request = {'jsonrpc':'2.0', 'id':1, 'method':'tools/call', 'params':{'name':name, 'arguments':args}}
        proc.stdin.write(json.dumps(request) + '\n'); proc.stdin.flush()
        return json.loads(proc.stdout.readline())
    def text(result):
        return result['result']['content'][0]['text']
    def paired(args):
        j = call({**args, 'format':'json'})
        c = call({**args, 'format':'compact'})
        assert text(c).startswith('#MUNCH/1'), c
        decoded, original = decode(text(c))['hits'], json.loads(text(j))
        if args.get('mode') == 'selections':
            assert all(row.pop('handle') for row in decoded)
            assert all(row.pop('handle') for row in original)
        assert decoded == original, (j, c)
        assert c['result']['structuredContent'] == j['result']['structuredContent']
        return j, c
    assert call({'query':'pear'})['result'] == call({'query':'pear', 'format':'json'})['result']
    for mode in ['lexical', 'declarations']:
        j, c = paired({'query':'pear', 'mode':mode, 'limit':8})
        for row in decode(text(c))['hits']:
            raw = (root / row['path']).read_bytes()
            assert raw[row['start_byte']:row['end_byte']].decode() == row['excerpt']
            assert row['start_line'] == raw[:row['start_byte']].count(b'\n') + 1
            assert row['end_line'] == row['start_line'] + row['excerpt'].rstrip('\n').count('\n')
        print(mode, 'rows', len(json.loads(text(j))), 'wire JSON/MUNCH', len(json.dumps(j['result'], ensure_ascii=False, separators=(',', ':')).encode()), len(json.dumps(c['result'], ensure_ascii=False, separators=(',', ':')).encode()), 'tokens JSON/MUNCH', len(tokenizer.encode(text(j))), len(tokenizer.encode(text(c))))
    for limit in [1, 2, 8]:
        args = {'query':'pear', 'limit':limit}
        j, c = paired(args)
        a = call({**args, 'format':'auto'})
        size = lambda r: len(json.dumps(r['result'], ensure_ascii=False, separators=(',', ':')).encode())
        assert text(a).startswith('#MUNCH/1') == (size(c) * 100 <= size(j) * 85)
        print('lexical limit', limit, 'wire JSON/MUNCH', size(j), size(c), 'tokens JSON/MUNCH', len(tokenizer.encode(text(j))), len(tokenizer.encode(text(c))))
    (root / 'unusual.ts').write_text('const fallback = "\u2028";\n')
    fallback = call({'query':'fallback', 'format':'compact'})
    assert json.loads(text(fallback))[0]['excerpt'] == 'const fallback = "\u2028";\n'
    j, c = paired({'query':'absent'})
    assert decode(text(c))['hits'] == []
    paired({'query':'pear', 'mode':'selections', 'limit':1})
    paired({'query':'pear', 'mode':'declarations', 'limit':1})
    j, c = paired({'query':'pear', 'mode':'selections', 'limit':8})
    selected = decode(text(c))['hits']
    for row in selected:
        current = json.loads(text(call({'handle':row['handle']}, 'read_selected')))
        assert current['status'] == 'current'
        assert all(current[key] == row[key] for key in ['path', 'start_line', 'end_line', 'start_byte', 'end_byte'])
        assert (root / row['path']).read_bytes()[row['start_byte']:row['end_byte']].decode() == current['excerpt']
    handle = selected[0]['handle']
    (root / decode(text(c))['hits'][0]['path']).write_text('changed\n')
    assert json.loads(text(call({'handle':handle}, 'read_selected')))['status'] == 'stale'
    for budget in [320, 500, 1000, 2000]:
        for fmt in ['json', 'compact', 'auto']:
            r = call({'query':'pear', 'limit':8, 'format':fmt, 'max_result_bytes':budget})
            assert len(json.dumps(r['result'], ensure_ascii=False, separators=(',', ':')).encode()) <= budget
            assert r['result']['structuredContent']['source_coverage'] == 'partial'
            hits = decode(text(r))['hits'] if text(r).startswith('#MUNCH/1') else json.loads(text(r))
            assert all((root / row['path']).read_bytes()[row['start_byte']:row['end_byte']].decode() == row['excerpt'] for row in hits)
            assert r['result']['structuredContent'].get('budget_truncated', False) == (len(hits) < 7)
    def count_at(budget):
        result = call({'query':'pear', 'limit':8, 'format':'compact', 'max_result_bytes':budget})
        payload = text(result)
        return len(decode(payload)['hits'] if payload.startswith('#MUNCH/1') else json.loads(payload))
    low, high = 320, 2000
    initial = count_at(low)
    assert count_at(high) > initial
    while high - low > 1:
        middle = (low + high) // 2
        if count_at(middle) > initial:
            high = middle
        else:
            low = middle
    assert count_at(low) == initial and count_at(high) > initial
    print('compact truncation boundary', low, high)
    assert call({'query':'pear', 'format':'invalid'})['error']['code'] == -32602
    proc.stdin.close(); assert proc.wait() == 0
