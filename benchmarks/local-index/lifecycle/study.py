"""Source-graded cache lifecycle experiment; no upstream excerpts are published."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mcp_client import initialize
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paired_resources import read_line, reap, stop
from search_grade import graded_hits

HERE = Path(__file__).resolve().parent
BASE = '4b3ec3998686e20ba68d58fa34f5ba2658a601b5'
CASES = {
    'fastapi': dict(revision='a64dfbbd21a445288ff583d58e1f646fe6baf3af',
                    query='middleware', path='fastapi/applications.py', old='middleware', new='middlewarZ',
                    upstream='https://github.com/fastapi/fastapi', license='MIT'),
    'zustand': dict(revision='0ea8be27db13019819fc1c0492e5b672dd7b6f4b',
                    query='useShallow', path='src/react/shallow.ts', old='useShallow', new='useShalloZ',
                    upstream='https://github.com/pmndrs/zustand', license='MIT'),
}
WORKLOADS = ['fastapi/lexical', 'zustand/lexical', 'zustand/declarations']
# SHA of the original collector used for the published pilot and full run.
ORIGINAL_PROTOCOL = 'c58f1e3ab3ef887d30bea0016cf51bab07e6ece1eb3fb0eddff0449a3218bcb3'
CORPUS_HASHES = {
    'fastapi': '80afe26c2786c7a2d1bdcd7bfc8c25b4b79467e7b050081e9f560830b32480b2',
    'zustand': '6c9c8c95058e5344a2bc5c9e50c89dc19f3a768fe15717915d1e416a08c1295f',
}
PHASES = ['cold', 'immediate', 'restart', 'edit', 'revert', 'rename', 'delete',
          'replacement', 'shared', 'unavailable']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(root):
    rows = [(p.relative_to(root).as_posix(), sha(p.read_bytes()))
            for p in sorted(root.rglob('*')) if p.is_file()]
    return dict(files=len(rows), bytes=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),
                sha256=sha(json.dumps(rows).encode()))


def grade(reply, root):
    hits = json.loads(reply['result']['content'][0]['text'])
    if hits:
        fingerprint, hits = graded_hits(reply, root)
    else:
        assert hits == [] and not reply['result'].get('isError')
        fingerprint = sha(json.dumps(dict(hits=[], coverage=reply['result']['structuredContent']['source_coverage']),
                                     sort_keys=True).encode())
    # Keep identities and coordinates, but no licensed source bodies in evidence.
    return dict(fingerprint=fingerprint, source_bytes_checked=True,
                coverage=reply['result']['structuredContent']['source_coverage'],
                hits=[{**{k: v for k, v in h.items() if k != 'excerpt'},
                       'excerpt_sha256': sha(h['excerpt'].encode())} for h in hits])


class Server:
    def __init__(self, binary, root, cache, enabled, diagnostics):
        self.root = root
        self.log = tempfile.TemporaryFile()
        env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache),
                   ASTROGRAPH_NO_CACHE='0' if enabled else '1',
                   ASTROGRAPH_INDEX_STATS='1' if diagnostics else '0')
        self.started = time.monotonic()
        self.p = subprocess.Popen([str(binary), 'serve', '--root', str(root)], env=env,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=self.log, start_new_session=True)
        try:
            initialize(self.p, lambda: read_line(self.p, 60))
        except BaseException:
            stop(self.p, 5)
            self.log.close()
            raise

    def request(self, query, mode, launch=False):
        started = time.monotonic()
        req = dict(jsonrpc='2.0', id=1, method='tools/call', params=dict(name='search_code',
                   arguments=dict(query=query, mode=mode, format='json', limit=5, max_result_bytes=8192)))
        self.p.stdin.write((json.dumps(req)+'\n').encode())
        self.p.stdin.flush()
        raw = read_line(self.p, 60)
        received = time.monotonic()
        reply = json.loads(raw)
        result = grade(reply, self.root)
        result.update(request_ms=(received-started)*1000,
                      receipt_ms=(received-(self.started if launch else started))*1000,
                      response_sha256=sha(raw), response_bytes=len(raw))
        return result, reply

    def close(self):
        started = time.monotonic()
        self.p.stdin.close()
        try:
            resources = reap(self.p, 60, True)
        except BaseException:
            stop(self.p, 5)
            raise
        self.log.seek(0)
        log = self.log.read().decode()
        self.log.close()
        self.p.stdout.close()
        assert self.p.returncode == 0
        return dict(shutdown_ms=(time.monotonic()-started)*1000, resources=resources, diagnostics=log)


def cache_size(cache):
    result = {}
    for path in sorted(cache.glob('*.sqlite3')):
        table = 'passages' if path.name.startswith('lexical') else 'declarations'
        try:
            with sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=0) as db:
                count, payload = db.execute(f'SELECT count(*), coalesce(sum(length(payload)),0) FROM {table}').fetchone()
            result[path.name] = dict(rows=count, payload_bytes=payload, file_bytes=path.stat().st_size)
        except sqlite3.Error as error:
            result[path.name] = dict(unavailable=type(error).__name__, file_bytes=path.stat().st_size)
    return result


def transform(root, case, phase, original):
    path = root / case['path']
    if phase == 'edit':
        st = path.stat()
        path.write_bytes(original.replace(case['old'].encode(), case['new'].encode()))
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
        assert path.stat().st_mtime_ns == st.st_mtime_ns and path.stat().st_size == len(original)
    elif phase == 'revert':
        path.write_bytes(original)
    elif phase == 'rename':
        path.rename(path.with_name('lifecycle-renamed'+path.suffix))
    elif phase == 'delete':
        path.with_name('lifecycle-renamed'+path.suffix).unlink()
    elif phase == 'replacement':
        replacement = path.with_suffix('.replacement')
        replacement.write_bytes(original.replace(case['old'].encode(), case['new'].encode()))
        replacement.replace(path)


def run_arm(binary, source, case, mode, enabled, diagnostics, oracle=None):
    rows, processes = [], []
    with tempfile.TemporaryDirectory(prefix='cache-lifecycle-') as tmp:
        tmp = Path(tmp)
        root, cache = tmp/'source', tmp/'cache'
        shutil.copytree(source, root)
        cache.mkdir()
        original = (root/case['path']).read_bytes()
        server = None
        previous_reply = None
        for phase in PHASES:
            try:
                if phase not in ('immediate', 'edit') and server:
                    processes.append(dict(**server.close(), cache_after_close=cache_size(cache)))
                    server = None
                transform(root, case, phase, original)
                active = root
                if phase == 'shared':
                    active = tmp/'sibling'
                    shutil.copytree(source, active)
                    (active/case['path']).write_bytes(b'// sibling identity\n' + original)
                bad_cache = tmp/'cache-is-a-file'
                if phase == 'unavailable':
                    bad_cache.write_text('unavailable')
                launch = server is None
                if launch:
                    server = Server(binary, active, bad_cache if phase == 'unavailable' else cache, enabled, diagnostics)
                query = case['new'] if phase in ('edit', 'replacement', 'unavailable') else case['query']
                row, reply = server.request(query, mode, launch)
                row.update(phase=phase, query=query, passed=True)
                if oracle:
                    row['passed'] = row['fingerprint'] == oracle[phase]['fingerprint']
                    if not row['passed']:
                        row['error'] = 'ordered hits or coverage differ from frozen scan oracle'
                if phase == 'edit' and previous_reply:
                    try:
                        grade(previous_reply, active)
                    except (ValueError, AssertionError, OSError):
                        row['stale_control_rejected'] = True
                    else:
                        row['stale_control_rejected'] = False
                previous_reply = reply
                # The worker may still be writing here; distinguish from after-close totals.
                row['cache_at_receipt'] = cache_size(cache)
                rows.append(row)
            except Exception as error:
                rows.append(dict(phase=phase, passed=False, error=type(error).__name__+': '+str(error)))
                break
        if server:
            try:
                processes.append(dict(**server.close(), cache_after_close=cache_size(cache)))
            except Exception as error:
                processes.append(dict(error=type(error).__name__+': '+str(error)))
                rows.append(dict(phase='shutdown', passed=False, error='server shutdown failed'))
        final_cache = cache_size(cache)
    return dict(rows=rows, processes=processes, final_cache=final_cache)


def summary(rows):
    values = list(rows)
    return dict(n=len(values), median=statistics.median(values), min=min(values), max=max(values)) if values else dict(n=0)


def summarize(report):
    results = {}
    for workload in report['workloads']:
        trials = [r for r in report['trials'] if r['workload'] == workload]
        results[workload] = {}
        for phase in PHASES:
            pairs = []
            for pair in range(report['repeat']):
                arms = {r['condition']: r for r in trials if r['pair'] == pair and not r['diagnostics']}
                if set(arms) != {'retained', 'scan'}:
                    continue
                if any(len(a['rows']) != len(PHASES) or not all(r['passed'] for r in a['rows']) for a in arms.values()):
                    continue
                pairs.append({c: next(r for r in a['rows'] if r['phase'] == phase)['receipt_ms'] for c, a in arms.items()})
            results[workload][phase] = {**{c: summary(p[c] for p in pairs) for c in ('retained', 'scan')},
                                       'retained_minus_scan_ms': summary(p['retained']-p['scan'] for p in pairs)}
    return results


def validate(report):
    assert report['base'] == BASE and report['repeat'] >= 1
    assert report['protocol_sha256'] in {ORIGINAL_PROTOCOL, sha(Path(__file__).read_bytes())}
    assert report['cases'] == CASES and report['workloads'] == WORKLOADS
    assert set(report['oracles']) == set(WORKLOADS)
    assert {k: v['sha256'] for k, v in report['corpora'].items()} == CORPUS_HASHES
    assert len(report['trials']) == len(report['workloads'])*(report['repeat']*2+2)
    for workload in report['workloads']:
        assert set(report['oracles'][workload]) == set(PHASES)
        trials = [t for t in report['trials'] if t['workload'] == workload]
        expected = {(p, c, False) for p in range(report['repeat']) for c in ('retained', 'scan')}
        expected |= {(0, c, True) for c in ('retained', 'scan')}
        assert {(t['pair'], t['condition'], t['diagnostics']) for t in trials} == expected
        for trial in trials:
            assert [r['phase'] for r in trial['rows']] == PHASES
            for row in trial['rows']:
                assert row['passed'] and row['source_bytes_checked']
                assert all(isinstance(row[k], (int, float)) and math.isfinite(row[k]) and row[k] >= 0
                           for k in ('request_ms', 'receipt_ms'))
                oracle = report['oracles'][workload][row['phase']]
                assert oracle['passed'] and oracle['source_bytes_checked']
                assert row['coverage'] == oracle['coverage'] == 'complete'
                assert row['hits'] == oracle['hits'] and row['fingerprint'] == oracle['fingerprint']
                if row['phase'] == 'edit':
                    assert row['stale_control_rejected'] and oracle['stale_control_rejected']
                if row['phase'] == 'cold':
                    assert row['hits'] and row['hits'][0]['path'] == CASES[workload.split('/')[0]]['path']
    return summarize(report)


def prepare(fastapi_archive, zustand_repo, destination):
    # Verify a pre-existing, published archive; do not download or alter upstream repos.
    assert sha(fastapi_archive.read_bytes()) == 'c761cadc8b9da9624643f87a123d63cc66fafaad452f135d158f64e355a6ac49'
    with tarfile.open(fastapi_archive) as tar:
        tar.extractall(destination/'unpack', filter='data')
    shutil.move(next((destination/'unpack').iterdir()), destination/'fastapi')
    revision = CASES['zustand']['revision']
    archive = subprocess.check_output(['git', '-C', str(zustand_repo), 'archive', revision])
    archive_path = destination/'zustand.tar'
    archive_path.write_bytes(archive)
    with tarfile.open(archive_path) as tar:
        tar.extractall(destination/'zustand', filter='data')
    license_blob = subprocess.check_output(['git', '-C', str(zustand_repo), 'rev-parse', revision+':LICENSE'], text=True).strip()
    assert license_blob == 'a2c2649deec2aabf248294a60a6e2e63a58f4a2b'
    return {name: destination/name for name in CASES}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    run = sub.add_parser('run')
    run.add_argument('binary', type=Path)
    run.add_argument('fastapi_archive', type=Path)
    run.add_argument('zustand_repo', type=Path)
    run.add_argument('output', type=Path)
    run.add_argument('--repeat', type=int, default=4)
    replay = sub.add_parser('replay')
    replay.add_argument('report', type=Path)
    args = parser.parse_args()
    if args.action == 'replay':
        report = json.loads(args.report.read_text())
        print(json.dumps(validate(report), indent=2))
        return
    report = dict(base=BASE, protocol_sha256=sha(Path(__file__).read_bytes()), repeat=args.repeat,
                  binary_sha256=sha(args.binary.read_bytes()), cases=CASES,
                  build=dict(command='CARGO_TARGET_DIR=/private/tmp/cache-lifecycle-target cargo build --locked --release --offline',
                             rustc=subprocess.check_output(['rustc', '--version'], text=True).strip(),
                             source={p.relative_to(HERE.parents[2]).as_posix(): sha(p.read_bytes()) for p in
                                     [HERE.parents[2]/'src/search.rs', HERE.parents[2]/'Cargo.lock']}),
                  host=dict(system=platform.platform(), machine=platform.machine(), cpus=os.cpu_count(),
                            load=os.getloadavg(), activity='shared developer laptop; uncontrolled load and OS page cache'),
                  workloads=WORKLOADS,
                  unsupported=['FastAPI native Python declarations (TS/JS declaration extractor)',
                               'Windows, Linux and macOS arm64 not exercised on this host'],
                  oracles={}, trials=[])
    with tempfile.TemporaryDirectory(prefix='cache-lifecycle-inputs-') as temp:
        sources = prepare(args.fastapi_archive, args.zustand_repo, Path(temp))
        report['corpora'] = {name: identity(root) for name, root in sources.items()}
        for workload in report['workloads']:
            name, mode = workload.split('/')
            oracle = run_arm(args.binary, sources[name], CASES[name], mode, False, False)
            report['oracles'][workload] = {r['phase']: r for r in oracle['rows']}
            args.output.write_text(json.dumps(report, indent=2)+'\n')
            assert len(oracle['rows']) == len(PHASES) and all(r['passed'] for r in oracle['rows']), oracle
            for diagnostics, count in [(False, args.repeat), (True, 1)]:
                for pair in range(count):
                    conditions = ['retained', 'scan'] if pair % 2 == 0 else ['scan', 'retained']
                    for condition in conditions:
                        arm = run_arm(args.binary, sources[name], CASES[name], mode,
                                      condition == 'retained', diagnostics, report['oracles'][workload])
                        report['trials'].append(dict(workload=workload, condition=condition,
                                                     pair=pair, diagnostics=diagnostics, **arm))
                        args.output.write_text(json.dumps(report, indent=2)+'\n')
                        print(workload, diagnostics, pair, condition, all(r['passed'] for r in arm['rows']), flush=True)
    report['summary'] = summarize(report)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    validate(report)


if __name__ == '__main__':
    main()
