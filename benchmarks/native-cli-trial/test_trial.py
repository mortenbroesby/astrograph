"""Negative controls for byte verification and the preflight citation gate."""
import copy
import json
import shlex
from argparse import Namespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from audit import cli_argv, cli_retrieval, scope_ok
from preflight import coverage, digest, prepare, validate_executables, validate_fixture, validate_source
from probe import exact, HERE


class TrialTests(unittest.TestCase):
    def scope_fixture(self):
        corpus = Path('/private/var/tmp/stage/corpus')
        slot = Path('/private/tmp/receipts/slot-1')
        executable = '/opt/codex/bin/codex'
        helper = '/opt/codex/codex-resources/zsh/bin/zsh'
        arg0 = str(slot / 'client-config/tmp/arg0/codex-arg0Ab123')
        config = dict(type='session_configured', cwd=str(corpus), approval_policy='never',
                      active_permission_profile=dict(id='trial'),
                      permission_profile=dict(type='managed', network='restricted',
                          file_system=dict(type='restricted', entries=[
                              dict(path=dict(type='special', value=dict(kind='root')), access='read'),
                              *[dict(path=dict(type='path', path=path), access=access)
                                for path, access in [(str(corpus), 'read'), ('/Users', 'deny'),
                                                     (helper, 'read'), (arg0, 'read')]]])))
        plan = dict(argv=['permissions.trial.filesystem={":root"="read",'
                         '"/Users"="deny",' + json.dumps(str(corpus)) + '="read"}'])
        return config, corpus, slot, plan, executable

    def test_scope_accepts_only_restricted_filesystem(self):
        config, corpus, slot, plan, executable = self.scope_fixture()
        with patch('shutil.which', return_value=executable):
            self.assertTrue(scope_ok(config, corpus, plan, slot))
            config['permission_profile']['file_system']['type'] = 'unrestricted'
            self.assertFalse(scope_ok(config, corpus, plan, slot))

    def test_scope_rejects_unrelated_helper_and_arg0_paths(self):
        config, corpus, slot, plan, executable = self.scope_fixture()
        for path in ['/unrelated/zsh/bin/zsh',
                     '/opt/codex/codex-resources/zsh/bin/zsh/extra',
                     '/private/tmp/receipts/slot-2/client-config/tmp/arg0/codex-arg0Ab123',
                     str(slot / 'client-config/tmp/arg0/codex-arg0'),
                     str(slot / 'client-config/tmp/arg0/codex-arg0Ab123/extra'),
                     str(slot / 'client-config/tmp/arg0/codex-arg0Ab_123')]:
            with self.subTest(path=path), patch('shutil.which', return_value=executable):
                wrong = copy.deepcopy(config)
                wrong['permission_profile']['file_system']['entries'].append(
                    dict(path=dict(type='path', path=path), access='read'))
                self.assertFalse(scope_ok(wrong, corpus, plan, slot))

    def test_cli_attribution_requires_direct_execution(self):
        binary = Path("/private/var/tmp/stage/tools/astrograph")
        def parse(script):
            return cli_argv(shlex.join(["/bin/zsh", "-lc", script]), binary)
        self.assertTrue(cli_retrieval(parse(f"{binary} search query")))
        self.assertFalse(cli_retrieval(parse(f"{binary} --help")))
        self.assertFalse(cli_retrieval(parse(f"{binary} search --help")))
        for script in (f"echo {binary}", f"shasum {binary}", f"{binary} search query; echo success"):
            with self.subTest(script=script):
                self.assertIsNone(parse(script))

    def test_dispatch_rechecks_client_and_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp).resolve()
            client = stage / "codex"
            binary = stage / "tools/astrograph"
            binary.parent.mkdir()
            client.write_bytes(b"client")
            binary.write_bytes(b"release")
            prepared = dict(client=str(client), client_sha256=digest(client), binary_sha256=digest(binary))
            plan = dict(argv=[str(client)], binary=str(binary), binary_sha256=digest(binary),
                        stage=str(stage), arm="cli")
            validate_executables(prepared, plan)
            for executable, detail in ((client, "client"), (binary, "release")):
                original = executable.read_bytes()
                executable.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, f"prepared {detail} hash differs"):
                    validate_executables(prepared, plan)
                executable.write_bytes(original)

    def test_unstaged_fixture_must_resolve_below_a_deny_rule(self):
        validate_fixture(Path("/private/tmp/fixture"))
        with self.assertRaisesRegex(ValueError, "explicitly denied"):
            validate_fixture(Path("/private/var/tmp/fixture"))

    def test_prepare_rejects_variant_root_outside_deny_rule(self):
        for variant in ("original", "edited"):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                fixture = root / "denied/fixture"
                fixture.mkdir(parents=True)
                outside = root / "outside"
                outside.mkdir()
                for name in ("original", "edited"):
                    if name == variant:
                        (fixture / name).symlink_to(outside, target_is_directory=True)
                    else:
                        (fixture / name).mkdir()
                with patch('preflight.PRIVATE_SOURCE_ROOTS', (root / "denied",)):
                    with patch('preflight.importlib.util.spec_from_file_location',
                               side_effect=AssertionError("unsafe source reached preparation")), \
                         self.assertRaisesRegex(ValueError, "explicitly denied"):
                        prepare(Namespace(fixture=fixture))

    def test_prepare_rejects_nested_source_directory_symlink(self):
        for variant in ("original", "edited"):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                fixture = Path(tmp).resolve()
                for name in ("original", "edited"):
                    (fixture / name).mkdir()
                target = fixture / "unlisted"
                target.mkdir()
                (target / "extra.ts").write_text("unlisted source")
                (fixture / variant / "nested").symlink_to(target, target_is_directory=True)
                with patch('preflight.importlib.util.spec_from_file_location',
                           side_effect=AssertionError("unsafe source reached preparation")), \
                     self.assertRaisesRegex(ValueError, "source contains symlink"):
                    prepare(Namespace(fixture=fixture))

    def test_source_returns_resolved_root_and_ignores_git_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "source"
            source.mkdir()
            (source / "one.ts").write_text("source")
            (source / "nested").mkdir()
            for directory in (source, source / "nested"):
                (directory / ".git").symlink_to(root / "missing", target_is_directory=True)
            alias = root / "alias"
            alias.symlink_to(source, target_is_directory=True)
            self.assertEqual(validate_source(alias), source)

    def test_exact_bytes_reject_character_coordinate_and_shift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = '// café 🍐\r\n'.encode()
            body = b'function paint() {}\r\n'
            (root / 'one.ts').write_bytes(prefix+body)
            row = dict(path='one.ts', start_byte=len(prefix), end_byte=len(prefix+body),
                       start_line=2, end_line=2, excerpt=body.decode())
            exact(root, row)
            wrong = dict(row, start_byte=len(prefix.decode()))
            with self.assertRaisesRegex(ValueError, 'excerpt differs'):
                exact(root, wrong)
            with self.assertRaises(ValueError):
                exact(root, dict(row, end_byte=row['end_byte']-1))

    def test_full_citations_and_wrong_active_sibling(self):
        facts = json.loads((HERE / 'freeze.json').read_bytes())['tasks']['birthday-edited']['facts']
        claims = [dict(text='CONTROL: no semantic pass implied.', citations=[
            dict(path=f['path'], start=f['lines'][0], end=f['lines'][1])]) for f in facts]
        self.assertTrue(coverage(json.dumps(dict(claims=claims)), facts))
        wrong = copy.deepcopy(claims)
        wrong[-1]['citations'][0]['path'] = 'demos/birthday-house/game.ts'
        self.assertFalse(coverage(json.dumps(dict(claims=wrong)), facts))
        self.assertFalse(coverage(json.dumps(dict(claims=claims[:-1])), facts))
        wrong = copy.deepcopy(claims)
        wrong[-1]['citations'][0]['start'] += 1
        self.assertFalse(coverage(json.dumps(dict(claims=wrong)), facts))

    def test_reject_long_or_unscoped_citations(self):
        for citation in [dict(path='../other.ts', start=1, end=2),
                         dict(path='/other.ts', start=1, end=2),
                         dict(path='other.ts', start=1, end=9),
                         dict(path='other.ts', start=True, end=2)]:
            with self.assertRaises(ValueError):
                coverage(json.dumps(dict(claims=[dict(text='control', citations=[citation])])), [])


if __name__ == '__main__':
    unittest.main()
