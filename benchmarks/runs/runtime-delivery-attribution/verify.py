"""Verify eight frozen #284 records and the optional attribution from private inputs."""
import argparse
import collections
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PUBLIC=ROOT/'benchmarks/zustand-heldout/limit-description/observations.json'


def check(matches,message):
    if not matches:
        raise ValueError(message)


def controls(bundle):
    """Exercise an unsafe reference and a missing visible delivery entirely read-only."""
    from benchmarks import visible_tokens
    from benchmarks.runtime_delivery_attribution import Attribution
    state=Attribution(bundle)
    state.parents['parent']=2
    state.observe(dict(type='tool_call_started',tool_call_id='operation',model_visible_call_id='parent',
                       invocation_payload={'path':'../PRIVATE-CONTENT','raw_payload_id':'raw_payload:1',
                                           'kind':{'type':'tool_invocation'}}),1)
    report=state.finish({'parent':{'call':1,'request':1,'deliveries':[]}},set())
    check(report['operations']['unknown']==1 and report['outcomes']['unknown']==1
          and report['groups']['unknown']['delivered_tokens'] is None
          and report['starts_before_parent']==1 and 'PRIVATE-CONTENT' not in json.dumps(report),
          'unverified raw payload or missing delivery misclassified')
    return 'unsafe invocation, unknown terminal status and missing delivery withheld'


def verify(roster):
    sys.path.insert(0,str(ROOT))
    from benchmarks import visible_tokens, runtime_delivery_attribution
    import tiktoken
    check(version('tiktoken')==visible_tokens.TOKENIZER_VERSION,'wrong tokenizer version')
    encoder=tiktoken.get_encoding(visible_tokens.ENCODING)
    count=lambda text:len(encoder.encode_ordinary(text))
    check(hashlib.sha256(Path(visible_tokens.__file__).read_bytes()).hexdigest()==
          '44aa3a3df16058f4e893d6ede7da80273a6368e298ecfd1b3b7f92f30f3667b9',
          'changed historical portable implementation')
    expected=json.loads((HERE/'expected.json').read_bytes())
    raw=PUBLIC.read_bytes()
    check(hashlib.sha256(raw).hexdigest()==expected['observations_sha256'],'changed historical public input')
    records=json.loads(raw)
    check(len(records)==len(expected['slots'])==8,'incomplete frozen roster')
    arms={}; early=0; runtime=collections.Counter(); operations=collections.Counter()
    for row,slot in zip(records,expected['slots']):
        check((row['slot'],row['arm'])==(slot['slot'],slot['arm']),'different schedule')
        folder=roster/f"slot-{row['slot']}"/'traces'
        old=visible_tokens.measure(folder,count)
        original={k:v for k,v in row['portable'].items() if k not in ('tokenizer','tokenizer_version','encoding')}
        check(old==original and old['evidence_sha256']==slot['historical_evidence_sha256'],'changed original replay')
        extended=runtime_delivery_attribution.measure(folder,count)
        attr=extended.pop('runtime_attribution')
        check(extended==old,'optional attribution changed original fields')
        arm=arms.setdefault(row['arm'],{})
        for name, frozen in slot['groups'].items():
            now=attr['groups'][name]
            summary={'calls':now['parents'],'deliveries':now['deliveries'],'portable_result_tokens':now['delivered_tokens']}
            check(summary==frozen and not now['partial'],'group differs from independent projection')
            for key,value in summary.items():
                group=arm.setdefault(name,{})
                group[key]=group.get(key,0)+value
        op=slot['operation_counts']
        counts={'search':op.get('astrograph.search_code',0),'read':op.get('astrograph.read_selected',0),
                'shell':op.get('shell.exec_command',0)+op.get('shell.write_stdin',0),'unknown':0}
        check(attr['operations']==counts,'different runtime operation counts')
        check(attr['outcomes']=={k:slot['terminal_status'].get(k,0) for k in ('completed','failed','unknown')},
              'different runtime outcome counts')
        check(attr['starts_before_parent']==slot['starts_before_parent'] and attr['unresolved_operations']==0,
              'different join coverage or order')
        check(sum(v['delivered_tokens'] for v in attr['groups'].values())==
              sum(c['observed_result_tokens'] for c in old['calls']),'delivery token reconciliation failed')
        early+=attr['starts_before_parent']; runtime.update(attr['outcomes']); operations.update(attr['operations'])
    check(arms==expected['arms'],'arm totals differ')
    return {'version':1,'original_records_verified':len(records),'groups':arms,'starts_before_parent':early,
            'operations':dict(operations),'runtime_outcomes':dict(runtime),
            'synthetic_control':controls(roster)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    opts=parser.add_mutually_exclusive_group(required=True)
    opts.add_argument('--roster',type=Path);opts.add_argument('--prepared',type=Path)
    args=parser.parse_args()
    if args.prepared:
        inv=json.loads(args.prepared.read_bytes())
        cache=Path(inv['TIKTOKEN_CACHE_DIR'])
        check(hashlib.sha256((cache/'fb374d419588a4632f3f557e76b4b70aebbca790').read_bytes()).hexdigest()==
              '446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d','wrong o200k_base vocabulary')
        result=subprocess.run([inv['python'],'-B','-O',str(Path(__file__).resolve()),'--roster',inv['roster']],
                              env={**os.environ,'TIKTOKEN_CACHE_DIR':str(cache)})
        raise SystemExit(result.returncode)
    print(json.dumps(verify(args.roster),indent=2))
