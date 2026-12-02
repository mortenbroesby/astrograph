"""Verify the separate manual Restart glob replay on the measured adapter/source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import qualification_transport
from qualification_transport import assess

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from selected_stdio import Stdio


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def replay(inputs):
    binary = Path(inputs['pinned_inputs']['binary']).resolve(strict=True)
    freeze_bytes = (HERE/'prospective-freeze.json').read_bytes()
    if sha256(freeze_bytes).hexdigest() != '0c378dd518dc3bdbf6a9ce82d31c1f322bc50f07eee23f3b7ffd3c3fe3f1a89a':
        raise ValueError('Historical freeze identity differs')
    frozen = json.loads(freeze_bytes)
    if sha256(binary.read_bytes()).hexdigest() != frozen['runtime']['adapter_sha256']:
        raise ValueError('Measured adapter SHA differs')
    source = Path(inputs['reconstructed_fixture_root'])/'lunar-lander'
    label_bytes = (HERE/'source-labels.json').read_bytes()
    label_name = str((HERE/'source-labels.json').relative_to(HERE.parents[2]))
    if sha256(label_bytes).hexdigest() != frozen['dependency_sha256'][label_name]:
        raise ValueError('Historical source labels differ')
    case = json.loads(label_bytes)['interactions']['lunar-lander']
    # Check both complete manifests before starting any process.
    for version in ('original','edited'):
        assess.trial.verify_source(source/version, version, case)
    expected = json.loads((HERE/'restart-search-replay.json').read_bytes())
    rows = []
    for version in ('original','edited'):
        with Stdio(str(binary), str(source/version)) as server:
            for row in expected['rows']:
                if row['version'] != version:
                    continue
                result = server.result('search_code', row['arguments'])
                hits = result['structuredContent']['hits']
                if len(hits) != row['hits'] or sorted(h['path'] for h in hits) != row['paths']:
                    raise ValueError('Recorded manual result differs')
                spans = [dict(path=h['path'], start_byte=h['start_byte'], end_byte=h['end_byte'],
                              start_line=h['start_line'], end_line=h['end_line'],
                              span_sha256=assess.trial.authenticate(h,source/version)) for h in hits]
                rows.append(dict(version=version, arguments=row['arguments'], hits=len(hits),
                                 output_sha256=digest(result), spans=spans,
                                 source_coverage=result['structuredContent']['source_coverage']))
    return dict(manual=True, scored=False, provider_dispatches=0,
                adapter_sha256=frozen['runtime']['adapter_sha256'],
                source_pins=case['source_pins'],
                recorded_results_sha256=sha256((HERE/'restart-search-replay.json').read_bytes()).hexdigest(),
                rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=HERE.parents[2]/'target/replay-review/inputs.json')
    args = parser.parse_args()
    actual = replay(json.loads(args.inputs.read_bytes()))
    if actual != json.loads((HERE/'restart-replay-pins.json').read_bytes()):
        raise ValueError('Exact manual replay output identity differs')
    print(json.dumps(dict(verified=True, manual=True, scored=False, provider_dispatches=0,
                         calls=len(actual['rows']), hits=[r['hits'] for r in actual['rows']],
                         source_coverage=[r['source_coverage'] for r in actual['rows']]),indent=2))
