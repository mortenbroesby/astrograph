"""Independently verify Rust BM25 scores for every matching synthetic passage."""
import argparse
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile


def fixture(root):
    rng = random.Random(84012)
    words = ('alpha', 'beta', 'gamma', 'spare', 'note', 'absent', 'word', 'value')
    documents = []
    for i in range(24):
        name = f'{rng.choice(words)}_{i}.ts'
        body = [' '.join(rng.choices(words, k=rng.randrange(1, 12))) + '\n'
                for _ in range(rng.randrange(1, 39))]
        (root / name).write_text(''.join(body))
        for first in range(0, len(body), 12):
            text_terms = ''.join(body[first:first+12]).split()
            path_terms = re.findall(r'[a-z]+|[0-9]+', name)
            documents.append((name, first+1, text_terms, path_terms))
    return documents


def expected_scores(documents, terms, fielded):
    average = sum(len(body) for _, _, body, _ in documents) / len(documents)
    scores = {}
    for term in terms:
        df = sum(term in body or (fielded and term in path)
                 for _, _, body, path in documents)
        idf = math.log1p((len(documents) - df + 0.5) / (df + 0.5))
        for name, first, body, path in documents:
            freq = body.count(term) / (0.25 + 0.75 * len(body) / average)
            if fielded:
                freq += 2 * path.count(term)
            if freq:
                key = name, first
                scores[key] = scores.get(key, 0) + idf * 2.2 * freq / (freq + 1.2)
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    args = parser.parse_args()
    terms = ('alpha', 'beta', 'gamma')
    packets = [
        dict(id=1, method='initialize', params=dict(protocolVersion='2025-06-18', capabilities={},
             clientInfo=dict(name='bm25-control', version='1'))),
        dict(method='notifications/initialized', params={}),
        dict(id=2, method='tools/call', params=dict(name='search_code',
             arguments=dict(query=' '.join(terms), limit=5))),
    ]
    wire = ''.join(json.dumps(dict(jsonrpc='2.0', **p))+'\n' for p in packets)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        docs = fixture(root)
        for arm in ('bm25', 'fielded'):
            env = dict(os.environ, ASTRO_BENCH_RANK=arm, ASTROGRAPH_NO_CACHE='1',
                       ASTRO_BENCH_SCORE_DUMP='1')
            measured = subprocess.run([args.binary.resolve(), 'serve', '--root', root],
                                      input=wire, text=True, capture_output=True, check=True, env=env)
            got = {(m[1], int(m[2])): float(m[3]) for m in
                   re.finditer(r'benchmark_score (\S+) (\d+) ([0-9.]+)', measured.stderr)}
            expected = expected_scores(docs, terms, arm == 'fielded')
            assert set(got) == set(expected)
            error = max(abs(got[k] - v) for k, v in expected.items())
            assert error < 1e-10
            print(f'{arm}: {len(got)}/{len(docs)} scored, max absolute error {error:.3g}')


if __name__ == '__main__':
    main()
