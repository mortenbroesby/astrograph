import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('parity', ROOT / 'rust/tests/verify_native_parity.py')
parity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parity)


class ParityTests(unittest.TestCase):
    def setUp(self):
        # Synthetic inputs intentionally model the actual job output without requiring receipts.
        self.revision = 'a' * 40
        self.metadata = {'headSha': self.revision, 'conclusion': 'success', 'databaseId': 1, 'jobs': []}
        self.logs = {}
        for i, name in enumerate(parity.JOBS, 1):
            self.metadata['jobs'].append({'name': name, 'databaseId': i, 'status': 'completed', 'conclusion': 'success'})
            lines = [f'test_{t} (__main__.WorktreeSearchTests.test_{t}) ... ' + ("skipped 'requires a filesystem with byte filenames'" if t == 'non_utf8_path_reports_partial' and name != 'rust' else 'ok') for t in parity.TESTS]
            image = 'ubuntu-26.04' if name == 'rust' else 'macos-15'
            lines.extend(['timestamp [command]/usr/bin/git log -1 --format=%H',
                          'timestamp ' + self.revision, 'timestamp Image: ' + image])
            if name != 'rust':
                lines.append('timestamp host: ' + name.split('(')[1].removesuffix(')'))
            profile = 'debug' if name == 'rust' else 'release'
            binary = f'target/{profile}/astrograph'
            lines.extend(['cargo fmt --all -- --check', 'cargo clippy --locked --all-targets -- -D warnings',
                          'cargo test --locked', 'cargo build --locked' + (' --release' if profile == 'release' else ''),
                          f'worktrees.py {binary} -v', f'selected_stdio.py {binary}',
                          f'declaration-trial/run.py {binary}', f'frontend-lab/retrieve.py {binary}',
                          f'native_stdio.py {binary}', 'Selected-source scenario passed in scan and persistent modes',
                          '"revision": "1f7ac856af8054cdc1fedd9a9d54637fb2415771"'])
            for root, source in parity.SOURCES.items():
                lines.extend([f'case volume={root} distinct=true', f'long-path root={root} sha256={parity.hashlib.sha256(source).hexdigest()} offsets=0:{len(source)} coverage=complete bytes=476 budget=1200'])
            self.logs[i] = '\n'.join(lines)

    def test_positive(self):
        self.assertEqual(len(parity.compare(self.metadata, self.logs, self.revision)['hosts']), 3)

    def test_macos_byte_filename_supported(self):
        self.logs[2] = self.logs[2].replace("skipped 'requires a filesystem with byte filenames'", 'ok')
        hosts = parity.compare(self.metadata, self.logs, self.revision)['hosts']
        self.assertIsNone(hosts[parity.JOBS[1]]['skip'])

    def test_swapped_native_logs(self):
        self.logs[2], self.logs[3] = self.logs[3], self.logs[2]
        with self.assertRaisesRegex(ValueError, 'wrong native host'):
            parity.compare(self.metadata, self.logs, self.revision)

    def test_negative_controls(self):
        variants = []
        m = copy.deepcopy(self.metadata); m['headSha'] = 'b' * 40; variants.append((m, self.logs))
        m = copy.deepcopy(self.metadata); m['jobs'].pop(); variants.append((m, self.logs))
        m = copy.deepcopy(self.metadata); m['jobs'].append(copy.deepcopy(m['jobs'][0])); variants.append((m, self.logs))
        m = copy.deepcopy(self.metadata); m['jobs'][0]['conclusion'] = 'failure'; variants.append((m, self.logs))
        variants.append((self.metadata, {i: s for i, s in self.logs.items() if i != 1}))
        variants.append((self.metadata, {i: s + '\n' + s for i, s in self.logs.items()}))
        for old, new in [('root=left', 'root=absent'), ('distinct=true', 'distinct=unknown'), ('... ok', "... skipped 'unexpected'"), ('offsets=0:23', 'offsets=1:23'), ('coverage=complete', 'coverage=partial'), ('bytes=476', 'bytes=1201')]:
            variants.append((self.metadata, {i: s.replace(old, new) for i, s in self.logs.items()}))
        digest = parity.hashlib.sha256(parity.SOURCES['left']).hexdigest()
        variants.append((self.metadata, {i: s.replace(digest, '0' * 64) for i, s in self.logs.items()}))
        for m, logs in variants:
            with self.subTest(metadata=m, logs=logs), self.assertRaises(ValueError):
                parity.compare(m, logs, self.revision)


if __name__ == '__main__':
    unittest.main()
