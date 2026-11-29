"""Capture and replay same-target Astrograph query histories. Default replay requires the full roster."""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paired_resources as paired

PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())
ORACLE = json.loads((paired.HERE / "scan-oracle.json").read_bytes())["zustand"][PROTOCOL["mode"]]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def save(path, report):
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def schedule(pair_id):
    roster = [p for p in PROTOCOL["schedule"] if pair_id is None or p["id"] == pair_id]
    require(roster, "unknown scheduled pair")
    return roster


def pins():
    require(paired.digest(paired.HERE / "scan-oracle.json") == PROTOCOL["oracle_sha256"]
            and paired.digest(paired.HERE / "protocol.json") == PROTOCOL["case_sha256"], "source protocol changed")
    return paired.digest(HERE / "protocol.json")


def collect(args):
    require(platform.system() == "Darwin" and platform.machine() == "x86_64", "requires pinned Intel Mac")
    require(paired.digest(args.binary) == PROTOCOL["binary_sha256"], "unrecognized executable")
    tree = subprocess.check_output(["git", "-C", str(args.repository), "rev-parse",
                                    PROTOCOL["case"]["revision"] + "^{tree}"], text=True).strip()
    require(tree == PROTOCOL["tree"], "unexpected corpus tree")
    roster = schedule(args.pair)
    report = dict(schema=1, protocol_sha256=pins(), binary_sha256=paired.digest(args.binary),
                  tree=tree, host=dict(system=platform.system(), release=platform.release(), machine=platform.machine()),
                  contents={}, pairs=[], tokenizer=None)
    with args.output.open("x") as f:
        f.write(json.dumps(report))
    for slot in roster:
        pair = dict(id=slot["id"], observations=[])
        report["pairs"].append(pair)
        for condition in slot["order"]:
            row = paired.trial(args.binary.resolve(), args.repository.resolve(), PROTOCOL["case"],
                               PROTOCOL["mode"], ORACLE, PROTOCOL["timeout_seconds"], True,
                               target=slot["target"], repeat=condition == "repeat", diagnostics=slot["diagnostic"])
            for item in row["response_text"].values():
                if "text" in item:
                    text = item.pop("text")
                    report["contents"][item["sha256"]] = dict(text=text, tokens=None)
                    item["additional_refs"] = []
                    for notice in item.pop("additional_text"):
                        ref = sha(notice)
                        item["additional_refs"].append(ref)
                        report["contents"][ref] = dict(text=notice, tokens=None)
            pair["observations"].append(dict(condition=condition, row=row))
            save(args.output, report)


def tokenize(args, verify=False):
    import tiktoken
    require(version("tiktoken") == "0.14.0", "wrong tokenizer version")
    enc = tiktoken.get_encoding("o200k_base")
    report = json.loads(args.record.read_bytes())
    for key, item in report["contents"].items():
        require(sha(item["text"]) == key, "changed text")
        actual = len(enc.encode_ordinary(item["text"]))
        if verify:
            require(item["tokens"] == actual, "recorded response token count differs from pinned tokenizer")
        else:
            item["tokens"] = actual
    report["tokenizer"] = dict(package="tiktoken", version="0.14.0", encoding="o200k_base")
    if not verify:
        save(args.record, report)


def values_summary(values):
    return dict(n=len(values), median=statistics.median(values), minimum=min(values), maximum=max(values)) if values else dict(n=0, median=None, minimum=None, maximum=None)


