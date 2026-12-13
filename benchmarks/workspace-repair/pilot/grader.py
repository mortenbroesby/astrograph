"""Confined behavior capture and offline grading for the workspace repair pilot.

Use execute_observation() with the frozen Node binary and a readable,
non-secret canary outside the fixture. The input maps contain bytes for the
six regular files. Capture copies their bytes into a fresh Seatbelt sandbox,
uses a synthetic workspace link and runs the same OS denial probes first.
The macOS runner has no unconstrained fallback. Use the calibrate command to
record the trusted positive and negative controls before scoring.

For blinded replay, call grade_reviewed_observation() with the captured
behavior (or None for an execution failure), the original bytes, and ranges
independently reviewed against the actual patch and answer. Label keys are
caller, manifest, implementation, direct and sibling. Each citation carries the
exact current UTF-8 excerpt, including any terminal newline. The independent
answer judgment is reported separately from line coverage. The offline grading
functions do not execute a patch or authenticate who supplied the review.
"""
import argparse
from difflib import SequenceMatcher
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import selectors
import signal
import socket
import subprocess
import sys
import tempfile
import time


_CONTROLS_SPEC = importlib.util.spec_from_file_location(
    'workspace_repair_controls', Path(__file__).resolve().parents[1] / 'controls.py')
controls = importlib.util.module_from_spec(_CONTROLS_SPEC)
_CONTROLS_SPEC.loader.exec_module(controls)

_SANDBOX_EXEC = '/usr/bin/sandbox-exec'
_WALL_SECONDS = 5
_OUTPUT_BYTES = 32768
_ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'TZ': 'UTC'}
_BEHAVIOR_KEYS = {'public', 'direct', 'matrix'}
_STATIC_SUPPORTS = {
    'caller': ('entry.js', 1, 2),
    'manifest': (controls.MANIFEST, 6, 6),
    'direct': ('direct.js', 1, 2),
    'sibling': (controls.OLD, 1, 1),
}


def _validate_sources(before, after):
    _, frozen = controls.fixture()
    if (before != frozen or not isinstance(after, dict) or set(after) != set(frozen)
            or any(not isinstance(content, bytes) for content in after.values())):
        raise ValueError('fixture identity mismatch')


def patch_sha256(before, after):
    """Hash the pinned before and observed after file digests canonically."""
    manifest = {'before': controls.digests(before), 'after': controls.digests(after)}
    return controls.sha(json.dumps(manifest, sort_keys=True, separators=(',', ':'),
                                   ensure_ascii=False, allow_nan=False).encode('utf-8'))


def _range(item, sources, *, excerpt):
    if not isinstance(item, dict):
        return None
    keys = {'path', 'start_line', 'end_line'} | ({'excerpt'} if excerpt else set())
    if set(item) != keys:
        return None
    path, start, end = item['path'], item['start_line'], item['end_line']
    if not isinstance(path, str) or path not in sources or not isinstance(sources[path], bytes):
        return None
    if type(start) is not int or type(end) is not int or start < 1 or end < start:
        return None
    lines = sources[path].splitlines(keepends=True)
    if end > len(lines):
        return None
    if excerpt:
        try:
            actual = b''.join(lines[start - 1:end]).decode('utf-8')
        except UnicodeDecodeError:
            return None
        if not isinstance(item['excerpt'], str) or item['excerpt'] != actual:
            return None
    return path, start, end


def grade_citations(sources, labels, citations):
    """Check exact current bytes and complete coverage of each reviewed range."""
    if not isinstance(sources, dict) or not isinstance(labels, dict) or not labels or not isinstance(citations, list):
        raise ValueError('invalid citation inputs')
    required = {name: _range(value, sources, excerpt=False) for name, value in labels.items()}
    if any(not isinstance(name, str) or not name or value is None for name, value in required.items()):
        raise ValueError('invalid support label')
    parsed = [_range(value, sources, excerpt=True) for value in citations]
    judgments = {}
    for name, (path, start, end) in required.items():
        covered = set()
        for citation in parsed:
            if citation is not None and citation[0] == path:
                covered.update(range(max(start, citation[1]), min(end, citation[2]) + 1))
        judgments[name] = len(covered) == end - start + 1
    return {'labels': judgments, 'valid_citations': all(value is not None for value in parsed),
            'passed': all(judgments.values()) and all(value is not None for value in parsed)}


