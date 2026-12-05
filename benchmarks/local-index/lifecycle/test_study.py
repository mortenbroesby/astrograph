"""Boundary controls for the lifecycle evidence, using original tiny source."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import study


class SourceControls(unittest.TestCase):
    def test_exact_unicode_crlf_bytes_then_timestamp_preserving_stale_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root/'app.ts'
            source = '// æ\r\nexport function probe() {}\r\n'.encode()
            path.write_bytes(source)
            start = source.index(b'export')
            hit = dict(path='app.ts', start_byte=start, end_byte=len(source),
                       start_line=2, end_line=2, excerpt=source[start:].decode())
            reply = dict(result=dict(content=[dict(text=json.dumps([hit]))],
                                     structuredContent=dict(source_coverage='complete')))
            self.assertTrue(study.grade(reply, root)['source_bytes_checked'])
            shifted = copy.deepcopy(reply)
            wrong = dict(hit, start_byte=start-1)
            shifted['result']['content'][0]['text'] = json.dumps([wrong])
            with self.assertRaises(ValueError):
                study.grade(shifted, root)
            st = path.stat()
            path.write_bytes(source.replace(b'probe', b'other'))
            study.os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
            self.assertEqual(st.st_mtime_ns, path.stat().st_mtime_ns)
            with self.assertRaises(ValueError):
                study.grade(reply, root)

    def test_replay_rejects_missing_failed_or_ungraded_rows(self):
        report = json.loads((study.HERE / 'pilot.json').read_text())
        study.validate(report)
        for mutation in ('missing', 'duplicate', 'failed', 'ungraded', 'wrong-source', 'nan',
                         'missing-workload', 'wrong-corpus', 'stale-control', 'wrong-hit'):
            broken = copy.deepcopy(report)
            row = broken['trials'][0]['rows'][0]
            if mutation == 'missing':
                broken['trials'][0]['rows'].pop()
            elif mutation == 'duplicate':
                broken['trials'][0] = broken['trials'][1]
            elif mutation == 'failed':
                row['passed'] = False
            elif mutation == 'ungraded':
                row['source_bytes_checked'] = False
            elif mutation == 'wrong-source':
                row['fingerprint'] = 'e'*64
            elif mutation == 'missing-workload':
                omitted = broken['workloads'].pop()
                broken['oracles'].pop(omitted)
                broken['trials'] = [t for t in broken['trials'] if t['workload'] != omitted]
            elif mutation == 'wrong-corpus':
                broken['corpora']['fastapi']['sha256'] = '0' * 64
            elif mutation == 'stale-control':
                next(r for r in broken['trials'][0]['rows'] if r['phase'] == 'edit')['stale_control_rejected'] = False
            elif mutation == 'wrong-hit':
                row['hits'] = []
            else:
                row['receipt_ms'] = float('nan')
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                study.validate(broken)


if __name__ == '__main__':
    unittest.main()
