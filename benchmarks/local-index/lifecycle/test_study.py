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
        rows = [dict(phase=p, passed=True, source_bytes_checked=True, fingerprint='f'*64,
                     request_ms=1, receipt_ms=1) for p in study.PHASES]
        trials = [dict(workload='test', pair=0, condition=c, diagnostics=d,
                       rows=copy.deepcopy(rows)) for d in (False, True) for c in ('scan', 'retained')]
        report = dict(base=study.BASE, repeat=1, workloads=['test'], trials=trials,
                      protocol_sha256=study.sha(Path(study.__file__).read_bytes()),
                      oracles={'test': {r['phase']: r for r in rows}})
        study.validate(report)
        for mutation in ('missing', 'duplicate', 'failed', 'ungraded', 'wrong-source', 'nan'):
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
            else:
                row['receipt_ms'] = float('nan')
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                study.validate(broken)


if __name__ == '__main__':
    unittest.main()
