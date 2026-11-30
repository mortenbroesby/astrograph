"""Compare isolated, oracle-graded public stdio journeys on a pinned Git tree."""
from contextlib import nullcontext
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import selectors
import signal
import statistics
import subprocess
import tempfile
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp_client import initialize

from search_grade import GradeError, graded_hits

HERE = Path(__file__).resolve().parent
COUNTERS = {'voluntary_switches': 'ru_nvcsw', 'involuntary_switches': 'ru_nivcsw',
            'minor_faults': 'ru_minflt', 'major_faults': 'ru_majflt'}


def order(i):
    return ('baseline', 'candidate') if i % 2 == 0 else ('candidate', 'baseline')


def missing_resources(reason):
    return dict(user_seconds=None, system_seconds=None, peak_rss_bytes=None, reason=reason,
                collector=None, scope='server process and any children included by collector', original_units=None,
                **dict.fromkeys(COUNTERS))


def read_line(process, timeout):
    selector = selectors.DefaultSelector()
    try:
        selector.register(process.stdout, selectors.EVENT_READ)
        deadline = time.monotonic() + timeout
        data = bytearray()
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not selector.select(remaining):
                raise TimeoutError('response deadline exceeded')
            byte = os.read(process.stdout.fileno(), 65536)
            if not byte:
                raise EOFError('server closed stdout before complete response')
            data += byte
            if len(data) > 16 * 1024 * 1024:
                raise ValueError('response exceeds 16 MiB')
            if b'\n' in byte:
                if not data.endswith(b'\n') or data.count(b'\n') != 1:
                    raise ValueError('unexpected additional response data')
                return bytes(data)
    finally:
        selector.close()


def stop(process, timeout):
    # A descendant can retain the stdout pipe after the group leader exits.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=timeout + 2)


def grade_fingerprints(actual, oracle):
    if actual != oracle:
        raise ValueError('ordered hits, coordinates, excerpts or coverage differ from oracle')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def response(process, root, query, mode, timeout, capture=None):
    request = dict(jsonrpc='2.0', id=1, method='tools/call', params=dict(name='search_code',
                   arguments=dict(query=query, mode=mode, limit=5, max_result_bytes=4096)))
    process.stdin.write((json.dumps(request) + '\n').encode())
    process.stdin.flush()
    line = read_line(process, timeout)
    end = time.monotonic()
    try:
        reply = json.loads(line)
        if capture is not None:
            result = reply.get("result", {}) if isinstance(reply, dict) else {}
            parts = result.get("content") if isinstance(result, dict) else None
            text = parts[0].get("text") if isinstance(parts, list) and parts and isinstance(parts[0], dict) else None
            if not isinstance(text, str):
                raise ValueError('response text is not a string')
            additional = [part.get("text") for part in parts[1:] if isinstance(part, dict)]
            if len(additional) != len(parts)-1 or not all(isinstance(part, str) for part in additional):
                raise GradeError("invalid additional MCP text content")
            metadata = result.get("structuredContent")
            capture.update(text=text, additional_text=additional,
                           coverage=metadata.get('source_coverage') if isinstance(metadata, dict) else None)
        fingerprint, hits = graded_hits(reply, root)
    except (ValueError, KeyError, IndexError, TypeError) as error:
        failure = GradeError(str(error) if isinstance(error, GradeError) else "invalid response JSON")
        failure.received_at = end
        raise failure from error
    return end, fingerprint, hits


def reap(process, timeout, collect):
    # One reaper owns this child. Both conditions use the same bounded polling interval.
    deadline = time.monotonic() + timeout
    host = platform.system()
    enabled = collect and hasattr(os, "wait4") and host in ("Darwin", "Linux")
    while True:
        if enabled:
            pid, status, usage = os.wait4(process.pid, os.WNOHANG)
        else:
            pid, status = os.waitpid(process.pid, os.WNOHANG)
        if pid:
            process.returncode = os.waitstatus_to_exitcode(status)
            if not enabled:
                return missing_resources("collector disabled" if not collect else "unsupported host resource units")
            multiplier = 1 if host == "Darwin" else 1024
            return dict(user_seconds=usage.ru_utime, system_seconds=usage.ru_stime,
                        peak_rss_bytes=usage.ru_maxrss * multiplier, collector="wait4",
                        scope="kernel rusage for the waited server PID; descendants not separately attributed",
                        original_units=dict(cpu="seconds", maximum_resident_set_size="bytes" if multiplier == 1 else "KiB"),
                        raw_peak_rss=usage.ru_maxrss, rss_byte_multiplier=multiplier, reason=None,
                        **{name: getattr(usage, field, None) for name, field in COUNTERS.items()})
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("shutdown deadline exceeded")
        time.sleep(min(0.001, remaining))


