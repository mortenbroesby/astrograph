"""Capture or replay the synthetic declaration scaling study."""
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time

from fixture import HERE, MANIFEST, files, identity, roster

sys.path.insert(0, str(HERE.parent))
import paired_resources as paired
from search_grade import graded_hits

PHASES = ("cold", "restart")
TIMES = ("spawn", "request", "eligible", "graded", "shutdown")
ARGS = dict(query=MANIFEST["query"], mode=MANIFEST["mode"], limit=5, max_result_bytes=4096)
REQUEST = json.dumps(dict(jsonrpc="2.0", id=1, method="tools/call",
                          params=dict(name="search_code", arguments=ARGS))).encode() + b"\n"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def source_verdict(raw):
    try:
        reply = json.loads(raw)
        result = reply["result"]
        hits = json.loads(result["content"][0]["text"])
        expected = dict(MANIFEST["oracle"])
        count = expected.pop("ordered_hit_count")
        coverage = expected.pop("coverage")
        name, source = next(files(MANIFEST["shapes"][0]))
        return (reply.get("id") == 1 and not result.get("isError")
                and name == expected["path"] and count == 1 and hits == [expected]
                and all(type(hits[0][k]) is int for k in ("start_line", "end_line", "start_byte", "end_byte"))
                and source[expected["start_byte"]:expected["end_byte"]] == expected["excerpt"].encode()
                and result["structuredContent"]["source_coverage"] == coverage)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError):
        return False


def counts(lines, condition):
    if condition == "off":
        return dict(parsed=None, reused=None, reason="diagnostics disabled")
    matches = [re.fullmatch(r"astrograph declarations parsed=(\d+) reused=(\d+)", s) for s in lines]
    rows = [m for m in matches if m]
    if len(rows) != 1:
        return dict(parsed=None, reused=None, reason="missing or ambiguous diagnostic")
    return dict(parsed=int(rows[0][1]), reused=int(rows[0][2]), reason=None)


def invocation(binary, source, cache, condition, phase, timeout):
    row = dict(phase=phase, seconds={}, response=None, response_sha256=None, diagnostics=[],
               resources=paired.missing_resources("process did not finish"), error=None)
    env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache), ASTROGRAPH_NO_CACHE="0",
               ASTROGRAPH_INDEX_STATS="1" if condition == "on" else "0")
    with tempfile.TemporaryFile() as diag:
        proc = None
        start = time.monotonic()
        try:
            proc = subprocess.Popen([binary, "serve", "--root", source], stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=diag, env=env, start_new_session=True)
            paired.initialize(proc, lambda: paired.read_line(proc, timeout))
            request = time.monotonic()
            row["seconds"]["spawn"] = request - start
            proc.stdin.write(REQUEST)
            proc.stdin.flush()
            raw = paired.read_line(proc, timeout)
            receipt = time.monotonic()
            row["seconds"]["request"] = receipt - request
            row["response_sha256"] = hashlib.sha256(raw).hexdigest()
            try:
                row["response"] = raw.decode()
            except UnicodeDecodeError:
                row["invalid_response_base64"] = base64.b64encode(raw).decode("ascii")
                raise ValueError("response is not UTF-8") from None
            graded_hits(json.loads(raw), source)
            check(source_verdict(raw), "incorrect labelled evidence")
            row["seconds"].update(eligible=receipt-start, graded=time.monotonic()-start)
            shutdown = time.monotonic()
            proc.stdin.close()
            row["resources"] = paired.reap(proc, timeout, True)
            row["seconds"]["shutdown"] = time.monotonic() - shutdown
            check(proc.returncode == 0, "server exited unsuccessfully")
        except (OSError, ValueError, EOFError, subprocess.SubprocessError) as exc:
            row["error"] = str(exc) if isinstance(exc, (ValueError, TimeoutError, EOFError)) else type(exc).__name__
        finally:
            if proc is not None:
                if row["error"] is not None:
                    paired.stop(proc, timeout)
                proc.stdout.close()
                proc.stdin.close()
        diag.seek(0)
        # Preserve only the public numeric diagnostic, unrelated stderr can identify the host.
        row["diagnostics"] = [s for s in diag.read().decode(errors="replace").splitlines()
                              if re.fullmatch(r"astrograph declarations parsed=\d+ reused=\d+", s)]
    row["counts"] = counts(row["diagnostics"], condition)
    row["elapsed_through_cleanup"] = time.monotonic() - start
    return row