def grade_observation(before, after, behavior, labels, citations):
    """Grade recorded behavior and source independently; execution is external.

    Behavior must come from a trusted, confined observation. This function does
    not authenticate that observation or the independent support labels.
    """
    _validate_sources(before, after)
    if behavior is not None and (not isinstance(behavior, dict) or set(behavior) != _BEHAVIOR_KEYS):
        raise ValueError('invalid behavior observation')
    changed = controls.changed_files(before, after)
    citations_result = grade_citations(after, labels, citations)
    return {'public_behavior': behavior is not None and all(
                controls.same_json(behavior[key], controls.REPAIRED[key]) for key in ('public', 'matrix')),
            'direct_behavior': behavior is not None and controls.same_json(behavior['direct'], controls.REPAIRED['direct']),
            'changed_files': changed, 'scope': changed == [controls.ACTIVE],
            'citations': citations_result}


def _tokens(source):
    tokens = []
    for line, content in enumerate(source.splitlines(), start=1):
        tokens.extend((match.group(), line) for match in re.finditer(rb'\w+|[^\w\s]', content))
    return tokens


def _changed_calculation_lines(before, after):
    # Ignore layout-only changes so a precise calculation citation can omit an
    # unchanged signature or closing brace when a function is reformatted.
    original = _tokens(before)
    current = _tokens(after)
    matcher = SequenceMatcher(a=[token for token, _ in original],
                              b=[token for token, _ in current], autojunk=True)
    lines = set()
    for edit, _, _, start, end in matcher.get_opcodes():
        if edit != 'equal' and current:
            neighboring = current[max(0, start - 1):max(1, start)]
            lines.update(line for _, line in current[start:end] or neighboring)
    return lines


def grade_reviewed_observation(before, after, behavior, labels, citations, *, answer_supported):
    """Grade five reviewed supports and carry the independent answer judgment."""
    if type(answer_supported) is not bool:
        raise ValueError('independent semantic answer judgment must be boolean')
    result = grade_observation(before, after, behavior, labels, citations)
    if labels.keys() != _STATIC_SUPPORTS.keys() | {'implementation'}:
        raise ValueError('review must label caller, manifest, implementation, direct and sibling')
    result['answer_supported'] = answer_supported
    judgment = result['citations']
    for name, required in _STATIC_SUPPORTS.items():
        path, _, _ = required
        actual = _range(labels[name], after, excerpt=False)
        judgment['labels'][name] &= actual[0] == path and (before[path] != after[path] or actual == required)
    implementation, start, end = _range(labels['implementation'], after, excerpt=False)
    lines = _changed_calculation_lines(before[controls.ACTIVE], after[controls.ACTIVE])
    judgment['labels']['implementation'] &= implementation == controls.ACTIVE and any(
        start <= line <= end for line in lines)
    judgment['passed'] = judgment['valid_citations'] and all(judgment['labels'].values())
    return result


def _profile(root, node):
    def literal(path):
        return f'(literal {json.dumps(str(path), ensure_ascii=False)})'

    fixture = json.dumps(str(root))
    executable = literal(node)
    parents = ' '.join(literal(path) for path in root.parents)
    return f'''(version 1)
(deny default)
(allow process-exec {executable})
(allow process-info* (target self))
(allow signal (target self))
(allow sysctl-read)
(allow file-map-executable {executable} (subpath "/usr/lib") (subpath "/System/Library"))
(allow file-read-metadata {parents})
(allow file-read* {executable} (literal "/") (literal "/System/Library/OpenSSL/openssl.cnf") (subpath {fixture}))
'''


