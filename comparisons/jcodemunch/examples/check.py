"""Replay a bounded, independently specified subset against a supplied Astrograph CLI."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import change_price
import navigation
import shipping


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def check(exe, scratch):
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(scratch),
        "ASTROGRAPH_CACHE_DIR": str(scratch / "cache"),
    }

    def query(root, *args):
        reply = subprocess.run(
            [exe, *args, "--root", root],
            cwd=root,
            env=env,
            check=True,
            capture_output=True,
            timeout=30,
        )
        return json.loads(reply.stdout)

    def verify(root, name, symbol, expected, line=1):
        data = query(root, "find-declaration", name, symbol)
        hits = data.get("hits", [])
        require(
            data.get("status") == "resolved" and len(hits) == 1,
            (name, symbol, data.get("status")),
        )
        h = hits[0]
        require(h["path"] == name and h["start_line"] == line, (name, "location"))
        source = (root / name).read_bytes()
        require(
            h["excerpt"].encode() == source[h["start_byte"] : h["end_byte"]],
            (name, "wrong bytes"),
        )
        require(h["excerpt"] == expected, (name, "wrong declaration"))

    for mode in ("normal", "restore"):
        root = scratch / mode
        shipping.create(root, "base")
        query(root, "prepare-index")
        hits = query(root, "search", "quote", "--mode", "declarations")["hits"]
        require(
            sorted(x["path"] for x in hits) == ["domestic.ts", "international.ts"],
            "duplicate names",
        )
        verify(root, "domestic.ts", "quote", "function quote() { return 17; }")
        change_price.change(root, mode)
        verify(root, "domestic.ts", "quote", "function quote() { return 29; }")
        query(root, "prepare-index")
        verify(root, "domestic.ts", "quote", "function quote() { return 29; }")
        print("PASS duplicate names and edit", mode)

    for mode in ("pair", "linked"):
        paths = navigation.create(scratch / mode, mode)
        for root in paths:
            query(root, "prepare-index")
        for root, price in zip(paths * 2, [17, 29, 17, 29]):
            verify(root, "fare.ts", "rate", f"function rate() {{ return {price}; }}")
        print("PASS checkout isolation", mode)

    root = scratch / "links"
    shipping.create(root, "edges")
    query(root, "prepare-index")
    references = query(root, "find-references", "domestic.ts", "quote")["references"]
    sites = sorted(
        (item["site"]["path"], item["site"]["start_line"]) for item in references
    )
    require(sites == [("checkout.ts", 2), ("direct.ts", 2), ("reader.ts", 2)], sites)
    dest = query(root, "follow-import", "checkout.ts", "price")["destination"]
    require(
        dest["path"] == "domestic.ts"
        and dest["excerpt"] == "function quote() { return 17; }",
        "alias",
    )
    calls = query(
        root, "find-call-impact", "domestic.ts::quote#function", "--max-depth", "1"
    )
    locations = [
        (c["path"][0]["call_site"]["path"], c["path"][0]["call_site"]["start_line"])
        for c in calls["callers"]
        if c["status"] == "verified"
    ]
    require(
        sorted(locations) == sites and calls["status"] == "complete", "one-hop calls"
    )
    other = query(
        root, "find-call-impact", "international.ts::quote#function", "--max-depth", "1"
    )
    require(not other["callers"], "incorrect namesake")
    print(
        "PASS domestic calls, lexical sites and alias destination. Namesake coverage",
        other["status"],
    )

    root = scratch / "unicode"
    shipping.create(root, "unicode")
    query(root, "prepare-index")
    overloads = query(root, "find-declaration", "prices.ts", "charge")
    require(overloads.get("status") == "ambiguous", "overload status")
    hits = overloads["hits"]
    require(sorted(h["start_line"] for h in hits) == [2, 3, 4], "overloads")
    excerpt = query(root, "read-source", "prices.ts", "2", "4")["excerpt"]
    require(
        excerpt.encode()
        == b"".join((root / "prices.ts").read_bytes().splitlines(True)[1:4]),
        "range bytes",
    )
    print("PASS overloads and original line endings")

    for mode in ("ts", "py", "rs", "vue"):
        root = navigation.create(scratch / mode, mode)[0]
        name = "fare." + mode
        query(root, "prepare-index")
        if mode == "vue":
            data = query(root, "find-declaration", name, "rate")
            print("Vue declaration lookup", data.get("status"))
            outline = query(root, "outline-file", name)
            literal = query(root, "search", "rate")
            print("Vue outline", outline.get("status"), outline.get("reason"))
            require(
                any(
                    h["path"] == name
                    and h["start_line"] == 3
                    and "return 17" in h["excerpt"]
                    for h in literal["hits"]
                ),
                "Vue literal discovery",
            )
            excerpt = query(root, "read-source", name, "3", "4")["excerpt"]
            require(
                excerpt == "".join(navigation.examples[mode].splitlines(True)[2:4]),
                "Vue fallback",
            )
        else:
            expected = {
                "ts": "function rate() { return 17; }",
                "py": "def rate():\n    return 17",
                "rs": "pub fn rate() -> i32 { 17 }",
            }[mode]
            verify(root, name, "rate", expected)
        print("PASS source recovery", mode)


if __name__ == "__main__":
    exe = Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory() as d:
        check(exe, Path(d))
