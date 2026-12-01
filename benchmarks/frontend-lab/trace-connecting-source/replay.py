"""Label-guided live retrieval and citation counterexamples; no provider launch."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import trial as t

sys.path.insert(0, str(t.ROOT / 'benchmarks'))
from mcp_client import batch_replies, batch_requests

# Only this offline diagnostic receives names. These never enter session questions
# or generic discovery guidance.
BINDINGS = {'dependency-map': 'impactOf', 'render-detective': 'Experiment'}


def controls(labels):
    t.validate_labels(labels)
    rows = []
    for interaction, task in labels['interactions'].items():
        root = Path(labels['fixture_root']) / interaction / 'edited'
        facts = task['tasks']['edited']
        answer = dict(claims=[dict(text=f['expected'], citations=[dict(path=f['path'], start=a, end=b)
            for a, b in f['alternatives'][0]]) for f in facts])
        support = {f['id']: [i] for i, f in enumerate(facts)}
        positive = t.evidence(answer, 'edited', root, task, support)
        t.require(positive['citation_coverage'], 'complete authored control lacks coordinates')
        for name, negative in task['negatives'].items():
            broken = copy.deepcopy(answer)
            index = next(i for i, f in enumerate(facts) if f['id'] == negative['fact'])
            if name == 'obsolete_target':
                for citation in broken['claims'][index]['citations']:
                    citation['path'] = negative['path']
                result = t.evidence(broken, 'edited', root, task, support)
            elif name == 'omitted_connection':
                # Keep correct prose and all other citations; the missing support
                # map models an omitted citation without inventing a replacement.
                missing_support = support | {negative['fact']: []}
                result = t.evidence(broken, 'edited', root, task, missing_support)
            else:
                raise ValueError('unknown independently labeled negative control')
            t.require(negative['fact'] in result['missing'], 'negative control accepted')
            rows.append(dict(interaction=interaction, control=name, rejected=True,
                missing=result['missing'], semantic_grade=None))
    return rows


def replay(binary, labels):
    t.validate_labels(labels)
    rows = []
    for interaction, task in labels['interactions'].items():
        for variant in ('original', 'edited'):
            root = Path(labels['fixture_root']) / interaction / variant
            binding = next(f for f in task['tasks'][variant] if f['id'] == 'active-binding')
            request = batch_requests([
                dict(jsonrpc='2.0', id=2, method='tools/list'),
                dict(jsonrpc='2.0', id=3, method='tools/call', params=dict(name='follow_import',
                    arguments=dict(path=binding['path'], name=BINDINGS[interaction], max_result_bytes=8192)))])
            results = []
            for arm in ('released', 'candidate'):
                with tempfile.TemporaryDirectory() as cache:
                    process = subprocess.run([sys.executable, '-B', str(t.HERE / 'proxy.py'), arm,
                        str(binary), 'serve', '--root', str(root)], input=request, text=True,
                        capture_output=True, timeout=30, env=dict(os.environ, ASTROGRAPH_CACHE_DIR=cache))
                t.require(process.returncode == 0, 'public proxy failed: ' + process.stderr[-1000:])
                inventory, response = batch_replies(process.stdout)
                t.require('error' not in response and not response['result'].get('isError'), 'tool failed')
                result = json.loads(response['result']['content'][0]['text'])
                t.require(result['status'] == 'resolved', 'active binding unresolved')
                endpoints = {}
                for key in ('import', 'destination'):
                    span = result[key]
                    raw = t.safe_path(root, span['path']).read_bytes()
                    span_hash = t.authenticate(span, root)
                    endpoints[key] = {k: span[k] for k in
                        ('path', 'start_byte', 'end_byte', 'start_line', 'end_line')}
                    endpoints[key].update(blob=t.blob(raw), span_sha256=span_hash)
                expected = task['retarget']['old_implementation' if variant == 'original' else 'new_implementation']
                t.require(result['destination']['path'] == expected, 'obsolete target returned')
                if variant == 'edited':
                    t.require((root / task['retarget']['old_implementation']).is_file(), 'obsolete target not retained')
                results.append((inventory, result))
                rows.append(dict(interaction=interaction, variant=variant, arm=arm,
                    status='resolved', endpoints=endpoints, exact_current_source_bytes=True,
                    result_sha256=t.digest(json.dumps(result, sort_keys=True).encode())))
            t.require(results[0] == results[1], 'prototype changed inventory or retrieval output')
    return dict(kind='Offline label-guided public stdio replay', rows=rows,
        negative_controls=controls(labels), schema_and_retrieval_equivalence=True,
        limits='Supplied binding seeds; not natural adoption, completed answers or browser execution.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('labels', type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.binary.resolve(), t.read(args.labels)), indent=2))
