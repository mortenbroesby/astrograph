"""Read-only source, launch, usage and visible-treatment verification without tokenizer or network."""
import argparse
import json
from pathlib import Path

from collect_replication import audit_calls, capture, previous


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(private):
    private = private.resolve()
    manifest = capture.read(capture.HERE/'manifest.json')
    rows = capture.read(capture.HERE/'observations.json')
    require(capture.sha((private/'astrograph').read_bytes())==manifest['release_sha256'], 'changed release')
    require(capture.sha((capture.initial.HERE/'proxy.py').read_bytes())==manifest['adapter_sha256'], 'changed proxy')
    require(len(rows)==len(manifest['roster'])==8,'incomplete verification roster')
    for slot, row in zip(manifest['roster'],rows):
        number = slot['slot']
        directory = private/'roster'/f'slot-{number}'
        launch = capture.read(directory/'launch.json')
        receipt = capture.read(directory/'exit.json')
        require(all(row[k]==v for k,v in slot.items()),'changed slot')
        require(all(row[k]==receipt[k] for k in ('seconds','process_status','timeout','load_after','files_verified')),
                'changed process receipt')
        require(row['load']==launch['load'] and row['source_digest']==launch['corpus_archive_sha256']==manifest['source_digest']
                and launch['scope_probe'] is True and capture.files_match(directory/'corpus',manifest['source_files']),
                'changed source or scope receipt')
        setting,=(v for v in launch['argv'] if v.startswith('mcp_servers.astrograph.command='))
        interpreter=Path(json.loads(setting.split('=',1)[1]))
        require(capture.sha(interpreter.read_bytes())==manifest['interpreter_sha256']
                and launch['argv']==capture.command(slot['arm'],directory,private/'astrograph',interpreter,manifest)
                and launch['manifest_sha256']==capture.sha((capture.HERE/'manifest.json').read_bytes()),'changed protocol')
        require((directory/'answer').read_text()==row['answer'],'changed real answer')
        trial=previous.native_trial.summary('codex',{'id':'zustand','revision':manifest['revision']},number,directory,
                                            receipt['process_status'],receipt['seconds'],manifest['client'])
        require(all(row[k]==trial[k] for k in ('normalized_tokens','usage_observations','final_usage_observed','event_stream_complete')),
                'changed private provider evidence')
        require(audit_calls(directory,manifest)==row['source_audit'],'changed source call audit')
        presentation, searches=previous.discoveries_and_calls(directory/'traces',None)
        expected=[{**item,'description_tokens':None} for item in row['presentation']]
        require(presentation==expected and searches==row['searches'],'changed actual model-visible treatment')
    return {'verified_private_slots':len(rows), 'checks':['release and adapter','source-only scope','original answers',
            'exact command and process costs','actual provider usage','model-visible descriptions and searches'],
            'portable_token_counts':'verified separately by collect_replication.py verify with the pinned tokenizer'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private',type=Path)
    print(json.dumps(verify(parser.parse_args().private),indent=2))
