"""Replay controller-provided original JS/TS fixtures and frozen caller labels."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'tests'))
from test_call_hierarchy import Client, consume, exact


def main(binary):
    labels = json.loads((HERE / 'labels.json').read_text())
    records = []
    with tempfile.TemporaryDirectory() as work:
        root = Path(work).resolve() / 'site'
        shutil.copytree(HERE / 'site', root)
        (root / '.git').mkdir()
        client = Client([str(binary), 'serve', '--root', str(root)], root)
        try:
            for state in ('original', 'edited'):
                if state == 'edited':
                    for name, before, after in (
                        ('route.js', 'return lookup(x)', 'return x'),
                        ('receipt.ts', 'return subtotal(2)', 'return 2'),
                    ):
                        path = root / name
                        data = path.read_bytes()
                        assert data.count(before.encode()) == 1
                        path.write_bytes(data.replace(before.encode(), after.encode()))
                for symbol, label in labels.items():
                    answer = consume(client.call(repo=str(root), symbol_id=symbol))
                    assert answer['symbol']['id'] == symbol
                    assert answer['coverage'] == 'supported_subset' and answer['limits']
                    rows = []
                    for caller in answer['callers']:
                        assert caller['target'] == symbol
                        assert caller['id'] == f"{caller['file']}::{caller['name']}#function"
                        for site in caller['call_sites']:
                            exact(site, root)
                            assert site['path'] == caller['file']
                            assert site['start_line'] in caller['call_lines']
                            rows.append([site['path'], caller['name'], site['start_line']])
                    assert sorted(rows) == sorted(label[state]), (symbol, state, rows)
                    records.append(dict(state=state, symbol=symbol, sites=rows,
                                        callers=answer['callers']))
        finally:
            client.close()
    print(json.dumps(dict(binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
        labels_sha256=hashlib.sha256((HERE / 'labels.json').read_bytes()).hexdigest(),
        sources_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted((HERE / 'site').iterdir())}, records=records), indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