def replay(report, pair_id=None):
    roster = schedule(pair_id)
    require(report["schema"] == 1 and report["protocol_sha256"] == pins()
            and report["tree"] == PROTOCOL["tree"] and report["binary_sha256"] == PROTOCOL["binary_sha256"]
            and report["host"]["system"] == "Darwin" and report["host"]["machine"] == "x86_64",
            "invalid measurement identity")
    require([p["id"] for p in report["pairs"]] == [p["id"] for p in roster], "missing or reordered pairs")
    content = report["contents"]
    seen = set()
    tokenizer = report["tokenizer"]
    require(tokenizer is None or tokenizer == dict(package="tiktoken",version="0.14.0",encoding="o200k_base"),
            "unknown tokenizer")
    for key, item in content.items():
        require(sha(item["text"]) == key, "response text digest differs")
        require(item["tokens"] is None if tokenizer is None else type(item["tokens"]) is int and item["tokens"] > 0,
                "invalid token count")
    differences = []
    timings = {}
    counts = {}
    grades = {}
    process_resources = {}
    tokens_by_query = {}
    for pair, slot in zip(report["pairs"], roster):
        target = slot["target"]
        require([a["condition"] for a in pair["observations"]] == slot["order"], "missing or reversed slots")
        times = {}
        for observation in pair["observations"]:
            condition, row = observation["condition"], observation["row"]
            queries, expected = paired.query_history(PROTOCOL["case"], ORACLE, target, condition == "repeat")
            require(row["queries"] == queries, "wrong query history")
            paired.validate_observation(row, expected, "equal-mode", condition, 1, 2)
            completed = set(row["graded_seconds"])
            stage = (row["failure"] or {}).get("stage")
            allowed = completed | ({stage} if stage in queries else set())
            require(completed <= set(row["response_text"]) <= allowed and
                    completed <= set(row["request_seconds"]) <= allowed, "invalid response progress")
            for key, val in row["request_seconds"].items():
                require(paired.valid_time(val) and (key not in completed or val <= row["seconds"][key]),
                        "invalid request clock")
            for key, item in row["response_text"].items():
                if not item and key not in completed:
                    continue
                ref = item["sha256"]
                seen.add(ref)
                for notice in item.get("additional_refs", []):
                    require(notice in content, "unbound additional response text")
                    seen.add(notice)
                evidence = content[ref]["tokens"]
                notice_tokens = [content[k]["tokens"] for k in item["additional_refs"]]
                profile = dict(evidence_tokens=evidence, notice_tokens=notice_tokens,
                               sum_of_part_tokens=evidence + sum(notice_tokens)
                               if evidence is not None and None not in notice_tokens else None)
                profiles = tokens_by_query.setdefault(queries[key], [])
                if profile not in profiles:
                    profiles.append(profile)
                raw = content[ref]["text"]
                observed = [raw, *(content[k]["text"] for k in item["additional_refs"])]
                require(item["parts_sha256"] == sha(json.dumps(observed,ensure_ascii=False,separators=(",",":"))),
                        "ordered response content differs")
                fingerprint = sha(json.dumps(dict(hits=json.loads(raw),coverage=item["coverage"]), sort_keys=True))
                require(row["fingerprints"].get(key, fingerprint) == fingerprint, "response content differs from grade")
            require(("declaration_diagnostics" in row) == slot["diagnostic"], "wrong diagnostic channel")
            if slot["diagnostic"]:
                require(set(row["declaration_diagnostics"]) == completed, "missing diagnostic boundary")
                for key, event in row["declaration_diagnostics"].items():
                    c = event["counts"]
                    if c is None:
                        require(bool(event["reason"]), "unknown count lacks reason")
                    else:
                        require(set(c)=={"parsed","reused"} and all(type(n) is int and n>=0 for n in c.values()), "invalid counts")
                        line = f"astrograph declarations parsed={c['parsed']} reused={c['reused']}\n"
                        require(event["reason"] is None and event["sha256"]==sha(line)
                                and event["stderr_bytes"]==event["captured_bytes"]==len(line), "unbound foreground counts")
                    counts[f"{slot['id']}:{condition}:{key}"] = c
            else:
                grades[f"{slot['id']}:{condition}"] = dict(verdict=row["status"], graded=len(completed))
                for key in completed:
                    group = f"{target}:{condition}:{key}"
                    timings.setdefault(group, []).append(row["graded_seconds"][key])
                for proc in row["processes"]:
                    group = f"{target}:{condition}:{proc['invocation']}"
                    group_values = process_resources.setdefault(group, {})
                    for name in ("user_seconds","system_seconds","peak_rss_bytes",*paired.COUNTERS):
                        observed = group_values.setdefault(name, [])
                        if proc.get(name) is not None:
                            observed.append(proc[name])
                if row["status"] == "passed":
                    times[condition] = (row["seconds"]["different"], row["graded_seconds"]["different"])
        if not slot["diagnostic"]:
            delta = [a-b for a,b in zip(times["changed"], times["repeat"])] if len(times)==2 else [None,None]
            differences.append(dict(id=slot["id"], target=target, receipt=delta[0], through_grade=delta[1]))
    require(set(content) == seen, "unbound response content")
    return dict(primary_outcomes=grades, through_grade_seconds={k:values_summary(v) for k,v in sorted(timings.items())},
                changed_minus_repeat_seconds=differences, paired_summary={
                    t:{metric:values_summary([d[metric] for d in differences if d["target"]==t and d[metric] is not None])
                       for metric in ("receipt","through_grade")} for t in (PROTOCOL["case"]["first"],PROTOCOL["case"]["second"])},
                process_resource_summary={k:{name:values_summary(nums) for name,nums in fields.items()}
                                          for k,fields in sorted(process_resources.items())},
                observed_tokens_by_query=tokens_by_query, diagnostic_counts=counts, token_counts={k:v["tokens"] for k,v in content.items()},
                missing=PROTOCOL["unobserved"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("collect")
    for flag in ("binary","repository","output"):
        c.add_argument("--"+flag, required=True, type=Path)
    c.add_argument("--pair", help="independent reproduction of one named frozen pair")
    tok = sub.add_parser("tokenize")
    tok.add_argument("record", type=Path)
    verify = sub.add_parser("verify-tokens")
    verify.add_argument("record", type=Path)
    r = sub.add_parser("replay")
    r.add_argument("record", type=Path, nargs="?", default=HERE/"observations.json")
    r.add_argument("--pair", help="explicitly verify a single independent named pair")
    args = parser.parse_args()
    if args.command == "collect":
        collect(args)
    elif args.command in ("tokenize", "verify-tokens"):
        tokenize(args, args.command == "verify-tokens")
    else:
        print(json.dumps(replay(json.loads(args.record.read_bytes()),args.pair), indent=2))


if __name__ == "__main__":
    main()
