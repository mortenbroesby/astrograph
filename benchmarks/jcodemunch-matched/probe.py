"""Replay the three pinned frameworks and five published natural-language queries."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

import tiktoken
from jcodemunch_mcp.encoding.decoder import decode

ENC = tiktoken.get_encoding("cl100k_base")
PUBLISHED_ROW = re.compile(r'^\| `([a-z -]+)` \| [\d,]+ \| ([\d,]+) \| ([\d,]+) \| [\d.]+x', re.M)


@contextmanager
def client(command, cwd, env):
    with subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as process:
        def send(method, params=None, wait=True):
            packet = {"jsonrpc":"2.0", "method":method}
            if params is not None:
                packet["params"] = params
            if wait:
                packet["id"] = 1
            process.stdin.write(json.dumps(packet) + "\n")
            process.stdin.flush()
            if wait:
                reply = json.loads(process.stdout.readline())
                if "error" in reply or reply.get("result", {}).get("isError"):
                    raise ValueError(f"{method} failed: {str(reply)[:500]}")
                return reply["result"]
        try:
            send("initialize", {"protocolVersion":"2025-06-18", "capabilities":{},
                                "clientInfo":{"name":"matched-lookup", "version":"1"}})
            send("notifications/initialized", wait=False)
            yield send
        finally:
            process.stdin.close()
            process.wait(timeout=30)


def texts(result):
    return [item["text"] for item in result["content"] if item.get("type") == "text"]


def tokens(result):
    return sum(len(ENC.encode_ordinary(text)) for text in texts(result))


def score_astrograph(root, hits, anchors):
    evidence = []
    for path, first, last in anchors:
        for i, hit in enumerate(hits, 1):
            if hit["path"] == path and hit["start_line"] <= first and last <= hit["end_line"]:
                evidence.append({"rank": i, "path": path, "lines": [first, last]})
                break
    for hit in hits:
        file = (root / hit["path"]).resolve()
        assert file.is_relative_to(root)
        data = file.read_bytes()
        first, last = hit["start_byte"], hit["end_byte"]
        assert 0 <= first < last <= len(data)
        assert data[first:last].decode() == hit["excerpt"]
        assert data[:first].count(b"\n") + 1 == hit["start_line"]
        assert data[:last-1].count(b"\n") + 1 == hit["end_line"]
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("astrograph", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    manifest = json.loads((work / "tasks.json").read_text())
    reference = (work / "results.md").read_text()
    anchors = json.loads((Path(__file__).with_name("anchors.json")).read_text())
    rows = []
    for repo in manifest["repos"]:
        slug = repo["id"].split("/")[-1]
        root = (work / slug).resolve()
        assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() == repo["sha"]
        assert not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=root)
        section = reference.split(f"## {repo['id']}\n", 1)[1].split("\n## ", 1)[0]
        published = {q:(int(g.replace(",","")), int(j.replace(",","")))
                     for q,g,j in PUBLISHED_ROW.findall(section)}
        assert len(published) == 5
        with client([args.astrograph.resolve(), "serve", "--root", root], root,
                    dict(os.environ, ASTROGRAPH_NO_CACHE="1")) as send:
            for task, expected in zip(manifest["tasks"], anchors[slug], strict=True):
                query = task["query"]
                params = {"name":"search_code","arguments":{"query":query,"limit":5}}
                direct = send("tools/call", params)
                hits = json.loads(texts(direct)[0])
                evidence = score_astrograph(root, hits, expected)
                auto = send("tools/call", {"name":"search_code","arguments":dict(params["arguments"],format="auto")})
                auto_text = texts(auto)[0]
                auto_hits = (decode(auto_text)["hits"] if auto_text.startswith("#MUNCH/1")
                             else json.loads(auto_text))
                assert auto_hits == hits
                three = send("tools/call", {"name":"search_code","arguments":dict(params["arguments"],limit=3)})
                three_hits = json.loads(texts(three)[0])
                assert three_hits == hits[:3]
                grep, jcm = published[query]
                rows.append({"repo":repo["id"], "commit":repo["sha"], "query":query,
                             "published_grep":grep, "published_jcodemunch":jcm,
                             "astrograph_json":tokens(direct), "astrograph_auto":tokens(auto),
                             "astrograph_json_top3":tokens(three),
                             "astrograph_paths":[hit["path"] for hit in hits],
                             "astrograph_anchor_matches":evidence})
    assert len(rows) == 15
    print(json.dumps({"astrograph_binary_sha256":hashlib.sha256(args.astrograph.read_bytes()).hexdigest(),
                      "tiktoken":tiktoken.__version__, "tokenizer":"cl100k_base",
                      "rows":rows}, indent=2))


if __name__ == "__main__":
    main()
