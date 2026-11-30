"""Bounded local API probe; no Codex sessions, source excerpts or answer-cost claims."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

import study
from selected_stdio import Stdio


def run(binary, original, edited):
    study.require(study.sha(binary.read_bytes()) == study.BINARY, 'binary differs from freeze')
    source_pins = study.verify_sources(original, edited)
    results = []
    for kind, root in (('original', original), ('edited', edited)):
        start = time.monotonic()
        with Stdio(binary, root, dict(os.environ, ASTROGRAPH_NO_CACHE='1')) as server:
            params = dict(mode='occurrences', query='beamDistance',
                          path='demos/birthday-house/inspection.tsx', limit=10, max_result_bytes=8192)
            rejected = None
            try:
                server.result('search_code', dict(params, include='demos/birthday-house/**'))
            except ValueError as failure:
                rejected = study.sha(str(failure).encode())
            study.require(rejected is not None, 'expected include/path rejection absent')
            response = server.result('search_code', params)
            rows = json.loads(response['content'][0]['text'])
            for row in rows:
                data = (root / row['path']).read_bytes()
                first, last = row['start_byte'], row['end_byte']
                study.require(0 <= first < last <= len(data) and
                              data[first:last] == row['excerpt'].encode() and
                              data[:first].count(b'\n')+1 == row['start_line'] and
                              data[:last-1].count(b'\n')+1 == row['end_line'], 'wrong source coordinates')
            release = next(fact for fact in study.tasks()['birthday-'+kind]['facts']
                           if fact['path'].endswith('/inspection.tsx') and fact['lines'] == [305, 311])
            covered = any(r['path'] == release['path'] and r['start_line'] <= release['lines'][0]
                          and r['end_line'] >= release['lines'][1] for r in rows)
            study.require(covered, 'corrected request did not recover release')
            edge = server.call('follow_import', dict(path=params['path'], name='beamDistance', max_result_bytes=8192))
            target = 'demos/birthday-house/' + ('projector-game.ts' if kind == 'edited' else 'game.ts')
            study.require(edge['status'] == 'resolved' and edge['destination']['path'] == target,
                          'wrong import destination')
            for endpoint in (edge['import'], edge['destination']):
                data = (root / endpoint['path']).read_bytes()
                study.require(data[endpoint['start_byte']:endpoint['end_byte']] == endpoint['excerpt'].encode(),
                              'wrong endpoint bytes')
            # Controlled citation mutation, not a generated answer or independent semantic vote.
            distance = next(f for f in study.tasks()['birthday-'+kind]['facts'] if f['expected'] == 'Distance')
            label = dict(format='claims', facts=[distance])
            control = dict(launched=True, process_status=0, timeout=False, protocol_verified=True,
                sources={target: (root / target).read_bytes().decode()})
            vote = dict(unsupported_material_claim=False, abstention='none',
                        facts={distance['id']: dict(correct=True, claims=[0])})
            for wrong_sibling in (False, True):
                first, last = (44, 50) if wrong_sibling else distance['lines']
                control['answer'] = json.dumps(dict(claims=[dict(text='Controlled distance claim.',
                    citations=[dict(path=target, start=first, end=last)])]))
                vote['answer_sha256'] = study.sha(control['answer'].encode())
                quality = study.grade(control, vote, label)
                study.require(quality['grounded'] is not wrong_sibling and quality['strict_format'],
                              'same-file sibling citation control failed')
            results.append(dict(source=kind, source_manifest=source_pins[kind], calls=3,
                rejected_include_path=True, rejection_sha256=rejected,
                corrected_request_release_covered=covered, occurrence_rows=len(rows),
                occurrence_result_bytes=len(json.dumps(response, ensure_ascii=False, separators=(',', ':')).encode()),
                correct_import_destination=True, seconds=time.monotonic()-start))
            results[-1]['same_file_sibling_rejected'] = True
    return dict(binary_sha256=study.BINARY, scope='local scripted API only; not a provider study',
                observations=results, fallback='Remove include when using occurrences with path; further retrieval and a real answer are still required.',
                unknown=['agent_adoption', 'complete_answer', 'provider_tokens', 'cost_per_grounded_success'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('binary', 'original', 'edited'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.binary.resolve(), args.original.resolve(), args.edited.resolve()), indent=2))
