import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'engineering/native_evidence_scope.sh'


class NativeEvidenceScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.repo = root / 'repo'
        self.repo.mkdir()
        self.output = root / 'output'
        # An enclosing Git hook may export its own checkout and index.
        self.env = dict(PATH=os.environ['PATH'], HOME=str(root), GIT_CONFIG_NOSYSTEM='1')
        self.git('init', '-q', '--template=')
        self.assertEqual(self.git('rev-parse', '--show-toplevel'), str(self.repo))
        self.git('config', 'user.email', 'test@example.com')
        self.git('config', 'user.name', 'Test')
        self.git('commit', '--allow-empty', '-qm', 'base')
        self.base = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, env=self.env, text=True).strip()

    def decision(self, paths, base=None, candidate=None):
        parent = self.git('rev-parse', 'HEAD')
        self.output.unlink(missing_ok=True)
        for path in paths:
            file = self.repo / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(parent)
        if paths:
            self.git('add', '.')
            self.git('commit', '-qm', 'change')
        head = self.git('rev-parse', 'HEAD')
        result = subprocess.run(['bash', str(SCRIPT)], cwd=self.repo, text=True, capture_output=True,
                                env=dict(self.env, BASE=base or parent,
                                         CANDIDATE=candidate or head, GITHUB_OUTPUT=str(self.output)))
        return result, self.output.read_text() if self.output.exists() else ''

    def test_worktree_only_change_from_734_skips_native(self):
        result, output = self.decision(['engineering/tasks.json', 'rust/tests/worktrees.py',
                                       'src/call_hierarchy.rs', 'src/call_hierarchy/changes.rs',
                                       'src/change_impact.rs', 'src/local_import.rs'])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(output, 'run_native=false\n')

    def test_relevant_and_mixed_changes_select_native(self):
        for path in ('src/declarations/one.rs', 'tests/test_file_outline.py',
                     'rust/tests/stdio_contract.py', 'tests/test_rust_declarations.py',
                     'tests/test_zig_declarations.py', 'engineering/native_evidence_scope.sh',
                     'tests/test_native_evidence_scope.py', '.github/workflows/engineering.yml',
                     'rust/tests/declaration_migration_evidence.py', 'rust/tests/installed_declarations.py'):
            for extra in ([], ['rust/tests/worktrees.py']):
                with self.subTest(path=path, extra=extra):
                    result, output = self.decision([path, *extra])
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(output, 'run_native=true\n')

    def test_comparison_uses_merge_base(self):
        self.git('checkout', '-qb', 'base-branch')
        path = self.repo / 'src/declarations/one.rs'
        path.parent.mkdir(parents=True)
        path.write_text('base only\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'base-only relevant change')
        base = self.git('rev-parse', 'HEAD')
        self.git('checkout', '-q', '--detach', self.base)
        result, output = self.decision(['rust/tests/worktrees.py'], base=base)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(output, 'run_native=false\n')

    def test_missing_revisions_fail(self):
        for missing in ('BASE', 'CANDIDATE'):
            env = dict(self.env, BASE=self.base, CANDIDATE=self.base,
                       GITHUB_OUTPUT=str(self.output))
            del env[missing]
            result = subprocess.run(['bash', str(SCRIPT)], cwd=self.repo, env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(self.output.exists())

    def test_invalid_revisions_fail(self):
        for base, candidate in (('invalid-base', None), (None, 'invalid-head')):
            with self.subTest(base=base, candidate=candidate):
                result, output = self.decision([], base, candidate)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('run_native=false', output)


if __name__ == '__main__':
    unittest.main()
