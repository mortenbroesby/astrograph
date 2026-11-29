"""Compare real stdio responses for direct, original and modified schema without scratch writes."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import capture_replication as capture


def verify(private):
    private=private.resolve()
    manifest=capture.read(capture.HERE/'manifest.json')
    source=private/'roundtrip-source'
    binary=private/'astrograph'
    proxy=capture.initial.HERE/'proxy.py'
    if ((source/'sample.ts').read_bytes()!=b'export function sampleSymbol() {}\n'
        or capture.sha(binary.read_bytes())!=manifest['release_sha256']
        or capture.sha(proxy.read_bytes())!=manifest['adapter_sha256']):
        raise ValueError('wrong fixture, executable or adapter')
    query={'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'search_code',
        'arguments':{'query':'sampleSymbol','mode':'lexical','limit':2}}}
    requests=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18',
        'capabilities':{},'clientInfo':{'name':'probe','version':'1'}}},
        {'jsonrpc':'2.0','method':'notifications/initialized'}, {'jsonrpc':'2.0','id':2,'method':'tools/list'}, query]
    wire=b''.join(json.dumps(q).encode()+b'\n' for q in requests)
    base=[str(binary),'serve','--root',str(source)]
    def response(argv):
        raw=subprocess.run(argv,input=wire,capture_output=True,check=True,timeout=20).stdout
        return [json.loads(line) for line in raw.splitlines()]
    direct=response(base)
    if len(direct)!=3 or 'sampleSymbol' not in json.dumps(direct[2]['result']):
        raise ValueError('release failed to return fixture evidence')
    for arm in ('control','candidate'):
        actual=response([sys.executable,'-B',str(proxy),arm,os.devnull,*base])
        expected=copy.deepcopy(direct)
        if arm=='candidate':
            tool,=(x for x in expected[1]['result']['tools'] if x['name']=='search_code')
            tool['inputSchema']['properties']['limit']['description']=manifest['candidate_description']
        if actual!=expected:
            raise ValueError('unplanned protocol difference')
    return {'direct_fixture':'sampleSymbol','control':'identical responses','candidate':'only limit.description changed'}


def verify_complete(inventory_path):
    # The controller owns this ignored inventory. The prepared interpreter and
    # vocabulary avoid uv installs, cache locks and temporary-file probes.
    inventory=json.loads(inventory_path.read_bytes())
    private=Path(inventory['private'])
    cache=Path(inventory['TIKTOKEN_CACHE_DIR'])
    vocabulary=cache/'fb374d419588a4632f3f557e76b4b70aebbca790'
    if hashlib.sha256(vocabulary.read_bytes()).hexdigest()!='446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d':
        raise ValueError('changed portable vocabulary')
    original=subprocess.check_output([sys.executable,'-B','-O',str(capture.HERE/'check_private.py'),str(private)],text=True)
    result={'original_receipts':json.loads(original),'real_stdio_roundtrips':verify(private)}
    run=subprocess.run([inventory['python'],'-B','-O',str(capture.HERE/'collect_replication.py'),'verify',str(private)],
        env={**os.environ,'TIKTOKEN_CACHE_DIR':str(cache)},capture_output=True,text=True,check=True)
    result['portable_token_reconstruction']=run.stdout.strip()
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--private',type=Path)
    group.add_argument('--complete',type=Path,metavar='INVENTORY')
    args=p.parse_args()
    result=verify_complete(args.complete) if args.complete else verify(args.private)
    print(json.dumps(result,indent=2))
