"""Prepare blinded source grading or rebuild sanitized records from private receipts."""
import argparse
import json
from pathlib import Path
import secrets
import re
import sys

# The historical native collector uses a top-level import; bind its canonical
# package before loading the scoped source grader, also named replay.py.
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from benchmarks import native_trial, visible_tokens
sys.modules.setdefault('native_trial', native_trial)
sys.modules.setdefault('visible_tokens', visible_tokens)

import capture_replication as capture
import study_collect as previous


def blind(private):
    manifest = capture.read(capture.HERE / 'manifest.json')
    directory = private/'blind'
    directory.mkdir(mode=0o700)
    ids={str(slot['slot']):secrets.token_hex(12) for slot in manifest['roster']}
    capture.write(private/'blind-map.json', ids)
    answers={}
    for slot, opaque in ids.items():
        path=private/'roster'/f'slot-{slot}'/'answer'
        answer=path.read_text() if path.is_file() else ''
        answers[opaque]={'answer':answer, 'answer_sha256':capture.sha(answer.encode())}
    prompt, oracle, sources = capture.source.load_evidence()
    capture.write(directory/'answers.json',dict(sorted(answers.items())))
    capture.write(directory/'rubric.json',capture.source.frozen_label())
    capture.write(directory/'sources.json',{f['path']:sources[key] for key,f in oracle['files'].items()})


def audit_calls(directory, manifest):
    # Only classify the read commands actually supported by this replay.
    # Unrecognized shell syntax remains unknown rather than being interpreted.
    allowed = {f'nl -ba {path}' for path in manifest['source_files']}
    shell = 0
    calls = 0
    try:
        bundle, = (directory/'traces').glob('trace-*')
        for line in (bundle/'trace.jsonl').read_bytes().splitlines():
            event = json.loads(line)['payload']
            if event['type'] != 'tool_call_started':
                continue
            item = previous.checked_payload(bundle,event['invocation_payload'],'tool_invocation')
            name = item.get('tool_name')
            args = json.loads(item['payload']['arguments'])
            calls += 1
            if item.get('tool_namespace')=='mcp__astrograph' and name in ('search_code','read_selected'):
                continue
            commands = re.split(r'\s*(?:&&|;)\s*', args.get('cmd','').strip())
            if name!='exec_command' or args.get('workdir') not in (None,'.',str(directory/'corpus')) or any(c not in allowed for c in commands):
                raise ValueError('unverified command or working directory')
            shell += 1
        if not calls:
            raise ValueError('no tool evidence')
        return {'scope':'only_corpus','writes':False,'immutable':capture.files_match(directory/'corpus',manifest['source_files']),
                'native_fallback_observed':shell>0}
    except (ValueError,KeyError,TypeError,OSError):
        return {'scope':'unknown','writes':None,'immutable':None,'native_fallback_observed':None}


def collect(private,encoder):
    manifest = capture.read(capture.HERE/'manifest.json')
    ids=capture.read(private/'blind-map.json')
    rows=[]
    for slot in manifest['roster']:
        n=slot['slot']
        directory=private/'roster'/f'slot-{n}'
        path=directory/'launch.json'
        audit=audit_calls(directory,manifest)
        row=dict(**slot,blind=ids[str(n)],launched=path.is_file(),answer='',process_status=None,timeout=None,
                 seconds=None,load=None,load_after=None,requests=None,calls=None,portable=None,presentation=None,
                 searches=None,inventory=None,source_audit=audit,usage_observations=[],final_usage_observed=False,
                 event_stream_complete=False,normalized_tokens=None,files_verified=False)
        if path.is_file():
            launch=capture.read(path)
            setting,=(item for item in launch['argv'] if item.startswith('mcp_servers.astrograph.command='))
            interpreter=Path(json.loads(setting.split('=',1)[1]))
            if (launch['argv']!=capture.command(slot['arm'],directory,private/'astrograph',interpreter,manifest)
                or capture.sha(interpreter.read_bytes())!=manifest['interpreter_sha256']
                or launch['manifest_sha256']!=capture.sha((capture.HERE/'manifest.json').read_bytes())
                or launch['corpus_archive_sha256']!=manifest['source_digest']
                or launch['slot']!=n or launch.get('scope_probe') is not True):
                raise ValueError('changed private launch receipt')
            for key in ('load','host','client_sha256','corpus_archive_sha256','manifest_sha256'):
                row[key]=launch[key]
            row['argv_matches_freeze']=True
            row['source_digest']=launch['corpus_archive_sha256']
        if (directory/'answer').is_file():
            row['answer']=(directory/'answer').read_text()
        if (directory/'exit.json').is_file():
            row.update(capture.read(directory/'exit.json'))
            if row['files_verified']!=capture.files_match(directory/'corpus',manifest['source_files']):
                raise ValueError('source receipt differs')
            trial=previous.native_trial.summary('codex',dict(id='zustand',revision=manifest['revision']),n,directory,
                                                row['process_status'],row['seconds'],manifest['client'])
            for key in ('usage_observations','final_usage_observed','event_stream_complete','normalized_tokens'):
                row[key]=trial[key]
        if (directory/'inventory.jsonl').is_file():
            row['inventory']=[json.loads(line) for line in (directory/'inventory.jsonl').read_bytes().splitlines()]
        if (directory/'traces').is_dir():
            try:
                row['requests'],row['calls'],row['portable'],_=previous.prior_collect.observations(directory,encoder)
                row['presentation'],row['searches']=previous.discoveries_and_calls(directory/'traces',encoder)
            except (ValueError,KeyError,TypeError,OSError):
                row['trace_error']='missing or malformed trace'
        rows.append(row)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['blind','collect','verify'])
    parser.add_argument('private',type=Path)
    opts=parser.parse_args()
    private=opts.private.resolve()
    if opts.action=='blind':
        blind(private)
        return
    import tiktoken
    from importlib.metadata import version
    if version('tiktoken')!='0.14.0':
        raise ValueError('requires pinned tiktoken 0.14.0')
    rows=collect(private,tiktoken.get_encoding('o200k_base'))
    target=capture.HERE/'observations.json'
    if opts.action=='collect':
        capture.write(target,rows)
    elif capture.read(target)!=rows:
        raise ValueError('private and public observations differ')
    else:
        print('Verified',len(rows),'private attempt receipts against public observations.')


if __name__=='__main__':
    main()
