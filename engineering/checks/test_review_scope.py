"""Review classification survives deletion and rename of the verification surface."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from review_scope import protected_changes


class ReviewScopeTests(unittest.TestCase):
    def test_corpus_move_and_gate_deletion_require_review(self):
        with tempfile.TemporaryDirectory() as root:
            def git(*args):
                return subprocess.check_output(["git", "-C", root, *args])
            git("init", "-q")
            protected = ["engineering/gate.py", "benchmarks/corpora/example.ts",
                         "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "rustfmt.toml",
                         "clippy.toml", ".cargo/config.toml", "rust/tests/cli.rs",
                         "benchmarks/runs/targeted-read.json", "benchmarks/targeted_read.py"]
            for name in protected:
                file = Path(root, name)
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("fixture")
            git("add", ".")
            def commit():
                git("-c", "core.hooksPath=/dev/null", "-c", "user.name=Fixture",
                    "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
            commit()
            git("mv", "benchmarks/corpora/example.ts", "renamed.ts")
            git("rm", "-q", *[name for name in protected if name != "benchmarks/corpora/example.ts"])
            commit()
            read = subprocess.check_output
            with patch("review_scope.subprocess.check_output", side_effect=lambda args: read(args, cwd=root)):
                self.assertEqual(protected_changes("HEAD~1", "HEAD"),
                                 sorted(protected))
