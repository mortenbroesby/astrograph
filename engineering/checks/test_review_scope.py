"""Review classification survives deletion and rename of the verification surface."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from review_scope import protected_changes


class ReviewScopeTests(unittest.TestCase):
    def test_corpus_move_and_gate_deletion_require_review(self):
        with tempfile.TemporaryDirectory() as root:
            def git(*args):
                return subprocess.check_output(["git", "-C", root, *args])
            git("init", "-q")
            for name in ["engineering/gate.py", "benchmarks/corpora/example.ts"]:
                file = Path(root, name)
                file.parent.mkdir(parents=True)
                file.write_text("fixture")
            git("add", ".")
            def commit():
                git("-c", "core.hooksPath=/dev/null", "-c", "user.name=Fixture",
                    "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
            commit()
            git("mv", "benchmarks/corpora/example.ts", "renamed.ts")
            git("rm", "-q", "engineering/gate.py")
            commit()
            read = subprocess.check_output
            with patch("review_scope.subprocess.check_output", side_effect=lambda args: read(args, cwd=root)):
                self.assertEqual(protected_changes("HEAD~1", "HEAD"),
                                 ["benchmarks/corpora/example.ts", "engineering/gate.py"])
