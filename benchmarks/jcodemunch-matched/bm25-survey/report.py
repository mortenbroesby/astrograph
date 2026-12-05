"""Recompute every stored rank and print success counts, MRR and observed cost."""
import argparse
import json
import math
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
MATCHED = HERE.parent
QUERIES = ['router route handler', 'middleware', 'error exception', 'request response', 'param bind']
PHASES = {'initial': ('shipped', 'bm25', 'fielded'),
          'ablation': ('shipped', 'bm25-priors', 'fielded-priors')}
PINS = {'express': '1faf228935aa0a13111f92c28ee795be64ce3f0f',
        'fastapi': 'a64dfbbd21a445288ff583d58e1f646fe6baf3af',
        'gin': '75ccf94d605a05fe24817fc2f166f6f2959d5cea',
        'zustand': '0ea8be27db13019819fc1c0492e5b672dd7b6f4b'}


def validate(report):
    anchors = json.loads((MATCHED / 'anchors.json').read_text())
    labels = {repo: dict(zip(QUERIES, suites, strict=True)) for repo, suites in anchors.items()}
    held = json.loads((MATCHED / 'heldout-zustand.json').read_text())
    labels['zustand'] = {c['query']: c['accept'] for c in held['queries']}
    arms = PHASES[report['phase']]
    assert set(report['repos']) == set(PINS)
    for name, repo in report['repos'].items():
        assert repo['revision'] == PINS[name]
        expected = {(arm, query) for arm in arms for query in labels[name]}
        assert len(repo['rows']) == len(expected)
        assert {(r['arm'], r['query']) for r in repo['rows']} == expected
        for row in repo['rows']:
            assert len(row['ms']) == 3 and all(math.isfinite(x) and x >= 0 for x in row['ms'])
            spans = labels[name][row['query']]
            assert 0 < len(row['hits']) <= (3 if name == 'zustand' else 5)
            if name == 'zustand':
                assert row['bytes'] <= 8192
            rank = next((i for i, (p, a, b) in enumerate(row['hits'], 1) if
                         any(p == q and a <= first <= last <= b for q, first, last in spans)), None)
            assert rank == row['rank']
            files = {path for path, _, _ in spans}
            row['file_rank'] = next((i for i, (p, _, _) in enumerate(row['hits'], 1) if p in files), None)
    return arms


def at(rows, k, field='rank'):
    return sum(row[field] is not None and row[field] <= k for row in rows)


def summarize(path):
    report = json.loads(path.read_text())
    arms = validate(report)
    for group in ('primary', 'zustand'):
        for arm in arms:
            rows = [r for name, repo in report['repos'].items() if (name == 'zustand') == (group == 'zustand')
                    for r in repo['rows'] if r['arm'] == arm]
            ranks = [r['rank'] for r in rows]
            times = [t for row in rows for t in row['ms']]
            print(report['phase'], group, arm, 'top1/3/fetched', at(rows, 1), at(rows, 3),
                  sum(r is not None for r in ranks), 'of', len(rows), 'file@3', at(rows, 3, 'file_rank'),
                  'MRR', round(sum(1/r for r in ranks if r)/len(rows), 3),
                  'tokens', sum(r['tokens'] for r in rows), 'median ms', round(statistics.median(times), 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', nargs='*', type=Path, default=[HERE/'initial.json', HERE/'ablation.json'])
    for filename in parser.parse_args().reports:
        summarize(filename)
