"""Diagnose file selection vs excerpt selection on the published lookup queries."""
import argparse
import ast
from collections import Counter
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from selected_stdio import Stdio


def verdict(spans, anchors):
    for path, first, last in spans:
        if any(path == p and first <= a <= b <= last for p, a, b in anchors):
            return 'exact'
    if any(path == p for path, _, _ in spans for p, _, _ in anchors):
        return 'labelled_file_only'
    return 'no_labelled_file'


def declaration_header(root, span):
    path, first, last = span
    if not path.endswith('.py'):
        return span
    source = (root / path).read_bytes()
    containers = [node for node in ast.walk(ast.parse(source))
                  if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                  and node.lineno <= first <= node.end_lineno]
    if not containers:
        return span
    closest = min(containers, key=lambda node: node.end_lineno - node.lineno)
    start = closest.lineno
    lines = source.splitlines(keepends=True)
    budget = sum(map(len, lines[first-1:last]))
    end = start - 1
    for line in lines[start-1:min(closest.end_lineno, start+last-first)]:
        if len(line) > budget:
            break
        budget -= len(line)
        end += 1
    return (path, start, end) if end >= start else span


def run(binary, corpus):
    anchors = json.loads(Path(__file__).with_name('anchors.json').read_text())
    queries = json.loads((corpus / 'tasks.json').read_text())['tasks']
    rows = []
    for name in ('express', 'fastapi', 'gin'):
        root = corpus / name
        with Stdio(binary, root, dict(os.environ, ASTROGRAPH_NO_CACHE='1')) as server:
            for task, labels in zip(queries, anchors[name], strict=True):
                hits = server.call('search_code', dict(query=task['query'], limit=3))
                spans = []
                for hit in hits:
                    data = (root / hit['path']).read_bytes()
                    start, end = hit['start_byte'], hit['end_byte']
                    assert data[start:end] == hit['excerpt'].encode()
                    assert hit['start_line'] == 1 + data[:start].count(b'\n')
                    assert hit['end_line'] == 1 + data[:end-1].count(b'\n')
                    spans.append((hit['path'], hit['start_line'], hit['end_line']))
                headers = [declaration_header(root, span) for span in spans]
                rows.append(dict(repo=name, query=task['query'], original=verdict(spans, labels),
                                 header=verdict(headers, labels), original_spans=spans, header_spans=headers))
    # A query for an expression in a method body tests the cost of always moving to its header.
    root = corpus / 'fastapi'
    query = 'exception_handlers[key]'
    path = 'fastapi/applications.py'
    with Stdio(binary, root, dict(os.environ, ASTROGRAPH_NO_CACHE='1')) as server:
        hits = server.call('search_code', dict(query=query, limit=3))
    hit = next(h for h in hits if h['path'] == path)
    body = (path, hit['start_line'], hit['end_line'])
    header = declaration_header(root, body)
    source = (root / path).read_bytes().splitlines()
    def includes_query(span):
        return query.encode() in b'\n'.join(source[span[1]-1:span[2]])
    counterexample = dict(query=query, original=body, header=header,
                          original_contains_query=includes_query(body),
                          header_contains_query=includes_query(header))
    return dict(rows=rows, expression_control=counterexample, original=Counter(r['original'] for r in rows),
                header=Counter(r['header'] for r in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('corpus', type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.binary.resolve(), args.corpus.resolve()), indent=2))
