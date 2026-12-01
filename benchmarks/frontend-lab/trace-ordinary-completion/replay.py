"""Exercise the prototype against the actual release and independently pinned sources."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import trial as t

sys.path.insert(0, str(t.ROOT / 'benchmarks'))
from mcp_client import batch_replies, batch_requests


def authenticate(row, root):
    path = root / row['path']
    t.require(path.resolve().is_relative_to(root.resolve()), 'evidence escapes source root')
    raw = path.read_bytes()
    start, end = row['start_byte'], row['end_byte']
    t.require(0 <= start < end <= len(raw), 'invalid byte interval')
    t.require(raw[start:end] == row['excerpt'].encode(), 'excerpt disagrees with live bytes')
    t.require(row['start_line'] == raw[:start].count(b'\n') + 1 and
              row['end_line'] == raw[:end-1].count(b'\n') + 1, 'display lines disagree with bytes')


def replay(binary, fixture):
    request = batch_requests([
        dict(jsonrpc='2.0', id=2, method='tools/list'),
        dict(jsonrpc='2.0', id=3, method='tools/call', params=dict(name='follow_import',
            arguments=dict(path=t.PREFIX + 'index.tsx', name='countPrimes', max_result_bytes=8192)))])
    frozen = t.read(t.HERE / 'freeze.json')
    rows = []
    for variant in ('original', 'edited'):
        root = (fixture / variant).resolve()
        t.verify_source(root, variant, frozen)
        results = []
        for arm in ('released', 'candidate'):
            with tempfile.TemporaryDirectory() as cache:
                process = subprocess.run([sys.executable, '-B', str(t.HERE / 'proxy.py'), arm,
                    str(binary), 'serve', '--root', str(root)], input=request, text=True,
                    capture_output=True, timeout=30, env=dict(os.environ, ASTROGRAPH_CACHE_DIR=cache))
            t.require(process.returncode == 0, 'proxy/server failed: ' + process.stderr[-1000:])
            inventory, response = batch_replies(process.stdout)
            t.require('error' not in response and not response['result'].get('isError'), 'binding tool failed')
            result = json.loads(response['result']['content'][0]['text'])
            t.require(result['status'] == 'resolved', 'active binding unresolved')
            for key in ('import', 'destination'):
                authenticate(result[key], root)
            expected = t.PREFIX + ('compute.ts' if variant == 'original' else 'main-thread-compute.ts')
            t.require(result['destination']['path'] == expected, 'inactive destination')
            results.append((inventory, result))
            rows.append(dict(variant=variant, arm=arm, status='resolved',
                import_path=result['import']['path'], destination_path=expected,
                exact_source_bytes=True, exact_lines=True,
                binding_sha256=__import__('hashlib').sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()))
        t.require(results[0] == results[1], 'prototype changed schemas or binding evidence')
    return dict(kind='label-guided public stdio diagnostic', rows=rows,
        schema_and_binding_equivalence=True,
        limits='Supplied path/name; this is not natural client adoption, answer citation or browser execution.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('fixture', type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.binary.resolve(), args.fixture.resolve()), indent=2))
