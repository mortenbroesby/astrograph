"""Label-guided retrieval diagnostic, not a fresh-client qualification attempt."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import qualification as q

sys.path.insert(0, str(q.ROOT / 'benchmarks'))
from selected_stdio import Stdio


def exact(root, row):
    path = (root / row['path']).resolve()
    q.require(path.is_relative_to(root), 'retrieval escaped source root')
    raw = path.read_bytes()
    start, end = row['start_byte'], row['end_byte']
    q.require(0 <= start < end <= len(raw), 'invalid byte coordinates')
    q.require(raw[start:end] == row['excerpt'].encode(), 'wrong live excerpt')
    q.require(raw[:start].count(b'\n') + 1 == row['start_line'], 'wrong start line')
    q.require(raw[:end-1].count(b'\n') + 1 == row['end_line'], 'wrong end line')


def missing_facts(rows, facts):
    covered = {}
    for row in rows:
        covered.setdefault(row['path'], set()).update(range(row['start_line'], row['end_line']+1))
    return [fact['id'] for fact in facts
        if not any(all(set(range(a,b+1)) <= covered.get(fact['path'], set()) for a,b in spans)
                   for spans in fact['alternatives'])]


def replay(fixture, binary, occurrence_only=False):
    frozen = q.read(q.HERE / 'freeze.json')
    q.require(q.freeze(fixture, binary) == frozen, 'changed prospective inputs')
    summaries = []
    for variant in ('original', 'edited'):
        root = (fixture / variant).resolve()
        q.verify_source(root, variant, frozen)
        rows, operations = [], []
        active = 'game.ts' if variant == 'original' else 'projector-game.ts'
        queries = {
            'index.tsx': ['perform', 'useHouseRound', 'HouseDialogs', 'Overlays', 'Inspection'],
            'inspection.tsx': ['Lantern', 'inserted', 'Release the light', 'miss', 'perform'],
            'use-house-round.ts': ['perform', 'commit', 'setGame', 'act'],
            active: ['beamDistance', 'inserted', 'revealed', 'act'],
        }
        with Stdio(str(binary), str(root), dict(os.environ, ASTROGRAPH_NO_CACHE='1')) as server:
            for path, name in [('inspection.tsx', 'beamDistance'), ('use-house-round.ts', 'act')]:
                result = server.result('follow_import', dict(path=q.PREFIX+path, name=name,
                                                            max_result_bytes=8192))
                body = json.loads(result['content'][0]['text'])
                q.require(body['status'] == 'resolved', 'unresolved active import')
                q.require(body['destination']['path'] == q.PREFIX+active, 'inactive destination')
                endpoints = [body['import'], body['destination']]
                for endpoint in endpoints:
                    exact(root, endpoint)
                rows.extend(endpoints)
                operations.append(dict(tool='follow_import', path=q.PREFIX+path, name=name,
                                       destination=body['destination']['path']))
            for path, terms in queries.items():
                for query in terms:
                    args = dict(mode='occurrences', path=q.PREFIX+path, query=query,
                                limit=10, max_result_bytes=8192)
                    result = server.result('search_code', args)
                    raw = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()
                    q.require(len(raw) <= 8192, 'serialized response exceeds budget')
                    hits = json.loads(result['content'][0]['text'])
                    for hit in hits:
                        exact(root, hit)
                    rows.extend(hits)
                    operations.append(dict(tool='search_code', arguments=args, rows=len(hits),
                        serialized_result_bytes=len(raw),
                        metadata={key: value for key, value in result.get('structuredContent', {}).items()
                                  if key in ('source_coverage', 'occurrences_omitted', 'budget_truncated')}))
            initial_missing = missing_facts(rows, frozen['tasks'][variant])
            # Narrow expansion of the two demonstrated omissions, in the same server.
            for path, name in ([] if occurrence_only else [
                    ('use-house-round.ts', 'useHouseRound'),
                    ('inspection.tsx', 'aimingMessage')]):
                selections = server.call('search_code', dict(mode='selections', query=name,
                    include=q.PREFIX+path, limit=1, max_result_bytes=8192))
                q.require(len(selections) == 1, 'missing or nonunique selected declaration')
                operations.append(dict(tool='search_code', mode='selections', query=name,
                                       include=q.PREFIX+path, rows=1))
                row = server.call('read_selected', dict(handle=selections[0]['handle']))
                q.require(row['status'] == 'current', 'stale selected declaration')
                q.require(row['path'] == q.PREFIX+path, 'wrong selected path')
                exact(root, row)
                rows.append(row)
                operations.append(dict(tool='read_selected', path=row['path'], status=row['status']))
        missing = missing_facts(rows, frozen['tasks'][variant])
        summaries.append(dict(variant=variant, active=active, exact_live_rows=len(rows),
                              initial_missing_facts=initial_missing,
                              missing_facts=missing, operations=operations))
    if occurrence_only:
        return dict(kind='occurrence-only diagnostic against final frozen rubric',
                    freeze_sha256=q.sha(q.HERE/'freeze.json'),
                    source_and_coordinates_authenticated=True,
                    retrieval=[dict(variant=s['variant'], active=s['active'],
                        facts=len(frozen['tasks'][s['variant']]),
                        calls=len(s['operations']), exact_live_rows=s['exact_live_rows'],
                        missing_facts=s['missing_facts'],
                        operations_sha256=hashlib.sha256(json.dumps(s['operations'],
                            sort_keys=True, separators=(',', ':')).encode()).hexdigest())
                        for s in summaries], fresh_model_sessions=0, qualified=False)
    rules = subprocess.run(['node', str(q.HERE/'rules.mjs'), str(fixture)],
                           capture_output=True, text=True, timeout=30, check=True)
    return dict(kind='scripted label-guided diagnostic', freeze_sha256=q.sha(q.HERE/'freeze.json'),
                source_and_coordinates_authenticated=True, retrieval=summaries,
                rules=json.loads(rules.stdout), fresh_model_sessions=0, qualified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--occurrence-only', action='store_true',
                        help='Replay the two imports and 18 occurrence queries, without selected reads.')
    args = parser.parse_args()
    print(json.dumps(replay(args.fixture.resolve(), args.binary.resolve(), args.occurrence_only), indent=2))