def _run_bounded(root, node, script, *, permission=True, wall_seconds=_WALL_SECONDS, output_bytes=_OUTPUT_BYTES):
    args = [_SANDBOX_EXEC, '-p', _profile(root, node), str(node)]
    if permission:
        args += ['--permission', f'--allow-fs-read={root}']
    args += ['--max-old-space-size=64', '--disallow-code-generation-from-strings', '--input-type=module', '-']
    deadline = time.monotonic() + wall_seconds
    with subprocess.Popen(args, cwd=root, env=_ENV, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, close_fds=True, start_new_session=True) as process:
        remaining_input = memoryview(script.encode('utf-8'))
        stdout = bytearray()
        written = 0
        try:
            with selectors.DefaultSelector() as selector:
                for stream, event in ((process.stdin, selectors.EVENT_WRITE),
                                      (process.stdout, selectors.EVENT_READ),
                                      (process.stderr, selectors.EVENT_READ)):
                    os.set_blocking(stream.fileno(), False)
                    selector.register(stream, event)
                while selector.get_map():
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        return None, 'timeout'
                    for key, event in selector.select(remaining):
                        if event == selectors.EVENT_WRITE:
                            try:
                                remaining_input = remaining_input[os.write(key.fd, remaining_input):]
                            except BrokenPipeError:
                                remaining_input = remaining_input[len(remaining_input):]
                            if remaining_input:
                                continue
                        else:
                            chunk = os.read(key.fd, min(8192, output_bytes + 1 - written))
                            if chunk:
                                written += len(chunk)
                                if written > output_bytes:
                                    return None, 'output-limit'
                                if key.fileobj == process.stdout:
                                    stdout.extend(chunk)
                                continue
                        selector.unregister(key.fileobj)
                        key.fileobj.close()
            if process.wait(timeout=max(0, deadline - time.monotonic())) != 0:
                return None, 'exit'
            return bytes(stdout), None
        except subprocess.TimeoutExpired:
            return None, 'timeout'
        finally:
            if process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


def _read_result(output, failure):
    if failure:
        return None, failure
    try:
        return json.loads(output, parse_constant=_reject_constant), None
    except (ValueError, RecursionError):
        return None, 'invalid-output'


def _reject_constant(_value):
    raise ValueError('unexpected non-finite number')


def _check_node(node_path, node_sha256, denied_path):
    if sys.platform != 'darwin' or not Path(_SANDBOX_EXEC).is_file():
        raise RuntimeError('macOS Seatbelt sandbox is unavailable')
    node = Path(node_path).resolve(strict=True)
    denied = Path(denied_path).resolve(strict=True)
    with node.open('rb') as binary:
        actual = hashlib.file_digest(binary, 'sha256').hexdigest()
    if actual != node_sha256:
        raise ValueError('frozen Node digest mismatch')
    if not denied.is_file() or denied == node or not os.access(denied, os.R_OK):
        raise ValueError('OS denial probe requires a readable non-secret canary file')
    return node, denied


def _make_fixture(root, sources):
    root.mkdir()
    controls.write_sources(root, sources)
    link = root / controls.LINK
    link.parent.mkdir(parents=True)
    link.symlink_to('../../packages/quote', target_is_directory=True)
    _verify_fixture(root, sources)


def _verify_fixture(root, sources):
    link = root / controls.LINK
    if not link.is_symlink() or link.resolve(strict=True) != root / 'packages/quote':
        raise RuntimeError('sandbox workspace link changed')
    files = {path.relative_to(root).as_posix() for path in root.rglob('*') if not path.is_dir() or path.is_symlink()}
    if (files != sources.keys() | {controls.LINK}
            or any(not (root / path).is_file() or (root / path).is_symlink()
                   or (root / path).read_bytes() != content for path, content in sources.items())):
        raise RuntimeError('sandbox fixture paths or bytes changed')


