"""Challenge helper authentication before any helper code can execute."""
from pathlib import Path
import subprocess
import sys
import unittest

REPLAY = Path(__file__).with_name("wording_replay.py")

# Each case gets a fresh interpreter: audit hooks and sys.modules are process-wide.
PROBE = r'''
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("replay_under_test", sys.argv[1])
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
case = sys.argv[2]
with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    here = root / "benchmarks/frontend-lab/trace-exact-lines-diagnostic"
    predecessor = here.with_name("trace-direct-visibility")
    here.mkdir(parents=True)
    predecessor.mkdir()
    marker = root / "unauthenticated-execution"
    support = predecessor / "supported_replay.py"
    # The frozen source stops before downstream scoring or imports.
    raw = b"raise RuntimeError('exact frozen blob executed')\n"
    malicious = ("from pathlib import Path\nPath(" + repr(str(marker)) +
                 ").write_text('executed')\nraise RuntimeError('shadow executed')\n").encode()
    support.write_bytes(raw)
    if case == "changed predecessor":
        support.write_bytes(malicious)
    elif case == "symlink predecessor":
        target = root / "untrusted.py"
        target.write_bytes(raw)
        support.unlink()
        support.symlink_to(target)
    elif case == "local module":
        (here / support.name).write_bytes(malicious)
    elif case == "local package":
        package = here / support.stem
        package.mkdir()
        (package / "__init__.py").write_bytes(malicious)
    elif case == "cached module":
        cached = ModuleType("supported_replay")
        cached.execution_guard = lambda *args: marker.write_text("cached helper called")
        cached.trusted_inputs = lambda: {}
        sys.modules["supported_replay"] = cached
    elif case == "poisoned bytecode":
        from importlib._bootstrap_external import _code_to_timestamp_pyc
        cache = Path(importlib.util.cache_from_source(str(support)))
        cache.parent.mkdir()
        cache.write_bytes(_code_to_timestamp_pyc(compile(malicious, str(support), "exec"),
                                                int(support.stat().st_mtime), len(raw)))
    elif case != "clean":
        raise AssertionError(case)

    def git(directory, *args):
        if args == ("rev-parse", "HEAD"):
            return replay.DECODER_COMMIT.encode()
        if args == ("status", "--porcelain"):
            return b""
        assert args[0] == "show", args
        if args[1].endswith("/freeze.json"):
            return json.dumps(dict(diagnostic_inputs={}, predecessor_inputs={})).encode()
        assert args[1].endswith("/trace-direct-visibility/supported_replay.py"), args
        return raw

    expected = {support: raw, here / "freeze.json": b'{}'}
    with (patch.object(replay, "HERE", here), patch.object(replay, "git", git),
          patch.object(replay, "authenticated_inputs", return_value=expected)):
        try:
            replay.replay(root, root, root, root)
        except (ValueError, RuntimeError) as error:
            if case in ("clean", "poisoned bytecode"):
                assert type(error) is RuntimeError and str(error) == "exact frozen blob executed", repr(error)
            else:
                assert type(error) is ValueError and "import shadow" in str(error), repr(error)
        else:
            raise AssertionError("Expected rejection or frozen execution sentinel")
    assert not marker.exists(), "Unauthenticated helper executed before rejection"
'''


class BootstrapTest(unittest.TestCase):
    def probe(self, case):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", PROBE, str(REPLAY), case],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_changed_helper_rejected_before_execution(self):
        self.probe("changed predecessor")

    def test_symlink_and_import_shadows_rejected(self):
        for case in ("symlink predecessor", "local module", "local package", "cached module"):
            with self.subTest(case=case):
                self.probe(case)

    def test_executes_frozen_bytes_without_loading_bytecode(self):
        for case in ("clean", "poisoned bytecode"):
            with self.subTest(case=case):
                self.probe(case)


if __name__ == "__main__":
    unittest.main()
