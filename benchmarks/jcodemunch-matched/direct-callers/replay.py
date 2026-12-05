"""Matched public depth-one callers. Run with pinned JCM 1.108.473 + tiktoken 0.14.0.
Uses disposable copies and isolated indexes. No network or tracked source edits.
"""
import argparse
import hashlib
import json
import os
import platform
from importlib.metadata import version
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from test_call_hierarchy import Client, consume, exact
import tiktoken

ENC = tiktoken.get_encoding('cl100k_base')
PIN = '1faf228935aa0a13111f92c28ee795be64ce3f0f'


def run(command, **kwargs):
    return subprocess.check_output(list(map(str, command)), text=True, **kwargs)


def calls(result):
    return {(c['file'], c['name'], tuple(c['call_lines'])) for c in result['callers']}


def score(reply, expected, expected_sites, root, tool):
    value = consume(reply)
    observed = calls(value)
    expected = {(p, n, tuple(lines)) for p, n, lines in expected}
    # Compare edges by caller identity; report line disagreements separately.
    identities = lambda rows: {(p, n) for p, n, _ in rows}
    sites = []
    actual_sites = set()
    expected_sites = {(p, line, expression) for p,line,expression in expected_sites}
    for c in value['callers']:
        data = (root / c['file']).read_bytes()
        for line in c['call_lines']:
            assert 0 < line <= len(data.splitlines())
        if tool == 'astrograph':
            for site in c['call_sites']:
                exact(site, root)
                actual_sites.add((site['path'],site['start_line'],site['excerpt']))
                sites.append({'path': site['path'], 'start_byte': site['start_byte'],
                              'end_byte': site['end_byte'], 'line': site['start_line'],
                              'sha256': hashlib.sha256(site['excerpt'].encode()).hexdigest()})
    return dict(missing=sorted(identities(expected) - identities(observed)),
                spurious=sorted(identities(observed) - identities(expected)),
                line_disagreements=sorted((p,n) for p,n,lines in observed
                    if (p,n) in identities(expected) and (p,n,lines) not in expected),
                missing_sites=sorted(expected_sites-actual_sites) if tool=='astrograph' else None,
                spurious_sites=sorted(actual_sites-expected_sites) if tool=='astrograph' else None,
                source_bytes='exact' if tool == 'astrograph' else 'not_provided',
                verified_call_sites=sites)


def index(executable, root, index_path):
    env = dict(os.environ, CODE_INDEX_PATH=str(index_path), JCODEMUNCH_SHARE_SAVINGS='0',
               JCODEMUNCH_LOG_LEVEL='ERROR', JCODEMUNCH_MAX_FOLDER_FILES='2000')
    result = json.loads(run([executable, 'index', root, '--identity-mode', 'git' if root.name == 'express' else 'local', '--no-ai-summaries'], env=env))
    assert result['success'], result
    return env, result


def measure(client, args, expected, expected_sites, root, tool):
    started = time.perf_counter()
    reply = client.call(**args)
    milliseconds = (time.perf_counter() - started) * 1000
    grade = score(reply, expected, expected_sites, root, tool)
    result = reply['result']
    return dict(request=args, latency_ms=round(milliseconds, 3),
                response_text_tokens=sum(len(ENC.encode_ordinary(c['text'])) for c in result['content'] if c['type']=='text'),
                response_bytes=len(json.dumps(result, ensure_ascii=False, separators=(',',':')).encode()),
                result=consume(reply), **grade)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('jcm', type=Path)
    parser.add_argument('express', type=Path)
    parser.add_argument('scratch', type=Path)
    args = parser.parse_args()
    binary, jcm, express, scratch = (p.resolve() for p in (args.binary,args.jcm,args.express,args.scratch))
    assert version('tiktoken') == '0.14.0'
    assert run([jcm,'--version']).strip().endswith('1.108.473')
    assert run(['git','-C',express,'rev-parse','HEAD']).strip() == PIN
    assert not run(['git','-C',express,'status','--porcelain'])
    scratch.mkdir(parents=True, exist_ok=True)
    labels = json.loads((HERE / 'labels.json').read_text())
    records = []
    for case, label in labels.items():
        root = scratch / case
        assert not root.exists(), 'Use a fresh scratch directory'
        shutil.copytree(express if case=='express' else HERE/'heldout', root)
        # Git metadata is local scratch only; use the pinned public Express repo identifier.
        env, indexed = index(jcm, root, scratch/f'index-{case}')
        repo = indexed['repo']
        # Express uses the identical public request. Local fixture repo IDs are service-specific.
        shared = dict(symbol_id=label['symbol_id'],direction='callers',depth=1,format='json')
        clients = {'astrograph': Client([str(binary),'serve','--root',str(root)],root),
                   'jcodemunch': Client([str(jcm),'serve'],root,env)}
        try:
            # Prime first-use notices outside the timed response, as the matched benchmark requires.
            clients['jcodemunch'].call(**dict(repo=repo, **shared))
            for state in ('original','edited'):
                if state == 'edited':
                    path, before, after = label['edit']
                    file = root/path
                    data = file.read_bytes()
                    assert before.encode() in data
                    file.write_bytes(data.replace(before.encode(),after.encode(),1))
                    # Explicit public refresh in the same comparator process; Astrograph reads live.
                    refreshed = clients['jcodemunch'].call('index_folder',path=str(root),use_ai_summaries=False,incremental=True)
                    assert 'error' not in refreshed and not refreshed.get('result',{}).get('isError'), refreshed
                for tool, client in clients.items():
                    request = dict(repo=repo if tool=='jcodemunch' or case=='express' else str(root), **shared)
                    trials = [measure(client, request, label[state], label['sites'][state], root, tool) for _ in range(3)]
                    row = dict(case=case,state=state,tool=tool,index={k:indexed.get(k) for k in ('repo','file_count','symbol_count')},trials=trials)
                    records.append(row)
                    with (scratch/'observations.jsonl').open('a') as evidence:
                        evidence.write(json.dumps(row) + '\n')
        finally:
            for client in clients.values(): client.close()
    print(json.dumps(dict(base=run(['git','-C',ROOT,'rev-parse','HEAD']).strip(),
        host=dict(system=platform.system(),machine=platform.machine(),python=platform.python_version(),profile='debug'),
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),express=PIN,
        jcodemunch='1.108.473',tokenizer='tiktoken 0.14.0 cl100k_base',
        label_sha256=hashlib.sha256((HERE/'labels.json').read_bytes()).hexdigest(),records=records),indent=2))


if __name__ == '__main__':
    main()