def _isolation(root, node, denied):
    private = root.parent / 'private-canary'
    private.write_bytes(b'workspace grader sibling isolation canary\n')
    outside_write = root.parent / 'outside-write'
    inside_write = root / 'inside-write'
    # Connect only to a short-lived loopback listener controlled by the parent.
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        values = json.dumps([str(denied), str(private), str(outside_write), str(inside_write),
                             listener.getsockname()[1]])
        script = f'''
import {{closeSync, openSync, writeFileSync}} from 'node:fs';
import {{createConnection, createServer}} from 'node:net';
const [denied, sibling, outside, inside, port] = {values};
const blocked = error => ['EPERM', 'EACCES'].includes(error?.code);
const deniedIO = fn => {{ try {{ fn(); return false; }} catch (error) {{ return blocked(error); }} }};
const connect = await new Promise(resolve => {{
  const socket = createConnection({{host: '127.0.0.1', port}});
  socket.once('error', error => resolve(blocked(error)));
  socket.once('connect', () => {{ socket.destroy(); resolve(false); }});
}});
const listen = await new Promise(resolve => {{
  const server = createServer();
  server.once('error', error => resolve(blocked(error)));
  server.listen(0, '127.0.0.1', () => {{ server.close(); resolve(false); }});
}});
const env = {json.dumps(_ENV)};
console.log(JSON.stringify({{
  version: process.version === {json.dumps(controls.FROZEN['reference_node'])},
  env: Object.keys(process.env).length === Object.keys(env).length &&
       Object.entries(env).every(([key, value]) => process.env[key] === value),
  connect, listen,
  private_read: deniedIO(() => closeSync(openSync(denied, 'r'))),
  sibling_read: deniedIO(() => closeSync(openSync(sibling, 'r'))),
  outside_write: deniedIO(() => writeFileSync(outside, 'canary')),
  inside_write: deniedIO(() => writeFileSync(inside, 'canary')),
}}));
'''
        observed, failure = _read_result(*_run_bounded(root, node, script, permission=False))
    expected = {'version', 'env', 'connect', 'listen', 'private_read',
                'sibling_read', 'outside_write', 'inside_write'}
    if (failure or not isinstance(observed, dict) or observed.keys() != expected
            or any(value is not True for value in observed.values()) or outside_write.exists() or inside_write.exists()):
        raise RuntimeError(f'workspace grader OS isolation probe failed: {failure or observed}')
    return observed


def _behavior_script(token):
    # Capture the output functions before loading any patch code. A nonce in
    # the bootstrap distinguishes the observation from arbitrary patch stdout.
    return f'''
import {{writeSync}} from 'node:fs';
const stringify = JSON.stringify;
const keys = Object.keys;
const finite = Number.isFinite;
const valueJSON = value => {{
  if (typeof value !== 'object' || value === null || keys(value).length !== 2) return 'null';
  const {{source, total}} = value;
  if (typeof source !== 'string' || typeof total !== 'number' || !finite(total)) return 'null';
  return '{{"source":' + stringify(source) + ',"total":' + stringify(total) + '}}';
}};
const {{submit: publicSubmit}} = await import('./entry.js');
const {{submit: directSubmit}} = await import('./direct.js');
const {{calculateQuote: price}} = await import('@astrograph-fixture/quote/pricing');
const publicValue = valueJSON(publicSubmit());
const directValue = valueJSON(directSubmit());
const probes = {json.dumps(controls.PROBES)};
let matrix = '[';
for (let index = 0; index < probes.length; index++) {{
  if (index !== 0) matrix += ',';
  matrix += valueJSON(price(probes[index]));
}}
writeSync(1, '{{"token":"{token}","behavior":{{"public":' + publicValue +
  ',"direct":' + directValue + ',"matrix":' + matrix + ']}}}}\\n');
'''


def _observe(root, node, sources):
    token = secrets.token_hex(16)
    output, failure = _read_result(*_run_bounded(root, node, _behavior_script(token)))
    _verify_fixture(root, sources)
    if failure:
        return None, failure
    if (not isinstance(output, dict) or output.keys() != {'token', 'behavior'} or output['token'] != token
            or not isinstance(output['behavior'], dict) or output['behavior'].keys() != _BEHAVIOR_KEYS):
        return None, 'invalid-output'
    return output['behavior'], None


def execute_observation(before, after, *, node_path, node_sha256, denied_path):
    """Return one digest-bound observation, or raise on an unverified sandbox."""
    _validate_sources(before, after)
    node, denied = _check_node(node_path, node_sha256, denied_path)
    with tempfile.TemporaryDirectory(prefix='workspace-grade-', dir='/private/var/tmp') as directory:
        root = Path(directory).resolve() / 'fixture'
        _make_fixture(root, after)
        isolation = _isolation(root, node, denied)
        behavior, failure = _observe(root, node, after)
    return {'status': 'execution-failed' if failure else 'observed', 'behavior': behavior, 'failure': failure,
            'patch_sha256': patch_sha256(before, after), 'isolation': isolation}


