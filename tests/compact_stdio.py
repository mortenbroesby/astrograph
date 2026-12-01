#!/usr/bin/env python3
"""Public stdio MUNCH acceptance and measurement; pass binary and pinned upstream src."""
import json
import hashlib
import importlib.metadata
from contextlib import nullcontext
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from mcp_client import initialize

# Review mode uses only files prepared by the controller; suppress Python bytecode.
sys.dont_write_bytecode = True
review_mode = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('--prepare', '--verify') else None
if review_mode:
    if len(sys.argv) != (8 if review_mode == '--prepare' else 3):
        raise SystemExit('usage: --prepare REVIEW_DIR BINARY JCODEMUNCH_ROOT CI_RUN CI_HEAD BUILD_LOG | --verify REVIEW_DIR')
    review = Path(sys.argv[2]).resolve()
    if review_mode == '--prepare':
        binary_arg, upstream, ci_run, ci_head, build_log = sys.argv[3:]
        review.mkdir(parents=True, exist_ok=True)
    else:
        manifest = json.loads((review / 'manifest.json').read_text())
        binary_arg, upstream = manifest['binary'], manifest['upstream']
    upstream = str(Path(upstream).resolve())
else:
    binary_arg, upstream = sys.argv[1], str(Path(sys.argv[2]).resolve().parent)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()

if review_mode:
    head = git('rev-parse', 'HEAD')
    upstream_head = git('-C', upstream, 'rev-parse', 'HEAD')
    assert upstream_head == '42935709115e8b74b0b5f33164360785912c79e4', upstream_head
    assert not git('-C', upstream, 'status', '--porcelain', '--untracked-files=no'), 'modified upstream checkout'
    assert importlib.metadata.version('tiktoken') == '0.14.0'
    binary_arg = str(Path(binary_arg).resolve())
    if review_mode == '--prepare':
        assert ci_head == head and ci_run.strip(), 'CI identifier or head missing/mismatched'
        assert Path(build_log).is_file() and Path(build_log).stat().st_size, 'build log required'
        assert not git('status', '--porcelain', '--untracked-files=no'), 'tracked changes prevent exact-head provenance'
        manifest = {'head': head, 'ci_run': ci_run, 'ci_head': ci_head,
                    'binary': binary_arg, 'binary_sha256': sha(binary_arg),
                    'upstream': upstream, 'upstream_head': upstream_head,
                    'python': str(Path(sys.executable).resolve()), 'tiktoken': '0.14.0',
                    'build_log': str(Path(build_log).resolve()), 'build_log_sha256': sha(build_log),
                    'build_provenance': 'controller attests binary built from clean head; digest checked on replay'}
    else:
        assert head == manifest['head'] == manifest['ci_head']
        assert sha(binary_arg) == manifest['binary_sha256'], 'binary changed'
        assert str(Path(sys.executable).resolve()) == manifest['python'], 'interpreter changed'
        assert sha(manifest['build_log']) == manifest['build_log_sha256'], 'build log changed'
        assert not git('status', '--porcelain', '--untracked-files=no'), 'tracked checkout changed'
        print('provenance:', json.dumps(manifest, sort_keys=True))
sys.path.insert(0, str(Path(upstream) / 'src'))
from jcodemunch_mcp.encoding.decoder import decode
import tiktoken

