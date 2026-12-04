"""Offline public-interface replay. Publishes source identities, never excerpts.

The breadth-first continuation walk is deterministic diagnostic work, not a
model-selected journey. Manual source-derived arguments are labeled separately.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from selected_stdio import Stdio
sys.path.insert(0,str(HERE.parent/'trace-held-out-controls'))
import rebuild_fixtures


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()


def evidence(value,root):
    spans=[]
    def visit(v):
        if isinstance(v,dict):
            if all(k in v for k in ('path','start_byte','end_byte','excerpt')):
                raw=(root/v['path']).read_bytes()
                start,end=v['start_byte'],v['end_byte']
                assert raw[start:end]==v['excerpt'].encode()
                assert v['start_line']==1+raw[:start].count(b'\n')
                assert v['end_line']==v['start_line']+raw[start:end].count(b'\n') or raw[end-1:end]==b'\n' and v['end_line']==v['start_line']+raw[start:end].count(b'\n')-1
                spans.append({k:v[k] for k in ('path','start_byte','end_byte','start_line','end_line')} | {'sha256':digest(raw[start:end])})
            for k,c in v.items():
                if k!='content': visit(c)
        elif isinstance(v,list):
            for c in v:visit(c)
    visit(value)
    if 'structuredContent' not in value:
        visit(json.loads(value['content'][0]['text']))
    return spans


def run(binary,root,args,prototype):
    env=dict(os.environ,ASTROGRAPH_CONTROL_SOURCE='1' if prototype else '0',ASTROGRAPH_NO_CACHE='1')
    records=[]
    with Stdio(str(binary),str(root),env) as server:
        def invoke(name,args,origin):
            result=server.result(name,args)
            spans=evidence(result,root)
            records.append(dict(name=name,arguments=args,origin=origin,result_sha256=digest(canonical(result)),spans=spans,
                                continuations=result.get('structuredContent',{}).get('continuations',[])))
            # Keep source only in memory. Public records retain hashes/ranges.
            for a in records[-1]['continuations']:
                for key in ('local_binding','source_use'):
                    if key in a:a[key]={k:v for k,v in a[key].items() if k!='excerpt'}
            return result
        first=invoke('search_code',args,'retained first request')
        queue=list(first.get('structuredContent',{}).get('continuations',[]))
        seen=set()
        for _ in range(24):
            if not queue:break
            action=queue.pop(0)['call']
            key=canonical(action)
            if key in seen:continue
            seen.add(key)
            result=invoke(action['name'],action['arguments'],'returned continuation')
            queue.extend(result.get('structuredContent',{}).get('continuations',[]))
        # Reproduce all frozen facts with source-derived, explicitly manual
        # arguments in both interfaces. These are not credited as adoption.
        is_bass='Browser' in args['query']
        query='Browser Instrument' if is_bass else 'Restart'
        discovery=invoke('search_code',{'query':query,'include':'**/*.tsx','limit':10},'manual visible words + existing TSX filter')
        component=next(h['path'] for h in discovery['structuredContent']['hits'] if h['path'].endswith('/index.tsx') and ('instrument' if is_bass else 'lander') in h['path'])
        # File chosen manually from returned hits; names are then read from
        # returned source, as in the retained successful diagnostic.
        for name in (('voices','pattern') if is_bass else ('Restart','phase','useFlight')):
            invoke('search_code',dict(query=name,mode='occurrences',path=component,limit=10),'manual source-derived literal + returned path')
        invoke('follow_import',dict(path=component,name='toggleStep' if is_bass else 'useFlight'),'manual source-derived import name + returned path')
    return records


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock',type=Path)
    parser.add_argument('prototype',type=Path)
    parser.add_argument('source',type=Path)
    args=parser.parse_args()
    labels=json.loads((HERE.parent/'trace-held-out-controls/source-labels.json').read_bytes())
    firsts=json.loads((HERE/'first-searches.json').read_bytes())
    historical=json.loads((HERE.parent/'trace-held-out-controls/observations.json').read_bytes())
    for first in firsts:
        retained=next(r for r in historical['rows'] if r['slot']==first['slot'])
        assert retained['transport']['trace_sha256']==first['trace_sha256']
    rows=[]
    for first in firsts:
        root=args.source/first['control']/first['version']
        case=labels['interactions'][first['control']]
        rebuild_fixtures.fixtures.trial.verify_source(root,first['version'],case)
        arms={name:run(binary.resolve(),root,first['arguments'],proto) for name,binary,proto in
              (('stock',args.stock,False),('prototype',args.prototype,True))}
        assert arms['stock'][0]['spans']==arms['prototype'][0]['spans']
        coverage={}
        for arm,calls in arms.items():
            spans=[s for c in calls for s in c['spans']]
            missing=[]
            for fact in case['tasks'][first['version']]:
                if not any(all(any(s['path']==fact['path'] and s['start_byte']<=a and s['end_byte']>=b for s in spans) for a,b in alt) for alt in fact['byte_alternatives']):missing.append(fact['id'])
            coverage[arm]=dict(facts=len(case['tasks'][first['version']]),missing=missing)
            assert not missing,(first['control'],arm,missing)
        rows.append(dict(control=first['control'],version=first['version'],first=first,arms=arms,coverage_including_manual=coverage))
    print(json.dumps(dict(provider_dispatches=0,scored=False,outcome='stopped',
                         binary_sha256={k:digest(v.read_bytes()) for k,v in [('stock',args.stock),('prototype',args.prototype)]},rows=rows),indent=2))


if __name__=='__main__':main()
