"""Public retrieval evidence controls with independently labelled source bytes."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from selected_stdio import Stdio


class RetrievalEvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')

    def test_owner_recovery(self):
        original = ('// åbning 🚲\nclass Envelope {\n  MeasureParcel(): string {\n'
                    '    return "blå";\n  }\n}\nclass Crate {\n'
                    '  MeasureParcel(): string {\n    return "gul";\n  }\n}\n').replace('\n', '\r\n').encode()
        swapped = original.replace(b'Envelope', b'Impostor').replace(b'Crate', b'Envelope').replace(b'gul', 'blå'.encode())
        excerpt = 'MeasureParcel(): string {\r\n    return "blå";\r\n  }'.encode()
        self.assertEqual(original[37:87], excerpt)
        self.assertEqual(swapped[37:87], excerpt)
        self.assertEqual(swapped[112:162], excerpt)
        path = self.root / 'Parcel.ts'
        path.write_bytes(original)

        def discover(server, mode):
            rows = server.call('search_code', dict(query='MeasureParcel', mode=mode, limit=5))
            for row in rows:
                self.assertEqual('handle' in row, mode == 'selections')
            return rows

        def owned(server, rows):
            missing = {row['path'] for row in rows if not row.get('parent')}
            owners = {}
            for name in sorted(missing):
                for entry in server.call('outline_file', {'path': name})['entries']:
                    if entry['name'] == 'MeasureParcel':
                        owners[key(entry)] = entry.get('parent')
            return [row for row in rows
                    if (row.get('parent') or owners.get(key(row))) == 'Envelope']

        def key(row):
            return row['path'], row['start_byte'], row['end_byte']

        def labels(row, name, start, end, first, last):
            self.assertEqual((row['path'], row['start_byte'], row['end_byte'],
                              row['start_line'], row['end_line']), (name, start, end, first, last))

        def verify(server, row, name, start, end, first, last):
            labels(row, name, start, end, first, last)
            if 'handle' in row:
                row = server.call('read_selected', {'handle': row['handle']})
                self.assertEqual(row['status'], 'current')
                labels(row, name, start, end, first, last)
            self.assertEqual(row['excerpt'].encode(), excerpt)

        with Stdio(self.binary, self.root, self.env) as server:
            initial, = owned(server, discover(server, 'selections'))
            verify(server, initial, 'Parcel.ts', 37, 87, 3, 5)
            path.write_bytes(swapped)
            stale = server.call('read_selected', {'handle': initial['handle']})
            self.assertEqual(stale, {'status': 'stale'})
            for mode in ('selections', 'declarations'):
                with patch.object(server, 'call', wraps=server.call) as calls:
                    rows = discover(server, mode)
                    self.assertIn(('Parcel.ts', 37, 87), [key(row) for row in rows])
                    selected, = owned(server, rows)
                    verify(server, selected, 'Parcel.ts', 112, 162, 8, 10)
                    self.assertLessEqual(calls.call_count, 3 if mode == 'selections' else 2)

            path.write_bytes(original)
            (self.root / 'Copy.ts').write_bytes(original)
            for mode in ('selections', 'declarations'):
                matches = owned(server, discover(server, mode))
                self.assertEqual({row['path'] for row in matches}, {'Copy.ts', 'Parcel.ts'})
                self.assertEqual(len(matches), 2)
                for row in matches:
                    verify(server, row, row['path'], 37, 87, 3, 5)

    def test_passage_recovery(self):
        for extension, opening, action, other in [
            ('js', ['function setup() {'], '  dispatchRequest();', 'function spare() {}'),
            ('go', ['package fixture', 'func setup() {'], '  processRequest()', 'func spare() {}'),
        ]:
            for shift in (0, 1):
                with self.subTest(language=extension, shift=shift):
                    path = 'sample.' + extension
                    lines = opening + ['  // café'] * (11 + shift - len(opening))
                    lines += ['  // middleware', action, '}', '', other, '', '// end']
                    self.check_passage(path, lines, 13 + shift)

    def check_passage(self, path, lines, action_line):
        source = self.root / path
        self.addCleanup(source.unlink, missing_ok=True)
        chunks = [(line + '\r\n').encode() for line in lines]
        raw = b''.join(chunks)
        source.write_bytes(raw)

        def exact(first, last):
            start = sum(map(len, chunks[:first - 1]))
            end = sum(map(len, chunks[:last]))
            return dict(path=path, start_line=first, end_line=last,
                        start_byte=start, end_byte=end, excerpt=raw[start:end].decode())

        action = exact(action_line, action_line)

        def accurate(row):
            start, end = row['start_byte'], row['end_byte']
            return (row['path'] == path and 0 <= start < end <= len(raw)
                    and row['excerpt'].encode() == raw[start:end]
                    and row['start_line'] == raw[:start].count(b'\n') + 1
                    and row['end_line'] == raw[:end - 1].count(b'\n') + 1)

        def qualifies(row):
            # Require the entire statement, allowing omission of its final CRLF.
            return (accurate(row) and row['start_byte'] <= action['start_byte']
                    and row['end_byte'] >= action['end_byte'] - 2)

        self.assertTrue(qualifies(action))
        self.assertFalse(qualifies(exact(1, action_line - 1)))
        self.assertFalse(qualifies(exact(action_line + 3, action_line + 3)))
        moved = exact(action_line - 1, action_line + 1)
        self.assertTrue(qualifies(moved))
        self.assertFalse(qualifies(dict(moved, start_byte=moved['start_byte'] + 1)))

        with Stdio(self.binary, self.root, self.env) as server:
            hits = server.call('search_code', dict(query='middleware', mode='lexical', limit=5))
            self.assertTrue(hits)
            self.assertLessEqual(len(hits), 5)
            for hit in hits:
                self.assertTrue(accurate(hit), hit)
            if not any(map(qualifies, hits)):
                for hit in hits:
                    first = hit['end_line'] + 1
                    if first > len(lines):
                        continue
                    last = min(first + 5, len(lines))
                    recovered = server.call('read_source', dict(path=path, start_line=first,
                                                                end_line=last))
                    self.assertEqual(recovered, dict(status='current', **exact(first, last)))
                    if qualifies(recovered):
                        break
                else:
                    self.fail(f'No action in search or follow-up for {path}')
        source.unlink()