def capture(binary, timeout, activity):
    sha = paired.digest(binary)
    check(sha == MANIFEST["executable_sha256"], "release hash mismatch")
    header = dict(schema_version=1, manifest_sha256=paired.digest(HERE/"manifest.json"), binary_sha256=sha,
                  revision=MANIFEST["release"], host=platform.platform(), hardware=platform.machine(),
                  logical_cpus=os.cpu_count(), activity=activity, timeout_seconds=timeout, request=ARGS,
                  os_page_cache="uncontrolled", warmup="none")
    print(json.dumps(header), flush=True)
    failed = False
    for shape, pair, condition in roster():
        row = dict(shape=shape, tree=identity(shape), pair=pair, condition=condition, attempts=[],
                   setup_error=None, load_before=paired.load_sample())
        try:
            with tempfile.TemporaryDirectory() as tmp:
                source, cache = Path(tmp)/"source", Path(tmp)/"cache"
                source.mkdir()
                cache.mkdir()
                for name, data in files(shape):
                    (source/name).write_bytes(data)
                for phase in PHASES:
                    sample = invocation(binary, source, cache, condition, phase, timeout)
                    row["attempts"].append(sample)
                    if sample["error"]:
                        failed = True
                        break
        except OSError as exc:
            row["setup_error"] = type(exc).__name__
            failed = True
        row["load_after"] = paired.load_sample()
        print(json.dumps(row, allow_nan=False), flush=True)
    return int(failed)


def summary(values):
    return dict(samples=values, median=statistics.median(values) if values else None,
                range=[min(values), max(values)] if values else None)


def nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def check_resources(resource, host):
    keys = ("user_seconds", "system_seconds", "peak_rss_bytes")
    if resource["reason"] is not None:
        check(bool(resource["reason"]) and all(resource[k] is None for k in keys), "inconsistent missing resource")
        return
    multiplier = 1 if host.lower().startswith(("macos-", "darwin-")) else 1024 if host.lower().startswith("linux-") else None
    check(resource["collector"] == "wait4" and multiplier == resource["rss_byte_multiplier"]
          and resource["original_units"] == {"cpu": "seconds", "maximum_resident_set_size": "bytes" if multiplier == 1 else "KiB"}
          and all(nonnegative(resource[k]) for k in keys)
          and type(resource["raw_peak_rss"]) is int and resource["raw_peak_rss"] >= 0
          and resource["peak_rss_bytes"] == resource["raw_peak_rss"] * multiplier,
          "invalid process resource units or counters")


