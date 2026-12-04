"""Offline replay of the retained Bass/original and Restart/edited limit failures.

Usage: limit_replay.py CANDIDATE BASELINE BASS_STAGES RESTART_STAGES
No provider dispatch or source writes. Private stages are read only.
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

STOCK = 'limit must be an integer from 1 to 10'
RETRY = STOCK + '; retry search_code with limit=10 and all other arguments unchanged'


def error(server, args, message):
    try:
        server.result('search_code', args)
    except ValueError as exc:
        result = exc.args[0]['error']
        assert result == {'code': -32602, 'message': message}, result
        return result
    raise AssertionError('Excessive limit was accepted')


def spans(value, root):
    if isinstance(value, dict):
        if {'path', 'start_byte', 'end_byte', 'excerpt'} <= value.keys():
            raw = (root / value['path']).read_bytes()
            start, end = value['start_byte'], value['end_byte']
            assert raw[start:end] == value['excerpt'].encode()
            assert value['start_line'] == 1 + raw[:start].count(b'\n')
            assert value['end_line'] == 1 + raw[:max(start, end - 1)].count(b'\n')
            yield {k:v for k,v in value.items() if k != 'excerpt'} | {'sha256':sha256(raw[start:end]).hexdigest()}
        else:
            for child in value.values():
                yield from spans(child, root)
    elif isinstance(value, list):
        for child in value:
            yield from spans(child, root)


def main():
    candidate, baseline, bass, restart = map(Path, sys.argv[1:])
    rows = []
    for private, interaction, variant, label in (
        (bass, 'browser-instrument', 'original', 'Bass'),
        (restart, 'lunar-lander', 'edited', 'Restart'),
    ):
        roster = json.loads((private / 'roster.json').read_bytes())
        plan, = [s for s in roster['slots'] if (s['interaction'], s['variant']) == (interaction, variant)]
        stage = private / plan['stage']
        root = stage / 'corpus'
        sys.path.insert(0, str(HERE.parent / 'trace-held-out-controls'))
        import rebuild_fixtures
        labels = json.loads((HERE.parent / 'trace-held-out-controls/source-labels.json').read_bytes())
        rebuild_fixtures.fixtures.trial.verify_source(root, variant, labels['interactions'][interaction])
        args = {'mode':'occurrences', 'path':f'demos/{interaction}/index.tsx',
                'query':'onClick', 'limit':20, 'max_result_bytes':16000}
        # Bind the replay to the retained argument record, not a new selected query.
        if label == 'Bass':
            retained = json.loads((HERE / 'observations.json').read_bytes())
            def calls(value):
                if isinstance(value, dict):
                    if value.get('arguments') == args:
                        yield value
                    for child in value.values():
                        yield from calls(child)
                elif isinstance(value, list):
                    for child in value:
                        yield from calls(child)
            call, = calls(retained)
            receipt = {'call_id':call['call_id'], 'record_sha256':sha256((HERE / 'observations.json').read_bytes()).hexdigest()}
        else:
            found = []
            for path in stage.glob('traces/*/payloads/*.json'):
                payload = json.loads(path.read_bytes())
                for item in payload.get('output_items', []):
                    if item.get('type') == 'function_call' and item.get('name') == 'search_code' and json.loads(item['arguments']) == args:
                        found.append({'call_id':item['call_id'], 'record_sha256':sha256(path.read_bytes()).hexdigest()})
            receipt, = found
        env = dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='1', ASTROGRAPH_NO_CACHE='1')
        with Stdio(str(baseline.resolve()), str(root), env) as server:
            original = error(server, args, STOCK)
        with Stdio(str(candidate.resolve()), str(root), dict(env, ASTROGRAPH_CONTROL_SOURCE='0')) as server:
            error(server, args, STOCK)
        corrected = dict(args, limit=10)
        assert [k for k in args if args[k] != corrected[k]] == ['limit']
        with Stdio(str(candidate.resolve()), str(root), env) as server:
            rejection = error(server, args, RETRY)
            response = server.result('search_code', corrected)
            source = response['structuredContent']
            assert source['hits'] and all(h['path'] == args['path'] for h in source['hits'])
            size = len(json.dumps(response, ensure_ascii=False, separators=(',', ':')).encode())
            assert size <= args['max_result_bytes']
            checked = list(spans(source, root))
            assert checked
            if label == 'Bass':
                action, = [a for a in source['continuations'] if a['call']['arguments']['name'] == 'toggleStep']
                resolved = server.call(action['call']['name'], action['call']['arguments'])
                assert resolved['status'] == 'resolved'
                imported = re.search(r"from ['\"](.+?)['\"]", resolved['import']['excerpt']).group(1)
                active = (Path(args['path']).parent / imported).with_suffix('.ts').as_posix()
                assert resolved['destination']['path'] == active
                checked.extend(spans(resolved, root))
            else:
                connections = [a['returned_object'] for a in source['continuations'] if 'returned_object' in a]
                assert connections
                active = 'demos/lunar-lander/use-paused-restart-flight.ts'
                assert any(c['return']['path'] == active and c['return']['excerpt'] == 'return { canvas, keys, touches, view, command };'
                           and './use-paused-restart-flight' in c['import']['excerpt'] for c in connections)
            budgets = []
            for fmt in ('json', 'compact', 'auto'):
                for budget in (320, 512, 1024, 4096, 16000):
                    bounded = server.result('search_code', dict(corrected, format=fmt, max_result_bytes=budget))
                    actual = len(json.dumps(bounded, ensure_ascii=False, separators=(',', ':')).encode())
                    assert actual <= budget
                    list(spans(bounded['structuredContent'], root))
                    budgets.append({'format':fmt, 'budget':budget, 'bytes':actual})
        rows.append({'control':label, 'variant':variant, 'manifest':plan['manifest'],
                     'retained_call':receipt, 'original_arguments':args, 'original_error':original,
                     'candidate_error':rejection, 'corrected_arguments':corrected,
                     'hit_count':len(source['hits']), 'result_bytes':size, 'active_source':active,
                     'spans':checked, 'budgets':budgets})
    print(json.dumps({'candidate_sha256':sha256(candidate.read_bytes()).hexdigest(),
                      'baseline_sha256':sha256(baseline.read_bytes()).hexdigest(),
                      'provider_dispatches':0, 'ordinary_recovery':None, 'rows':rows}, indent=2))


if __name__ == '__main__':
    main()
