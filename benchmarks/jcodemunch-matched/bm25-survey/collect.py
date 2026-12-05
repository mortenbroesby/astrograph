"""Measure ranked anchors with a frozen corpus, public stdio and rotated arm order."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

MATCHED = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MATCHED))
from probe import client, score_astrograph, texts, tokens
from probe_heldout import check_near_miss

PHASES = {'initial': ('shipped', 'bm25', 'fielded'),
          'ablation': ('shipped', 'bm25-priors', 'fielded-priors')}


def cases(corpus):
    manifest = json.loads((corpus / 'tasks.json').read_text())
    anchors = json.loads((MATCHED / 'anchors.json').read_text())
    for project in manifest['repos']:
        name = project['id'].split('/')[-1]
        yield name, project['sha'], [
            (dict(query=task['query'], limit=5, format='json'), spans)
            for task, spans in zip(manifest['tasks'], anchors[name], strict=True)]
    held = json.loads((MATCHED / 'heldout-zustand.json').read_text())
    for case in held['queries']:
        check_near_miss((corpus / 'zustand').resolve(), case)
    yield 'zustand', held['corpus']['commit'], [
        (dict(held['arguments'], query=case['query']), case['accept']) for case in held['queries']]


def request(send, root, arguments, labels):
    start = time.perf_counter_ns()
    result = send('tools/call', dict(name='search_code', arguments=arguments))
    elapsed = (time.perf_counter_ns() - start) / 1e6
    hits = json.loads(texts(result)[0])
    assert len(hits) <= arguments['limit']
    matches = score_astrograph(root, hits, labels)
    size = len(json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode())
    if 'max_result_bytes' in arguments:
        assert size <= arguments['max_result_bytes']
    return dict(rank=min((m['rank'] for m in matches), default=None), tokens=tokens(result),
                bytes=size, hits=[[h['path'], h['start_line'], h['end_line']] for h in hits]), round(elapsed, 3)


def measure(root, tests, binaries):
    with ExitStack() as stack:
        servers = {arm: stack.enter_context(client([binary, 'serve', '--root', root], root,
                   dict(os.environ, ASTROGRAPH_NO_CACHE='1', ASTRO_BENCH_RANK=arm)))
                   for arm, binary in binaries.items()}
        series = {}
        arms = tuple(servers)
        for rep in range(3):
            for i, (arguments, labels) in enumerate(tests):
                offset = (rep+i) % len(arms)
                for arm in arms[offset:]+arms[:offset]:
                    row, ms = request(servers[arm], root, arguments, labels)
                    key = arm, i
                    first, times = series.setdefault(key, (row, []))
                    assert first == row, 'quality or payload changed across repeats'
                    times.append(ms)
    return [dict(arm=a, query=tests[i][0]['query'], **row, ms=times)
            for (a, i), (row, times) in series.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=PHASES)
    parser.add_argument('corpus', type=Path)
    parser.add_argument('shipped', type=Path)
    parser.add_argument('prototype', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    binaries = {arm: (args.shipped if arm == 'shipped' else args.prototype).resolve()
                for arm in PHASES[args.phase]}
    report = dict(phase=args.phase, machine=platform.machine(),
                  binaries={arm: hashlib.sha256(path.read_bytes()).hexdigest()
                            for arm, path in binaries.items()}, repos={})
    for name, revision, tests in cases(args.corpus):
        root = (args.corpus / name).resolve()
        assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip() == revision
        assert not subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=root)
        report['repos'][name] = dict(revision=revision, rows=measure(root, tests, binaries))
        args.output.write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
