"""Scripted active-return replay; no provider dispatch or adoption measurement.

Usage: hook_replay.py BINARY PRIVATE_STAGES
Reads the two frozen Restart corpora from the existing roster; writes no source.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from selected_stdio import Stdio


def check(endpoint, root):
    raw = (root / endpoint['path']).read_bytes()
    start, end = endpoint['start_byte'], endpoint['end_byte']
    assert raw[start:end] == endpoint['excerpt'].encode()
    assert endpoint['start_line'] == 1 + raw[:start].count(b'\n')
    assert endpoint['end_line'] == endpoint['start_line'] + raw[start:end].count(b'\n')
    return {k: v for k, v in endpoint.items() if k != 'excerpt'} | {
        'sha256': sha256(raw[start:end]).hexdigest()}


def main():
    binary, private = map(Path, sys.argv[1:])
    roster = json.loads((private / 'roster.json').read_bytes())
    plans = roster['slots']
    rows = []
    for plan in plans:
        if plan['interaction'] != 'lunar-lander':
            continue
        root = private / plan['stage'] / 'corpus'
        sys.path.insert(0, str(HERE.parent / 'trace-held-out-controls'))
        import rebuild_fixtures
        labels = json.loads((HERE.parent / 'trace-held-out-controls/source-labels.json').read_bytes())
        rebuild_fixtures.fixtures.trial.verify_source(root, plan['variant'], labels['interactions']['lunar-lander'])
        env = dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1', ASTROGRAPH_NO_CACHE='1')
        calls = []
        with Stdio(str(binary.resolve()), str(root), env) as server:
            # Visible control words, then a returned component path, then its offered call.
            args = {'query': 'Restart', 'include': '**/*.tsx', 'limit': 10}
            discovery = server.result('search_code', args)['structuredContent']
            calls.append({'name':'search_code', 'arguments':args})
            component = next(h for h in discovery['hits'] if 'onClick' in h['excerpt'] and 'Restart' in h['excerpt'])
            action = next(a['call'] for a in discovery['continuations'] if a['call']['arguments'].get('path') == component['path'])
            response = server.result(action['name'], action['arguments'])
            calls.append(action)
            match = re.search(r"(\w+)\.command\('restart'\)", component['excerpt'])
            receiver_byte = component['start_byte'] + len(component['excerpt'][:match.start()].encode())
            connection, restart_use = next(
                (candidate, use)
                for candidate in response['structuredContent']['continuations']
                if 'returned_object' in candidate
                for use in [candidate['source_use'], *candidate.get('additional_source_uses', [])]
                if (use['path'], use['start_byte'], use['excerpt']) == (component['path'], receiver_byte, match[1])
            )
            evidence = connection['returned_object']
            imported = re.search(r"from ['\"](.+?)['\"]", evidence['import']['excerpt']).group(1)
            expected = (Path(component['path']).parent / imported).with_suffix('.ts').as_posix()
            assert evidence['return']['path'] == expected
            assert evidence['return']['excerpt'] == 'return { canvas, keys, touches, view, command };', evidence
            assert connection['call']['arguments']['name'] in connection['local_binding']['excerpt']
            spans = [check(e, root) for e in (restart_use, connection['local_binding'], evidence['import'], evidence['return'])]
            # Replay the use-site lookup selected by the edited ordinary session.
            direct = server.call(connection['call']['name'], connection['call']['arguments'])
            assert direct['returned_object'] == evidence
            assert direct['use_site']['path'] == component['path']
            assert direct['use_site']['start_line'] == connection['local_binding']['start_line']
            calls.append(connection['call'])
            shifted = dict(evidence['return'], start_byte=evidence['return']['start_byte'] + 1)
            try:
                check(shifted, root)
            except AssertionError:
                pass
            else:
                raise AssertionError('Coordinate checker accepted shifted evidence')
            # The edited tree keeps an identical inactive return. Identity must follow the import.
            if plan['variant'] == 'edited':
                inactive = root / Path(expected).parent / 'use-flight.ts'
                assert evidence['return']['excerpt'].encode() in inactive.read_bytes()
                assert inactive != root / expected
            for budget in (320, 512, 1024, 4096):
                bounded = server.result(action['name'], dict(action['arguments'], max_result_bytes=budget))
                assert len(json.dumps(bounded, ensure_ascii=False, separators=(',', ':')).encode()) <= budget
            rows.append({'variant': plan['variant'], 'source_manifest':plan['manifest'], 'calls':calls, 'spans':spans,
                         'result_bytes':len(json.dumps(response,ensure_ascii=False,separators=(',',':')).encode())})
    assert {r['variant'] for r in rows} == {'original', 'edited'}
    print(json.dumps({'binary_sha256':sha256(binary.read_bytes()).hexdigest(),
                      'provider_dispatches':0, 'natural_adoption':None, 'matched_cost':None, 'rows':rows}, indent=2))


if __name__ == '__main__':
    main()
