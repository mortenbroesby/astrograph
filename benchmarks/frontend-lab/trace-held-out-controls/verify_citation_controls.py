"""Rehearse the source rubric on exact before-and-after answer bytes."""
import json
from pathlib import Path
import sys
import shared_inputs  # noqa: F401
import citation_controls as citations

def split_lines(fact, choice=0):
    return [(line,line) for start,end in fact['alternatives'][choice] for line in range(start,end+1)]

def assess(root, case, variant, substitutions, expected_missing):
    result=citations.observation(root, case, variant, substitutions)
    if result['coverage'] != (not expected_missing) or set(result['missing'])!=set(expected_missing):
        raise ValueError(f'Unexpected control judgment: {result}')
    return result

def run(root, labels):
    rows=[]
    for name,case in labels['interactions'].items():
        original={fact['id']:fact for fact in case['tasks']['original']}
        for variant,facts in case['tasks'].items():
            checkout=root/name/variant
            citations.trial.verify_source(checkout,variant,case)
            full={fact['id']:(fact['path'],split_lines(fact)) for fact in facts}
            positive=assess(checkout,case,variant,full,[])
            omitted={}
            uncited={}
            alternatives={}
            wrong={}
            for fact in facts:
                key=fact['id']
                lines={l for alt in fact['alternatives'] for start,end in alt for l in range(start,end+1)}
                unused=next(l for l in range(1,len((checkout/fact['path']).read_bytes().splitlines())+1) if l not in lines)
                omitted[key]=assess(checkout,case,variant,full|{key:(fact['path'],[(unused,unused)])},[key])
                blank=full|{key:(fact['path'],[])}
                raw,claims,_=citations.answer(facts,blank)
                try:
                    citations.project(raw,claims,checkout)
                except ValueError as error:
                    if str(error)!='Claim has no supported citation syntax':
                        raise
                    uncited[key]=dict(answer_sha256=citations.trial.digest(raw),rejection=str(error))
                else:
                    raise ValueError('Uncited material claim accepted')
                for i in range(1,len(fact['alternatives'])):
                    alternatives[f'{key}:{i}']=assess(checkout,case,variant,full|{key:(fact['path'],split_lines(fact,i))},[])
                if fact['path']!=original[key]['path']:
                    wrong[key]=(original[key]['path'],split_lines(original[key]))
            stale=assess(checkout,case,variant,full|wrong,wrong) if wrong else None
            if (variant=='edited')!=bool(stale):
                raise ValueError('Inactive target control requires a retained obsolete implementation')
            rows.append(dict(control=name,variant=variant,positive=positive,omissions=omitted,uncited=uncited,
                             alternatives=alternatives,inactive=stale,question_sha256=citations.trial.digest(case['question'].encode())))
    return rows

if __name__=='__main__':
    source,labels=map(Path,sys.argv[1:])
    print(json.dumps(dict(scored=False,provider_dispatches=0,labels_sha256=citations.trial.sha(labels),
                          rows=run(source,json.loads(labels.read_bytes()))),indent=2))
