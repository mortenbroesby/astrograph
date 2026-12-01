"""Negative controls for byte verification and the preflight citation gate."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from preflight import coverage
from probe import exact, HERE


class TrialTests(unittest.TestCase):
    def test_exact_bytes_reject_character_coordinate_and_shift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = '// café 🍐\r\n'.encode()
            body = b'function paint() {}\r\n'
            (root / 'one.ts').write_bytes(prefix+body)
            row = dict(path='one.ts', start_byte=len(prefix), end_byte=len(prefix+body),
                       start_line=2, end_line=2, excerpt=body.decode())
            exact(root, row)
            wrong = dict(row, start_byte=len(prefix.decode()))
            with self.assertRaisesRegex(ValueError, 'excerpt differs'):
                exact(root, wrong)
            with self.assertRaises(ValueError):
                exact(root, dict(row, end_byte=row['end_byte']-1))

    def test_full_citations_and_wrong_active_sibling(self):
        facts = json.loads((HERE / 'freeze.json').read_bytes())['tasks']['birthday-edited']['facts']
        claims = [dict(text='CONTROL: no semantic pass implied.', citations=[
            dict(path=f['path'], start=f['lines'][0], end=f['lines'][1])]) for f in facts]
        self.assertTrue(coverage(json.dumps(dict(claims=claims)), facts))
        wrong = copy.deepcopy(claims)
        wrong[-1]['citations'][0]['path'] = 'demos/birthday-house/game.ts'
        self.assertFalse(coverage(json.dumps(dict(claims=wrong)), facts))
        self.assertFalse(coverage(json.dumps(dict(claims=claims[:-1])), facts))
        wrong = copy.deepcopy(claims)
        wrong[-1]['citations'][0]['start'] += 1
        self.assertFalse(coverage(json.dumps(dict(claims=wrong)), facts))

    def test_reject_long_or_unscoped_citations(self):
        for citation in [dict(path='../other.ts', start=1, end=2),
                         dict(path='/other.ts', start=1, end=2),
                         dict(path='other.ts', start=1, end=9),
                         dict(path='other.ts', start=True, end=2)]:
            with self.assertRaises(ValueError):
                coverage(json.dumps(dict(claims=[dict(text='control', citations=[citation])])), [])


if __name__ == '__main__':
    unittest.main()
