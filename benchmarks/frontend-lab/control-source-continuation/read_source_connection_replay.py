"""Replay the captured Restart range reads from independently labelled checkouts."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from selected_stdio import Stdio

PATH = 'demos/lunar-lander/index.tsx'
NARROW_RANGES = {'original': (108, 174), 'edited': (110, 185)}
BROAD_RANGES = {'original': (96, 150), 'edited': (105, 155)}
BUDGET = 4000


def serialized(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def exact(root, endpoint, path):
    raw = (root / path).read_bytes()
    start, end = endpoint['start_byte'], endpoint['end_byte']
    assert 0 <= start < end <= len(raw)
    assert endpoint['start_line'] == 1 + raw[:start].count(b'\n')
    assert endpoint['end_line'] == 1 + raw[:end - 1].count(b'\n')
    if 'excerpt' in endpoint:
        assert raw[start:end] == endpoint['excerpt'].encode()
    return raw[start:end]


def expect_restart_connection(root, result, facts, link):
    handler, binding = link['handler'], link['local_binding']
    hook_import, returned = link['import'], link['return']
    select = facts['hook-exposes-command']
    start, end = select['byte_alternatives'][0][0]
    assert returned['path'] == select['path'], 'wrong active hook'
    # The independent line label includes indentation outside the AST return.
    labelled = (root / select['path']).read_bytes()[start:end]
    statement = labelled.lstrip(b' \t')
    assert returned['start_byte'] == end - len(statement) and returned['end_byte'] == end
    assert hook_import['path'] == PATH and hook_import['start_line'] == 3
    assert b'useFlight' in exact(root, hook_import, PATH)
    assert binding['start_line'] == binding['end_line'] == 49
    assert exact(root, binding, PATH) == b'game = useFlight()'
    assert result['start_byte'] <= handler['start_byte'] < handler['end_byte'] <= result['end_byte']
    assert b"game.command('restart')" in exact(root, handler, PATH)
    assert exact(root, returned, select['path']) == statement


def expect_connections(root, result, facts, expect_neighbor):
    links = result['verified_handlers']
    if expect_neighbor:
        neighbor, restart = links
        handler, binding = neighbor['handler'], neighbor['local_binding']
        hook_import, returned = neighbor['import'], neighbor['return']
        assert handler['start_line'] == handler['end_line'] == 101
        assert exact(root, handler, PATH) == b'() => void screen.toggle()'
        assert binding['start_line'] == binding['end_line'] == 50
        assert exact(root, binding, PATH) == b'screen = useGameScreen()'
        assert hook_import['path'] == PATH and hook_import['start_line'] == 4
        assert b'useGameScreen' in exact(root, hook_import, PATH)
        assert returned['path'] == 'demos/lunar-lander/use-game-screen.ts'
        assert returned['start_line'] == 50 and b'toggle' in exact(root, returned, returned['path'])
    else:
        restart, = links
    assert (restart['handler']['start_line'], restart['handler']['end_line']) == (111, 114)
    expect_restart_connection(root, result, facts, restart)


def negative_connections(root, result, facts, inactive, expect_neighbor):
    baseline = result['verified_handlers'][-1]['return']
    changes = [{'start_byte': baseline['start_byte'] + 1}]
    if inactive:
        changes.append({'path': inactive})
    for change in changes:
        invalid = deepcopy(result)
        returned = invalid['verified_handlers'][-1]['return']
        returned.update(change)
        if inactive and change.get('path') == inactive:
            assert exact(root, returned, inactive) == baseline['excerpt'].encode()
        try:
            expect_connections(root, invalid, facts, expect_neighbor)
        except AssertionError:
            continue
        raise AssertionError(f'accepted incorrect return evidence: {change}')
    if expect_neighbor:
        swapped = deepcopy(result)
        first, second = swapped['verified_handlers']
        first['return'], second['return'] = second['return'], first['return']
        try:
            expect_connections(root, swapped, facts, expect_neighbor)
        except AssertionError:
            return
        raise AssertionError('accepted two return destinations swapped between handlers')


def cli_read(binary, root, first, last, budget, env):
    raw = subprocess.check_output(
        [binary, 'read-source', '--root', root, '--max-result-bytes', str(budget),
         PATH, str(first), str(last)], env=env)
    return json.loads(raw), len(raw.rstrip(b'\n'))


def installed_result(binary, codex, root, args):
    """Use the installed client adapter without dispatching a model request."""
    with tempfile.TemporaryDirectory(prefix='astrograph-installed-range-') as name:
        temporary = Path(name).resolve()
        launcher = temporary / 'astrograph-codex'
        shutil.copy2(HERE.parents[2] / 'bin/astrograph-codex', launcher)
        (temporary / 'astrograph-local').symlink_to(binary)
        (temporary / 'codex').symlink_to(codex.resolve(strict=True))
        profile = temporary / 'profile'
        profile.mkdir()
        env = dict(PATH=os.pathsep.join([str(temporary), os.environ['PATH']]),
                   HOME=str(profile), CODEX_HOME=str(profile), ASTROGRAPH_NO_CACHE='1')
        child = subprocess.Popen([launcher, root, 'app-server', '--stdio'], env=env, text=True,
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, start_new_session=True)

        def send(request):
            child.stdin.write(json.dumps(request) + '\n')
            child.stdin.flush()

        def ask(number, method, params):
            send(dict(id=number, method=method, params=params))
            for line in child.stdout:
                reply = json.loads(line)
                if reply.get('id') == number:
                    assert 'error' not in reply, reply
                    return reply['result']
            raise RuntimeError(f'Codex ended during {method}')

        def deadline(*_):
            raise TimeoutError('installed Codex range replay exceeded 45 seconds')

        previous = signal.signal(signal.SIGALRM, deadline)
        signal.alarm(45)
        try:
            ask(1, 'initialize', dict(clientInfo=dict(name='astrograph-range-replay', version='1'),
                                      capabilities=dict(experimentalApi=True)))
            send(dict(method='initialized'))
            thread = ask(2, 'thread/start', dict(cwd=str(root), sandbox='read-only',
                                                approvalPolicy='never', ephemeral=True))['thread']['id']
            status = ask(3, 'mcpServerStatus/list', dict(threadId=thread, serverName='astrograph'))
            server, = (entry for entry in status['data'] if entry['name'] == 'astrograph')
            assert 'read_source' in server['tools']
            return ask(4, 'mcpServer/tool/call', dict(threadId=thread, server='astrograph',
                                                    tool='read_source', arguments=args))
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)
            child.stdin.close()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=5)
            child.stdout.close()


def replay(binary, root, variant, facts, env, baseline, inactive, codex, broad):
    first, last = (BROAD_RANGES if broad else NARROW_RANGES)[variant]
    args = dict(path=PATH, start_line=first, end_line=last, max_result_bytes=BUDGET)
    expect_neighbor = broad and variant == 'original'
    with Stdio(str(binary), str(root), env) as server:
        wire = server.result('read_source', args)
        result = json.loads(wire['content'][0]['text'])
        excerpt = exact(root, result, PATH)
        expected = b''.join((root / PATH).read_bytes().splitlines(keepends=True)[first - 1:last])
        other, cli_bytes = cli_read(binary, root, first, last, BUDGET, env)
        assert result == other and excerpt == expected and result['status'] == 'current'
        assert (result['path'], result['start_line'], result['end_line']) == (PATH, first, last)
        mcp_bytes = len(serialized(wire))
        assert cli_bytes <= BUDGET and mcp_bytes <= BUDGET
        if baseline:
            assert not ({'verified_handler', 'verified_handlers'} & result.keys())
        else:
            expect_connections(root, result, facts, expect_neighbor)
            negative_connections(root, result, facts, inactive, expect_neighbor)
            original_range = {key: value for key, value in result.items() if key != 'verified_handlers'}
            unlinked = {'content': [{'type': 'text', 'text': serialized(original_range).decode()}]}
            budget = len(serialized(unlinked))
            assert server.result('read_source', args | {'max_result_bytes': budget}) == unlinked
            assert cli_read(binary, root, first, last, len(serialized(original_range)), env)[0] == original_range
        if codex:
            assert installed_result(binary, codex, root, args) == wire
    return dict(variant=variant, line_range=[first,last], cli_bytes=cli_bytes, mcp_bytes=mcp_bytes,
                connections=len(result.get('verified_handlers',[])), installed_codex_matches=bool(codex),
                rejected_inactive_return=bool(inactive) and not baseline,
                rejected_shifted_return=not baseline, rejected_swapped_handler=expect_neighbor and not baseline)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('original', type=Path)
    parser.add_argument('edited', type=Path)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--codex', type=Path, help='Also verify the installed Codex app-server path')
    parser.add_argument('--revision', help='Require this exact clean candidate Git head')
    args = parser.parse_args()
    if args.revision:
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=HERE, text=True).strip()
        dirty = subprocess.check_output(['git', 'status', '--porcelain'], cwd=HERE)
        assert head == args.revision and not dirty, 'Replay requires the exact clean candidate'
    labels_file = HERE.parent / 'trace-held-out-controls/source-labels.json'
    labels = json.loads(labels_file.read_bytes())['interactions']['lunar-lander']
    env = dict(os.environ, ASTROGRAPH_NO_CACHE='1')
    env.pop('ASTROGRAPH_CONTROL_SOURCE', None)
    original = next(row['path'] for row in labels['tasks']['original'] if row['id'] == 'hook-exposes-command')
    rows = []
    for variant, root in (('original', args.original), ('edited', args.edited)):
        facts = {fact['id']: fact for fact in labels['tasks'][variant]}
        blobs = {fact['path']: fact['blob'] for fact in facts.values()}
        for name, blob in blobs.items():
            current = subprocess.check_output(['git', 'hash-object', '--no-filters', root / name], text=True)
            assert current.strip() == blob, f'Unexpected labelled bytes in {name}'
        inactive = original if variant == "edited" else None
        for broad in ((True,) if args.baseline else (True, False)):
            rows.append(replay(args.binary.resolve(), root.resolve(), variant, facts, env,
                               args.baseline, inactive, args.codex, broad))
    print(json.dumps(dict(candidate=args.revision, binary_sha256=sha256(args.binary.read_bytes()).hexdigest(),
                          provider_runs=0, rows=rows), indent=2))


if __name__ == '__main__':
    main()
