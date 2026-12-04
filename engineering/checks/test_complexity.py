from pathlib import Path
import tempfile
import unittest

from engineering.complexity import function_names, regressions


class ComplexityTest(unittest.TestCase):
    def test_only_new_and_worsened_scores_fail(self):
        before = {"stable": [11], "improved": [15], "worse": [12], "gone": [20]}
        after = {"stable": [11], "improved": [13], "worse": [13], "new": [11]}
        def keyed(rows):
            return {(Path("example.py"), name): scores for name, scores in rows.items()}
        self.assertEqual(list(regressions(keyed(before), keyed(after))), [
            "example.py new: C901 11 (previous limit 10)",
            "example.py worse: C901 13 (previous limit 12)",
        ])

    def test_same_method_name_in_another_class_has_its_own_score(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "example.py"
            source.write_text("class A:\n    def run(self): pass\n\nclass B:\n    def run(self): pass\n")
            names = function_names(source)
        self.assertEqual((names[2], names[5]), ("A.run", "B.run"))
