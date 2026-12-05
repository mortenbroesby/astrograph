"""Exercise the retained failing developer action with the pinned native adapter; no dispatch."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import subprocess

from attribution import HERE, STUDY, read, sha, blob, walk
sys.path.insert(0, str(STUDY.parents[1]))
from selected_stdio import Stdio

STOCK = 'limit must be an integer from 1 to 10'
RETRY = STOCK + '; retry search_code with limit=10 and all other arguments unchanged'


def rejected(server, args, expected):
    try:
        server.result('search_code', args)
    except ValueError as exc:
        assert exc.args[0]['error'] == dict(code=-32602, message=expected)
    else:
        raise AssertionError('over-limit request accepted')


def exercise(inputs):
    config = read(inputs)['limit_experiment']
    root = Path(config['root'])
    roster = read(root / 'roster.json')
    retained = read(HERE / 'records.json')['records']
    binary = root / 'prototype'
    assert sha(binary.read_bytes()) == read(STUDY / 'limit-sessions.json')['binary_sha256']
    assert sha((root/'roster.json').read_bytes()) == config['roster_sha256']
    results = []
    for slot in roster['slots']:
        corpus = root / slot['stage'] / 'corpus'
        inventory = {}
        for path in corpus.rglob('*'):
            relative = path.relative_to(corpus)
            if '.git' in relative.parts:
                continue
            assert not path.is_symlink(), 'fixture symlink'
            if path.is_file():
                inventory[relative.as_posix()] = blob(path.read_bytes())
        assert len(inventory)==slot['manifest']['files']
        assert sha(json.dumps(inventory,sort_keys=True).encode())==slot['manifest']['manifest_sha256']
        record = next(r for r in retained if r['slot']==slot['slot'])
        searches = [c['arguments'] for c in record['receipts'] if c.get('arguments',{}).get('mode')=='occurrences']
        args, corrected = searches
        assert args['limit']==20 and corrected==dict(args,limit=10)
        env = dict(os.environ, ASTROGRAPH_CONTROL_SOURCE='0', ASTROGRAPH_NO_CACHE='1')
        with Stdio(str(binary), str(corpus), env) as server:
            rejected(server, args, STOCK)
        env['ASTROGRAPH_CONTROL_SOURCE'] = '1'
        with Stdio(str(binary), str(corpus), env) as server:
            rejected(server, args, RETRY)
            result = server.result('search_code', corrected)
            value = result['structuredContent']
            spans = []
            for field, span in walk(value):
                if {'path','start_byte','end_byte','excerpt'} <= span.keys():
                    source = (corpus/span['path']).read_bytes()
                    assert source[span['start_byte']:span['end_byte']] == span['excerpt'].encode()
                    spans.append(dict(path=span['path'],start=span['start_line'],end=span['end_line'],field=field))
            if slot['interaction'] == 'lunar-lander':
                assert any(s['path']=='demos/lunar-lander/use-paused-restart-flight.ts' and s['start']==s['end']==116 for s in spans)
                assert any('additional_source_uses' in s['field'] and s['start']==112 for s in spans)
            results.append(dict(slot=slot['slot'], condition=slot['condition'], variant=slot['variant'],
                error_code=-32602, changed_arguments=['limit'], recovery=True, hits=len(value['hits']),
                result_bytes=len(json.dumps(result,ensure_ascii=False,separators=(',',':')).encode()),
                exact_source_spans_checked=len(spans)))
    return dict(binary_sha256=sha(binary.read_bytes()), provider_dispatches=0, rows=results,
                limitation='Retained request replay, not a new ordinary session or answer repair.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs',type=Path)
    parser.add_argument('--budget-check', action='store_true')
    args=parser.parse_args()
    if args.budget_check:
        config = read(args.inputs)['limit_experiment']
        binary = Path(config['root'])/'prototype'
        assert sha(binary.read_bytes()) == read(STUDY/'limit-sessions.json')['binary_sha256']
        command = ['python3', '-B', '-X', 'utf8', 'rust/tests/worktrees.py', str(binary), '-v', '-k', 'test_serialized_result_budget']
        with tempfile.TemporaryDirectory() as scratch:
            completed = subprocess.run(command, env=dict(os.environ, TMPDIR=scratch, ASTROGRAPH_NO_CACHE='1'),
                                       capture_output=True, text=True)
            print(completed.stderr, end='')
            assert completed.returncode == 0 and 'Ran 1 test' in completed.stderr
        sys.exit(completed.returncode)
    result=exercise(args.inputs)
    assert result == read(HERE/'action-results.json'), 'retained action measurements changed'
    print(json.dumps(result,indent=2))