def replay(path):
    with path.open() as inp:
        header = json.loads(next(inp, ""))
        rows = [json.loads(line) for line in inp]
    check(header["schema_version"] == 1 and header["binary_sha256"] == MANIFEST["executable_sha256"]
          and header["revision"] == MANIFEST["release"] and header["request"] == ARGS
          and header["manifest_sha256"] == paired.digest(HERE/"manifest.json"), "different inputs")
    expected = list(roster())
    check(len(rows)==len(expected), "incomplete roster")
    results = {}
    excluded = []
    for row,(shape,pair,condition) in zip(rows, expected):
        check((row["shape"],row["pair"],row["condition"],row["tree"]) ==
              (shape,pair,condition,identity(shape)), "changed shape or order")
        samples=row["attempts"]
        phases=[s["phase"] for s in samples]
        check(phases==list(PHASES[:len(samples)]) and not any(s["error"] for s in samples[:-1]), "invalid phase order")
        valid = not row["setup_error"] and len(samples)==2
        check(len(samples)==2 or row["setup_error"] or (samples and samples[-1]["error"]), "missing phase")
        for sample in samples:
            sec=sample["seconds"]
            check(all(type(v) in (int,float) and math.isfinite(v) and v>=0 for v in sec.values()), "invalid time")
            check_resources(sample["resources"], header["host"])
            check(nonnegative(sample["elapsed_through_cleanup"]) and set(sec) <= set(TIMES)
                  and all(v <= sample["elapsed_through_cleanup"] for v in sec.values()),
                  "invalid partial timing")
            raw=sample["response"]
            if raw is not None:
                check(hashlib.sha256(raw.encode()).hexdigest()==sample["response_sha256"], "changed response bytes")
            elif "invalid_response_base64" in sample:
                encoded = base64.b64decode(sample["invalid_response_base64"], validate=True)
                check(bool(sample["error"]) and hashlib.sha256(encoded).hexdigest()==sample["response_sha256"],
                      "changed invalid response bytes")
            else:
                check(sample["response_sha256"] is None, "missing response bytes")
            check(isinstance(sample["diagnostics"], list)
                  and all(isinstance(line, str) and re.fullmatch(r"astrograph declarations parsed=\d+ reused=\d+", line)
                          for line in sample["diagnostics"]), "invalid diagnostics")
            check(condition != "off" or not sample["diagnostics"], "diagnostics present in an off arm")
            check(counts(sample["diagnostics"],condition)==sample["counts"], "changed counter record")
            if "eligible" in sec:
                check(math.isclose(sec["eligible"], sec["spawn"] + sec["request"],
                                   rel_tol=1e-12, abs_tol=1e-12), "inconsistent eligible interval")
            if not sample["error"]:
                check(set(sec)==set(TIMES) and sec["graded"]>=sec["eligible"], "missing or invalid boundary")
            valid = valid and not sample["error"] and source_verdict(raw)
        key=f'{shape["file_count"]}x{shape["bytes_per_file"]}'
        arm=results.setdefault(key,{}).setdefault(pair,{})
        arm[condition]=samples if valid else None
        if not valid:
            excluded.append([key,pair,condition])
    report={}
    for key,pairs in results.items():
        usable=[p for p in pairs.values() if all(p.values())]
        report[key] = {}
        for i,phase in enumerate(PHASES):
            arm_costs = {}
            for condition in ("on", "off"):
                arm = [p[condition][i] for p in usable]
                arm_costs[condition] = {"eligible_seconds": summary([a["seconds"]["eligible"] for a in arm])}
                for field in ("user_seconds", "system_seconds", "peak_rss_bytes"):
                    available = [a["resources"][field] for a in arm if a["resources"][field] is not None]
                    arm_costs[condition][field] = dict(**summary(available), missing=len(arm)-len(available))
            report[key][phase]=dict(valid_pairs=len(usable), arm_costs=arm_costs, diagnostics_on_parsed=[p["on"][i]["counts"]["parsed"] for p in usable],
                                    diagnostics_on_reused=[p["on"][i]["counts"]["reused"] for p in usable],
                                    diagnostics_on_missing=sum(p["on"][i]["counts"]["parsed"] is None for p in usable),
                                    on_minus_off_seconds={k:summary([p["on"][i]["seconds"][k]-p["off"][i]["seconds"][k] for p in usable]) for k in TIMES})
    return dict(shapes=report,excluded=excluded)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    run=sub.add_parser("run")
    run.add_argument("binary",type=Path)
    run.add_argument("--host-activity",required=True)
    run.add_argument("--timeout",type=float,default=60)
    sub.add_parser("replay").add_argument("record",type=Path)
    args=parser.parse_args()
    if args.command=="run":
        check(math.isfinite(args.timeout) and args.timeout>0,"invalid deadline")
        return capture(args.binary.resolve(),args.timeout,args.host_activity)
    try:
        report=replay(args.record)
    except (KeyError, TypeError, OSError, ValueError, IndexError) as exc:
        print(f"Invalid record: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(report,indent=2))
    return int(bool(report["excluded"]))


if __name__=="__main__":
    raise SystemExit(main())
