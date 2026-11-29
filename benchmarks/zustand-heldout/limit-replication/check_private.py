"""Read-only source, launch, usage and visible-treatment verification without tokenizer or network."""
import argparse
import json
import subprocess
from pathlib import Path

from collect_replication import audit_calls, capture, previous


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(['git', *args])


def verify(private):
    private = private.resolve()
    manifest = capture.read(capture.HERE/'manifest.json')
    rows = capture.read(capture.HERE/'observations.json')
    freeze_commit = '33c4241fddba6be16a96c55c7199b2632fa7f516'
    base = 'benchmarks/zustand-heldout/'
    for name in ('manifest.json', 'capture_replication.py'):
        require(git('show', f'{freeze_commit}:{base}limit-replication/{name}') ==
                (capture.HERE/name).read_bytes(), 'changed prelaunch ' + name)
    prior = git('show', f"{manifest['prior_study']}:{base}limit-description/manifest.json")
    require(prior == (capture.initial.HERE/'manifest.json').read_bytes(), 'changed prior manifest')
    old = json.loads(prior)
    for key in ('client', 'model', 'reasoning', 'deadline_seconds', 'configured_context',
                'max_launches', 'token_limit', 'money_limit', 'adapter_sha256', 'release_sha256'):
        require(manifest[key] == old[key], 'changed prior pin: ' + key)
    require(capture.sha((capture.HERE/'capture_replication.py').read_bytes()) == manifest['launcher_sha256'], 'changed launcher')
    frozen_time = int(git('show', '-s', '--format=%ct', freeze_commit)) * 1000
    _, oracle, sources = capture.source.load_evidence()
    source_bytes = {oracle['files'][key]['path']: sources[key].encode() for key in oracle['views']['sufficient']['files']}
    grades = capture.read(capture.HERE/'grades.json')
    canonical = json.dumps(grades, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    require(capture.sha(canonical) == 'ccc147086f062ef0b5354e559008f6ae282a1ee2b06dd6460b8cdc066879cb0b', 'changed blind grades')
    ids = capture.read(private/'blind-map.json')
    blind_answers = capture.read(private/'blind/answers.json')
    require(set(ids.values()) == set(blind_answers) == set(grades) and len(ids) == len(set(ids.values())) == 8,
            'changed blind roster')
    require(capture.sha((private/'astrograph').read_bytes())==manifest['release_sha256'], 'changed release')
    require(capture.sha((capture.initial.HERE/'proxy.py').read_bytes())==manifest['adapter_sha256'], 'changed proxy')
    require(len(rows)==len(manifest['roster'])==8,'incomplete verification roster')
    previous_end = frozen_time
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
        require(all((directory/'corpus'/path).read_bytes() == data for path, data in source_bytes.items()),
                'corpus differs from authenticated source bytes')
        require(launch['client_sha256'] == row['client_sha256'] == manifest['client_sha256'] and
                launch['slot'] == number, 'changed client or slot identity')
        blind = ids[str(number)]
        answer = row['answer']
        require(row['blind'] == blind and blind_answers[blind] == {'answer': answer, 'answer_sha256': capture.sha(answer.encode())}
                and grades[blind]['answer_sha256'] == capture.sha(answer.encode()), 'changed blind input answer')
        bundle, = (directory/'traces').glob('trace-*')
        events = [json.loads(line) for line in (bundle/'trace.jsonl').read_bytes().splitlines()]
        times = [e['wall_time_unix_ms'] for e in events]
        require(times and min(times) > previous_end, 'trace predates freeze or prior slot')
        previous_end = max(times)
        requests = []
        for event in events:
            payload = event['payload']
            if payload['type'] == 'inference_started':
                request = previous.checked_payload(bundle, payload['request_payload'], 'inference_request')
                requests.append({'model': request.get('model'), 'effort': request.get('reasoning', {}).get('effort')})
        require(requests == row['requests'] and all(r == {'model': manifest['model'], 'effort': manifest['reasoning']} for r in requests),
                'changed raw client requests')
        inventory = [json.loads(line) for line in (directory/'inventory.jsonl').read_bytes().splitlines()]
        require(inventory == row['inventory'], 'changed proxy inventory')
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
            'prelaunch Git freeze and trace times','blind grades and input answers','raw requests and inventory',
            'exact command and process costs','actual provider usage','model-visible descriptions and searches'],
            'portable_token_counts':'verified separately by collect_replication.py verify with the pinned tokenizer'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private',type=Path)
    print(json.dumps(verify(parser.parse_args().private),indent=2))
