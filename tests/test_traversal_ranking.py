from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

script = Path(__file__).resolve().parents[1] / "benchmarks/frontend-lab/retrieve.py"
spec = spec_from_file_location("traversal", script)
traversal = module_from_spec(spec)
spec.loader.exec_module(traversal)


class TraversalRankingTests(unittest.TestCase):
    def test_require_complete_evidence_bytes_within_top_ten(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "input.ts").write_bytes(b"  callback()\n")
            partial = dict(path="input.ts", start_byte=0, end_byte=1, start_line=1, end_line=1,
                           excerpt=" ")
            full = dict(partial, end_byte=12, excerpt="  callback()")
            rank = traversal.evidence_rank
            self.assertIsNone(rank(root, [partial], "input.ts", 0, 12))
            self.assertEqual(rank(root, [partial, full], "input.ts", 0, 12), 2)
            with self.assertRaises(ValueError):
                rank(root, [partial] * 10 + [full], "input.ts", 0, 12)
            with self.assertRaises(ValueError):
                rank(root, [dict(full, excerpt="fabricated")], "input.ts", 0, 12)
