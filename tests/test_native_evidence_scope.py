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
        self.repo = Path(self.tmp.name)
        self.git('init', '-q', '--template=')
        self.git('config', 'core.hooksPath', os.devnull)
        self.git('config', 'commit.gpgSign', 'false')
        self.git('config', 'user.email', 'test@example.com')
        self.git('config', 'user.name', 'Test')
        self.git('commit', '--allow-empty', '-qm', 'base')
        self.base = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, text=True).strip()

    def decision(self, paths, base=None, candidate=None):
        self.git('reset', '--hard', '-q', self.base)
        self.git('clean', '-fdq')
        for path in paths:
            file = self.repo / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('change\n')
        if paths:
            self.git('add', '.')
            self.git('commit', '-qm', 'change')
        head = self.git('rev-parse', 'HEAD')
        output = self.repo / 'output'
        result = subprocess.run(['bash', str(SCRIPT)], cwd=self.repo, text=True, capture_output=True,
                                env=dict(os.environ, BASE=base or self.base,
                                         CANDIDATE=candidate or head, GITHUB_OUTPUT=str(output)))
        return result, output.read_text() if output.exists() else ''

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
                     'rust/tests/declaration_migration_evidence.py'):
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
            env = dict(os.environ, BASE=self.base, CANDIDATE=self.base,
                       GITHUB_OUTPUT=str(self.repo / 'output'))
            del env[missing]
            result = subprocess.run(['bash', str(SCRIPT)], cwd=self.repo, env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((self.repo / 'output').exists())

    def test_invalid_revisions_fail(self):
        for base, candidate in (('invalid-base', None), (None, 'invalid-head')):
            with self.subTest(base=base, candidate=candidate):
                result, output = self.decision([], base, candidate)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('run_native=false', output)


if __name__ == '__main__':
    unittest.main()