def load_sample():
    try:
        return list(os.getloadavg())
    except (AttributeError, OSError):
        return None


def query_history(case, oracle, target, repeat):
    """Select prime and target without changing the edit or source oracle."""
    if target not in (case['first'], case['second']) or type(repeat) is not bool:
        raise ValueError('invalid target or prime condition')
    prime = target if repeat else (case['second'] if target == case['first'] else case['first'])
    queries = dict(cold=prime, different=target, restart=target, edit=case['replacement'])
    expected = {stage: oracle['cold' if query == case['first'] else 'different']
                for stage, query in queries.items() if stage != 'edit'}
    expected['edit'] = oracle['edit']
    return queries, expected


def trial(binary, repo, case, mode, oracle, timeout, collect, *, target=None, repeat=None, diagnostics=False):
    row = dict(status="failed", seconds={}, graded_seconds={}, fingerprints={}, processes=[],
               error=None, failure=None, load_before=load_sample(), cache_file_bytes=None)
    queries = None
    if target is not None or repeat is not None:
        queries, oracle = query_history(case, oracle, target, repeat)
        row.update(queries=queries, response_text={}, request_seconds={})
        if diagnostics:
            row['declaration_diagnostics'] = {}
    received_at = None
    stage = "corpus_setup"
    start = time.monotonic()
    try:
        with (tempfile.TemporaryDirectory() as directory,
              (tempfile.TemporaryFile() if diagnostics else nullcontext()) as stats):
            root, cache = Path(directory) / "source", Path(directory) / "cache"
            root.mkdir()
            cache.mkdir()
            with tempfile.TemporaryFile() as archive:
                subprocess.run(["git", "-C", str(repo), "archive", case["revision"]], stdout=archive,
                               stderr=subprocess.DEVNULL, check=True, timeout=timeout)
                archive.seek(0)
                subprocess.run(["tar", "-xf", "-", "-C", str(root)], stdin=archive,
                               stderr=subprocess.DEVNULL, check=True, timeout=timeout)
            for stages in (("cold", "different"), ("restart", "edit")):
                stage = stages[0] + "_spawn"
                start = time.monotonic()
                process = subprocess.Popen([str(binary), "serve", "--root", str(root)], stdin=subprocess.PIPE,
                                           stdout=subprocess.PIPE, stderr=stats if diagnostics else subprocess.DEVNULL, start_new_session=True,
                                           env=dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache), ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_INDEX_STATS="1" if diagnostics else "0"))
                proc = dict(invocation=stages[0], **missing_resources("process did not complete"))
                row["processes"].append(proc)
                finished = False
                try:
                    initialize(process, lambda: read_line(process, timeout))
                    row["seconds"][stage] = time.monotonic() - start
                    for stage in stages:
                        received_at = None
                        name = queries[stage] if queries else (case["second"] if stage == "different" else case["first"])
                        if stage == "edit":
                            stage = "edit_setup"
                            start = time.monotonic()
                            file = root / case["path"]
                            stat = file.stat()
                            before = file.read_bytes()
                            name = case["replacement"]
                            after = before.replace(case["first"].encode(), name.encode())
                            if after == before or len(after) != len(before):
                                raise GradeError("invalid same-size edit")
                            file.write_bytes(after)
                            os.utime(file, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                            stage = "edit"
                        if stage in ("different", "edit"):
                            start = time.monotonic()
                        capture = {} if queries else None
                        if capture is not None:
                            row['response_text'][stage] = capture
                        offset = os.fstat(stats.fileno()).st_size if diagnostics else 0
                        request_start = time.monotonic() if queries else None
                        if capture is None:
                            end, fingerprint, hits = response(process, root, name, mode, timeout)
                        else:
                            end, fingerprint, hits = response(process, root, name, mode, timeout, capture)
                            row['request_seconds'][stage] = end - request_start
                        received_at = end
                        row["fingerprints"][stage] = fingerprint
                        if ((stage != 'different' if queries is None else name in (case['first'], case['replacement']))
                                and not any(h["path"] == case["path"] for h in hits)):
                            raise GradeError("missing labeled source")
                        if fingerprint != oracle[stage]:
                            raise GradeError("response differs from oracle")
                        row["seconds"][stage] = end - start
                        row["graded_seconds"][stage] = time.monotonic() - start
                        if diagnostics:
                            size = os.fstat(stats.fileno()).st_size - offset
                            data = os.pread(stats.fileno(), min(size, 4096), offset)
                            match = re.fullmatch(rb"astrograph declarations parsed=(\d+) reused=(\d+)\n", data)
                            counts = dict(parsed=int(match[1]), reused=int(match[2])) if match and size == len(data) else None
                            row['declaration_diagnostics'][stage] = dict(counts=counts, stderr_bytes=size,
                                sha256=hashlib.sha256(data).hexdigest(), captured_bytes=len(data),
                                reason=None if counts is not None else "absent or ambiguous request stderr")
                    received_at = None
                    stage = stages[0] + "_shutdown"
                    start = time.monotonic()
                    process.stdin.close()
                    proc.update(reap(process, timeout, collect))
                    row["seconds"][stage] = time.monotonic() - start
                    if process.returncode:
                        raise GradeError("server exited unsuccessfully")
                    finished = True
                finally:
                    if not finished:
                        stop(process, timeout)
                    process.stdout.close()
                    process.stdin.close()
            grade_fingerprints(row["fingerprints"], oracle)
            row["cache_file_bytes"] = sum(p.stat().st_size for p in cache.rglob("*") if p.is_file())
            row["status"] = "passed"
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as error:
        row["error"] = str(error) if isinstance(error, (GradeError, TimeoutError, EOFError)) else type(error).__name__
        received_at = getattr(error, "received_at", received_at)
        row["failure"] = dict(stage=stage, seconds_through_cleanup=time.monotonic() - start,
                              receipt_seconds=received_at - start if received_at is not None else None)
    row["load_after"] = load_sample()
    # Hash after both native processes exit so content accounting cannot inflate the paired receipt clock.
    for item in row.get("response_text", {}).values():
        if "text" in item:
            item["sha256"] = hashlib.sha256(item["text"].encode()).hexdigest()
            parts = [item["text"], *item["additional_text"]]
            encoded = json.dumps(parts, ensure_ascii=False, separators=(",", ":")).encode()
            item["parts_sha256"] = hashlib.sha256(encoded).hexdigest()
    return row


SEARCH = ("cold", "different", "restart", "edit")
WALL = SEARCH + ("cold_spawn", "restart_spawn", "cold_shutdown", "restart_shutdown")
COSTS = ("user_seconds", "system_seconds", "peak_rss_bytes")


def validate_report(report):
    """Validate the frozen roster, stage grades and resource conventions before comparing."""
    if (type(report["schema_version"]) is not int or report["schema_version"] not in (1, 2)
            or report["kind"] not in ("equal-mode", "collector-control")):
        raise ValueError("unknown record format or comparison")
    if (report["oracle_sha256"] != digest(HERE / "scan-oracle.json")
            or report["protocol_sha256"] != digest(HERE / "protocol.json")):
        raise ValueError("changed protocol or oracle")
    case = json.loads((HERE / "protocol.json").read_bytes())["zustand"]
    oracle = json.loads((HERE / "scan-oracle.json").read_bytes())["zustand"][report["mode"]]
    for key, length in (("executable_sha256", 64), ("revisions", 40)):
        hashes = report[key]
        if (set(hashes) != {"baseline", "candidate"}
                or any(not re.fullmatch(f"[0-9a-f]{{{length}}}", value) for value in hashes.values())):
            raise ValueError("missing or invalid git revision or executable identity")
    if report["schema_version"] == 1 and "paired_counter_deltas" in report:
        raise ValueError("counter summary requires schema version two")
    host = report["platform"].lower()
    multiplier = 1 if host.startswith(("macos-", "darwin-")) else 1024 if host.startswith("linux-") else None
    pairs = report["pairs"]
    if (report["corpus_revision"] != case["revision"] or len(pairs) != report["repeat"]
            or len(pairs) < 4 or len(pairs) % 2):
        raise ValueError("invalid corpus or pair roster")
    if (report["kind"] == "collector-control"
            and report["executable_sha256"]["baseline"] != report["executable_sha256"]["candidate"]):
        raise ValueError("control binaries differ")
    for i, pair in enumerate(pairs):
        if (pair["number"] != i + 1 or tuple(pair["order"]) != order(i)
                or set(pair["observations"]) != {"baseline", "candidate"}):
            raise ValueError("invalid pair order or conditions")
        for condition, row in pair["observations"].items():
            validate_observation(row, oracle, report["kind"], condition, multiplier, report['schema_version'])


def validate_observation(row, oracle, kind, condition, multiplier, version):
    stages = ("corpus_setup", "cold_spawn", "cold", "different", "cold_shutdown",
              "restart_spawn", "restart", "edit_setup", "edit", "restart_shutdown")
    failed = row["status"] == "failed"
    if failed:
        if not row["error"] or not row["failure"]:
            raise ValueError("missing failure evidence")
        failure = row["failure"]
        stage = failure["stage"]
        if stage not in stages:
            raise ValueError("invalid failure stage")
        through, receipt = failure["seconds_through_cleanup"], failure["receipt_seconds"]
        if not valid_time(through) or (receipt is not None and
                (stage not in SEARCH or not valid_time(receipt) or receipt > through)):
            raise ValueError("invalid failure timing")
        completed = stages[:stages.index(stage)]
    elif row["status"] == "passed" and row["error"] is None and row["failure"] is None:
        stage = None
        completed = stages
    else:
        raise ValueError("invalid observation verdict")

    required_wall = set(completed) & set(WALL)
    # Shutdown can fail after its elapsed time and resource usage have been recorded.
    optional_wall = {stage} if stage in ("cold_shutdown", "restart_shutdown") else set()
    if not required_wall <= set(row["seconds"]) <= required_wall | optional_wall:
        raise ValueError("invalid timing progress")
    completed_search = set(completed) & set(SEARCH)
    if set(row["graded_seconds"]) != completed_search:
        raise ValueError("invalid grading progress")
    fingerprints = row["fingerprints"]
    optional_fingerprint = {stage} if stage in SEARCH else set()
    if not completed_search <= set(fingerprints) <= completed_search | optional_fingerprint:
        raise ValueError("invalid fingerprint progress")
    if stage in fingerprints and (receipt is None or not re.fullmatch(r"[0-9a-f]{64}", fingerprints[stage])):
        raise ValueError("invalid rejected response fingerprint")
    grade_fingerprints({s: fingerprints[s] for s in completed_search},
                       {s: oracle[s] for s in completed_search})
    times = [*row["seconds"].values(), *row["graded_seconds"].values()]
    if not all(valid_time(v) for v in times):
        raise ValueError("invalid time")
    if any(row["graded_seconds"][s] < row["seconds"][s] for s in completed_search):
        raise ValueError("grading precedes receipt")

    expected_processes = [s for s in ("cold", "restart") if s + "_spawn" in completed]
    if [proc["invocation"] for proc in row["processes"]] != expected_processes:
        raise ValueError("invalid process roster")
    for proc in row["processes"]:
        if version == 1 and COUNTERS.keys() & proc.keys():
            raise ValueError("resource counter requires schema version two")
        if version == 2:
            for name in COUNTERS:
                value = proc[name]
                if value is not None and (type(value) is not int or value < 0 or proc['reason'] is not None):
                    raise ValueError('invalid resource counter')
        if proc["reason"] is not None:
            if (not proc["reason"] or any(proc[k] is not None for k in COSTS)
                    or proc["collector"] is not None or proc["original_units"] is not None):
                raise ValueError("unexpected available counter")
        elif (kind == "collector-control" and condition == "baseline"
              or proc["collector"] != "wait4"
              or not all(valid_time(proc[k]) for k in COSTS)
              or multiplier is None or proc["rss_byte_multiplier"] != multiplier
              or proc["original_units"] != {"cpu": "seconds", "maximum_resident_set_size":
                                            "bytes" if multiplier == 1 else "KiB"}
              or not valid_time(proc["raw_peak_rss"])
              or proc["peak_rss_bytes"] != proc["raw_peak_rss"] * proc["rss_byte_multiplier"]):
            raise ValueError("invalid resource observation")


def valid_time(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def paired_metric(pairs, getter):
    samples, pair_ids, excluded = [], [], []
    for pair in pairs:
        values = []
        for condition in ("baseline", "candidate"):
            row = pair["observations"][condition]
            value = None if row["status"] != "passed" else getter(row)
            values.append(value)
        if None in values:
            excluded.append(pair["number"])
        else:
            samples.append(values[1] - values[0])
            pair_ids.append(pair["number"])
    return dict(pair_ids=pair_ids, excluded_pair_ids=excluded, samples=samples,
                median=statistics.median(samples) if samples else None,
                range=[min(samples), max(samples)] if samples else None)


def summaries(report):
    validate_report(report)
    pairs = report["pairs"]
    result = dict(
        paired_deltas_candidate_minus_baseline_seconds={
            k: paired_metric(pairs, lambda row: row["seconds"][k]) for k in WALL},
        paired_graded_deltas_seconds={
            k: paired_metric(pairs, lambda row: row["graded_seconds"][k]) for k in SEARCH},
        paired_resource_deltas={
            phase: {k: paired_metric(pairs, lambda row: row["processes"][i][k]) for k in COSTS}
            for i, phase in enumerate(("cold", "restart"))},
        failed_pairs=[p["number"] for p in pairs if any(r["status"] != "passed" for r in p["observations"].values())])
    if report['schema_version'] == 2:
        result['paired_counter_deltas'] = {
            phase: {k: paired_metric(pairs, lambda row: row['processes'][i][k]) for k in COUNTERS}
            for i, phase in enumerate(('cold', 'restart'))}
    return result


def replay_report(path):
    try:
        report = json.loads(path.read_bytes())
        expected = summaries(report)
        if any(report.get(k) != value for k, value in expected.items()):
            raise ValueError("saved paired summary differs from raw observations")
        print(json.dumps(expected, indent=2, allow_nan=False))
        return int(bool(expected["failed_pairs"]))
    except (KeyError, IndexError, AttributeError, OSError, TypeError, ValueError, OverflowError):
        print("Invalid report, roster, oracle grade, or paired summary.", file=sys.stderr)
        return 2


def main():
    if sys.argv[1:2] == ['--replay']:
        parser = argparse.ArgumentParser(description='Check an archived paired report offline.')
        parser.add_argument('--replay', required=True, type=Path)
        return replay_report(parser.parse_args().replay)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path); parser.add_argument('candidate', type=Path)
    parser.add_argument('repository', type=Path); parser.add_argument('mode', choices=['declarations', 'lexical'])
    parser.add_argument('--baseline-revision', required=True); parser.add_argument('--candidate-revision', required=True)
    parser.add_argument('--build-flags', required=True); parser.add_argument('--host-activity', required=True)
    parser.add_argument('--repeat', type=int, default=4); parser.add_argument('--timeout', type=float, default=60)
    parser.add_argument('--control', action='store_true', help='identical executable, baseline collection off')
    args = parser.parse_args()
    if args.repeat < 4 or args.repeat % 2 or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error('repeat must be even and at least four; timeout must be positive')
    binaries = {'baseline': args.baseline.resolve(), 'candidate': args.candidate.resolve()}
    hashes = {k: digest(v) for k, v in binaries.items()}
    if args.control and hashes['baseline'] != hashes['candidate']:
        parser.error('control requires identical executable bytes')
    case = json.loads((HERE / 'protocol.json').read_text())['zustand']
    oracle = json.loads((HERE / 'scan-oracle.json').read_text())['zustand'][args.mode]
    report = dict(schema_version=2, kind='collector-control' if args.control else 'equal-mode',
                  revisions={'baseline': args.baseline_revision, 'candidate': args.candidate_revision},
                  executable_sha256=hashes, build_profile='release (operator supplied)', build_flags=args.build_flags,
                  corpus_revision=case['revision'], oracle_sha256=digest(HERE / 'scan-oracle.json'),
                  protocol_sha256=digest(HERE / 'protocol.json'), mode=args.mode, platform=platform.platform(),
                  hardware=platform.machine(), logical_cpu_count=os.cpu_count(), repeat=args.repeat, timeout_seconds=args.timeout, host_activity=args.host_activity, warmup='none',
                  cache='private empty cache per condition; persistent across its two processes; index diagnostics disabled; OS page cache uncontrolled',
                  boundaries='monotonic: before spawn to complete response line; request write to complete line; EOF to exit. Parsing and grading excluded; edit outside interval.',
                  resources='wait4 per server PID at exit, 1 ms polling for both conditions; load_before/after are 1/5/15-minute host load averages', pairs=[])
    for i in range(args.repeat):
        pair = dict(number=i+1, order=order(i), observations={})
        report['pairs'].append(pair)
        for condition in pair['order']:
            pair['observations'][condition] = trial(binaries[condition], args.repository, case, args.mode, oracle,
                                                     args.timeout, not (args.control and condition == 'baseline'))
    report.update(summaries(report))
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(bool(report["failed_pairs"]))


if __name__ == '__main__':
    raise SystemExit(main())