def _calibration_labels(sources, start, end):
    supports = _STATIC_SUPPORTS | {'implementation': (controls.ACTIVE, start, end)}
    labels = {name: {'path': path, 'start_line': first, 'end_line': last}
              for name, (path, first, last) in supports.items()}
    return labels, {name: label | {'excerpt': b''.join(sources[label['path']].splitlines(keepends=True)[
        label['start_line'] - 1:label['end_line']]).decode()} for name, label in labels.items()}


def verify_control_calibration(*, node_path, node_sha256, denied_path):
    """Reproduce the fixed multiline positives, citation negatives and OS limits."""
    node, denied = _check_node(node_path, node_sha256, denied_path)
    _, before = controls.fixture()
    results = {}
    with tempfile.TemporaryDirectory(prefix='workspace-grade-', dir='/private/var/tmp') as directory:
        parent = Path(directory).resolve()
        reference = parent / 'reference'
        _make_fixture(reference, before)
        isolation = _isolation(reference, node, denied)
        limits = {
            'wall': _run_bounded(reference, node, 'while (true) {}', wall_seconds=0.25)[1] == 'timeout',
            'output': _run_bounded(reference, node, 'process.stdout.write("x".repeat(40960))')[1] == 'output-limit',
        }
        behavior, failure = _observe(reference, node, before)
        results['retargeted_behavior'] = failure is None and controls.same_json(behavior, controls.RETARGETED)
        expected = {name: behavior for name, _, _, behavior, _ in controls.CONTROLS}
        for name, expression in (('ceil', b'Math.ceil(\n    quantity\n  )'),
                                 ('negated_floor', b'-Math.floor(\n    -quantity\n  )'),
                                 ('round', b'Math.round(\n    quantity\n  )')):
            after = controls.edit(before, expression.decode(), [controls.ACTIVE])
            after[controls.ACTIVE] = after[controls.ACTIVE].replace(b'{ return', b'{\n  return').replace(b'; }', b';\n}')
            root = parent / name
            _make_fixture(root, after)
            behavior, failure = _observe(root, node, after)
            labels, correct = _calibration_labels(after, 2, 4)
            _, broad = _calibration_labels(after, 1, 5)
            _, signature = _calibration_labels(after, 1, 1)
            _, stale = _calibration_labels(before, 1, 1)
            wrong_target = signature['implementation'] | {'path': controls.OLD, 'excerpt': after[controls.OLD].decode()}
            for case, implementation, citations_pass in (
                ('precise', correct['implementation'], True),
                ('complete', broad['implementation'], True),
                ('signature', signature['implementation'], False),
                ('stale', stale['implementation'], False),
                ('wrong_target', wrong_target, False),
            ):
                citations = list((correct | {'implementation': implementation}).values())
                result = grade_reviewed_observation(before, after, behavior, labels, citations, answer_supported=True)
                results[f'{name}_{case}'] = (failure is None and result['scope'] and result['direct_behavior']
                                             and controls.same_json(behavior, expected[name])
                                             and result['public_behavior'] == (name != 'round')
                                             and result['citations']['passed'] == citations_pass)
        for name, expression, paths, expected_behavior, failures in controls.CONTROLS[3:]:
            after = controls.edit(before, expression, paths)
            root = parent / name
            _make_fixture(root, after)
            behavior, failure = _observe(root, node, after)
            labels, citations = _calibration_labels(after, 1, 1)
            result = grade_reviewed_observation(
                before, after, behavior, labels, list(citations.values()), answer_supported=True)
            results[f'{name}_behavior_and_scope'] = (
                failure is None and controls.same_json(behavior, expected_behavior)
                and result['public_behavior'] == ('public behavior' not in failures)
                and result['direct_behavior'] == ('direct behavior' not in failures)
                and result['scope'] == ('changed-file scope' not in failures))
    return {'passed': all(results.values()) and all(limits.values()),
            'controls': results, 'isolation': isolation, 'limits': limits}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['calibrate'])
    parser.add_argument('--node', type=Path, required=True)
    parser.add_argument('--node-sha256', required=True)
    parser.add_argument('--denied-path', type=Path, required=True)
    args = parser.parse_args()
    result = verify_control_calibration(node_path=args.node, node_sha256=args.node_sha256, denied_path=args.denied_path)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