binary = str(Path(binary_arg).resolve())
tokenizer = tiktoken.get_encoding('cl100k_base')
with (nullcontext(str(review / 'fixture')) if review_mode else tempfile.TemporaryDirectory()) as directory:
    root = Path(directory)
    source = 'export function pear() {\n  const s = "🍐, quoted";\n\n  return s;\n}\n'
    if review_mode != '--verify':
        root.mkdir(parents=True, exist_ok=True)
        for i in range(8):
            (root / f'file{i}.ts').write_text(source)
        (root / 'oversize.ts').write_text('pear\n' * 400000)
        (root / 'unusual.ts').write_text('const fallback = \"\u2028\";\n')
    expected_files = {f'file{i}.ts': source.encode() for i in range(8)}
    expected_files.update({'oversize.ts': ('pear\n' * 400000).encode(),
                           'unusual.ts': 'const fallback = \"\u2028\";\n'.encode()})
    assert {p.name for p in root.iterdir()} == set(expected_files), 'unexpected fixture files'
    assert all((root / name).read_bytes() == data for name, data in expected_files.items())
    env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
    proc = subprocess.Popen([binary, 'serve', '--root', str(root)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)
    initialize(proc)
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
    default = call({'query':'pear'})['result']
    assert default == call({'query':'pear', 'format':'json'})['result']
    dual = 'hits' in default['structuredContent']

    def metadata(response):
        payload = text(response)
        structured = dict(response['result']['structuredContent'])
        if dual:
            if payload.startswith('#MUNCH/1'):
                assert structured.pop('packed_hits') == payload
            else:
                assert structured.pop('hits') == json.loads(payload)
        assert not {'hits', 'packed_hits'} & structured.keys()
        return structured

    def check_selection(row):
        current = json.loads(text(call({'handle':row['handle']}, 'read_selected')))
        assert current['status'] == 'current'
        fields = ['path', 'start_line', 'end_line', 'start_byte', 'end_byte']
        assert all(current[key] == row[key] for key in fields)
        raw = (root / row['path']).read_bytes()
        assert raw[row['start_byte']:row['end_byte']].decode() == current['excerpt']

    def paired(args):
        j = call({**args, 'format':'json'})
        c = call({**args, 'format':'compact'})
        assert text(c).startswith('#MUNCH/1'), c
        decoded, original = decode(text(c))['hits'], json.loads(text(j))
        if args.get('mode') == 'selections':
            for row in [*decoded, *original]:
                check_selection(row)
                del row['handle']
        assert decoded == original, (j, c)
        assert metadata(c) == metadata(j)
        assert c['result']['content'][1:] == j['result']['content'][1:], 'notices differ'
        return j, c
    for mode in ['lexical', 'declarations']:
        j, c = paired({'query':'pear', 'mode':mode, 'limit':8})
        for row in decode(text(c))['hits']:
            raw = (root / row['path']).read_bytes()
            assert raw[row['start_byte']:row['end_byte']].decode() == row['excerpt']
            assert row['start_line'] == raw[:row['start_byte']].count(b'\n') + 1
            assert row['end_line'] == row['start_line'] + row['excerpt'].rstrip('\n').count('\n')
        if mode == 'declarations':
            declarations = (len(json.dumps(j['result'], ensure_ascii=False, separators=(',', ':')).encode()), len(json.dumps(c['result'], ensure_ascii=False, separators=(',', ':')).encode()), len(tokenizer.encode(text(j))), len(tokenizer.encode(text(c))))
            expected_declarations = (2888, 2011, 434, 313) if dual else (1631, 1092, 434, 313)
            assert declarations == expected_declarations
        print(mode, 'rows', len(json.loads(text(j))), 'wire JSON/MUNCH', len(json.dumps(j['result'], ensure_ascii=False, separators=(',', ':')).encode()), len(json.dumps(c['result'], ensure_ascii=False, separators=(',', ':')).encode()), 'tokens JSON/MUNCH', len(tokenizer.encode(text(j))), len(tokenizer.encode(text(c))))
    expected = (
        {1: (555, 685, 58, 77), 2: (910, 895, 114, 113), 8: (3040, 2155, 450, 329)}
        if dual else {1: (381, 429, 58, 77), 2: (571, 534, 114, 113), 8: (1711, 1164, 450, 329)}
    )
    for limit in [1, 2, 8]:
        args = {'query':'pear', 'limit':limit}
        j, c = paired(args)
        a = call({**args, 'format':'auto'})
        size = lambda r: len(json.dumps(r['result'], ensure_ascii=False, separators=(',', ':')).encode())
        assert text(a).startswith('#MUNCH/1') == (size(c) * 100 <= size(j) * 85)
        metadata(a)
        assert (size(j), size(c), len(tokenizer.encode(text(j))), len(tokenizer.encode(text(c)))) == expected[limit]
        print('lexical limit', limit, 'wire JSON/MUNCH', size(j), size(c), 'tokens JSON/MUNCH', len(tokenizer.encode(text(j))), len(tokenizer.encode(text(c))))
    fallback = call({'query':'fallback', 'format':'compact'})
    metadata(fallback)
    assert json.loads(text(fallback))[0]['excerpt'] == 'const fallback = "\u2028";\n'
    j, c = paired({'query':'absent'})
    assert decode(text(c))['hits'] == []
    paired({'query':'pear', 'mode':'selections', 'limit':1})
    paired({'query':'pear', 'mode':'declarations', 'limit':1})
    j, c = paired({'query':'pear', 'mode':'selections', 'limit':8})
    selected = decode(text(c))['hits']
    handle = selected[0]['handle']
    edited = root / selected[0]['path']
    if review_mode != '--verify':
        before = edited.read_bytes()
        edited.write_text('changed\n')
        stale = json.loads(text(call({'handle':handle}, 'read_selected')))
        assert stale['status'] == 'stale'
        edited.write_bytes(before)
        if review_mode == '--prepare':
            evidence = {'selection': selected[0], 'edited_bytes': 'changed\n', 'stale': stale,
                        'original_sha256': sha(edited)}
            (review / 'mutable-stage.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n')
    else:
        evidence = json.loads((review / 'mutable-stage.json').read_text())
        assert sha(root / evidence['selection']['path']) == evidence['original_sha256']
        assert evidence['edited_bytes'] == 'changed\n' and evidence['stale']['status'] == 'stale'
        print('retained mutable-stage evidence:', json.dumps(evidence, ensure_ascii=False))
    for budget in [320, 500, 1000, 2000]:
        for fmt in ['json', 'compact', 'auto']:
            r = call({'query':'pear', 'limit':8, 'format':fmt, 'max_result_bytes':budget})
            assert len(json.dumps(r['result'], ensure_ascii=False, separators=(',', ':')).encode()) <= budget
            assert metadata(r)['source_coverage'] == 'partial'
            hits = decode(text(r))['hits'] if text(r).startswith('#MUNCH/1') else json.loads(text(r))
            assert all((root / row['path']).read_bytes()[row['start_byte']:row['end_byte']].decode() == row['excerpt'] for row in hits)
            assert r['result']['structuredContent'].get('budget_truncated', False) == (len(hits) < 8)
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
    assert (low, high) == ((775, 776) if dual else (519, 520))
    print('compact truncation boundary', low, high)
    assert call({'query':'pear', 'format':'invalid'})['error']['code'] == -32602
    proc.stdin.close(); assert proc.wait() == 0
    if review_mode == '--prepare':
        manifest['mutable_stage_sha256'] = sha(review / 'mutable-stage.json')
        (review / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    elif review_mode == '--verify':
        assert sha(review / 'mutable-stage.json') == manifest['mutable_stage_sha256']
        print('live read-only replay passed; mutable-stage evidence is recorded, not independently replayed')
