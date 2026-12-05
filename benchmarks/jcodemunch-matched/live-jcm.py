"""Count actual JCodeMunch MCP content and validate retrieved source on pinned inputs."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from jcodemunch_mcp.encoding.decoder import decode
from probe import client, texts, tokens


def payload(result):
    text = texts(result)[0]
    return decode(text) if text.startswith("#MUNCH/1") else json.loads(text)


def grade(root, fetched, anchors):
    evidence = []
    statuses = []
    for rank, hit in enumerate(fetched, 1):
        path = hit.get("file")
        source = hit.get("source")
        start = hit.get("line")
        end = hit.get("end_line")
        status = "outline"
        if path and source and start and end:
            file = (root / path).resolve()
            assert file.is_relative_to(root)
            lines = file.read_bytes().decode().splitlines(keepends=True)
            window = "".join(lines[start-1:end])
            position = window.find(source)
            if position >= 0:
                status = "exact"
                for expected, first, last in anchors:
                    if path != expected or not start <= first <= last <= end:
                        continue
                    target = "".join(lines[first-1:last])
                    target_at = sum(map(len, lines[start-1:first-1]))
                    target_start = target_at + len(target) - len(target.lstrip())
                    target_end = target_at + len(target.rstrip())
                    if position <= target_start and target_end <= position + len(source):
                        evidence.append({"rank": rank, "path": path, "lines":[first,last]})
            else:
                status = "source_does_not_match_full_span"
        statuses.append(status)
    return evidence, statuses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("binary", type=Path)
    parser.add_argument("astrograph_results", type=Path)
    parser.add_argument("--source-limit", type=int, choices=(3, 5), default=3,
                        help="Expand three sources for the published protocol, or five for a depth check.")
    args = parser.parse_args()
    work = args.work.resolve()
    binary = args.binary.resolve()
    manifest = json.loads((work / "tasks.json").read_text())
    reference = json.loads((work / "jcm_reference.json").read_text())
    records = json.loads(args.astrograph_results.read_text())
    anchors = json.loads(Path(__file__).with_name("anchors.json").read_text())
    rows = {(row["repo"],row["query"]): row for row in records["rows"]}
    assert subprocess.check_output([binary,"--version"],text=True).split()[-1] == reference["jcodemunch_version"]
    for repo in manifest["repos"]:
        slug = repo["id"].split("/")[-1]
        root = (work / slug).resolve()
        index = json.loads((work / f"index-{slug}.json").read_text())
        assert index["success"] and index["repo"] == repo["id"]
        assert index["file_count"] == reference["repos"][repo["id"]]["file_count"]
        assert index["symbol_count"] == reference["repos"][repo["id"]]["symbol_count"]
        env = dict(os.environ, CODE_INDEX_PATH=str(work / f"index-{slug}"),
                   JCODEMUNCH_SHARE_SAVINGS="0", JCODEMUNCH_LOG_LEVEL="ERROR")
        # Spend first-use notices outside the timed lookup corpus, as with the
        # published replay. A distinct MCP process handles each scored query.
        first_query = manifest["tasks"][0]["query"]
        with client([binary, "serve"], root, env) as send:
            send("tools/call", {"name": "search_symbols", "arguments": {
                "repo": repo["id"], "query": first_query, "max_results": 5, "format": "auto",
            }})
        for task, expected in zip(manifest["tasks"], anchors[slug], strict=True):
            query = task["query"]
            with client([binary, "serve"], root, env) as send:
                def call(name, **args):
                    return send("tools/call", {"name":name, "arguments":{
                        "repo":repo["id"], "format":"auto", **args}})

                search = call("search_symbols", query=query, max_results=5)
                results = payload(search)["results"]
                sources = [call("get_symbol_source", symbol_id=hit["id"]) for hit in results[:args.source_limit]]
                fetched = list(map(payload, sources))
                evidence, statuses = grade(root, fetched, expected)
                rows[(repo["id"],query)].update(
                    jcodemunch_live=tokens(search)+sum(map(tokens,sources)),
                    jcodemunch_search=tokens(search), jcodemunch_sources=list(map(tokens,sources)),
                    jcodemunch_paths=[hit.get("file") for hit in fetched],
                    jcodemunch_source_status=statuses, jcodemunch_anchor_matches=evidence,
                )
    records["jcodemunch_version"] = reference["jcodemunch_version"]
    if args.source_limit != 3:
        records["jcodemunch_source_limit"] = args.source_limit
    print(json.dumps(records,indent=2))


if __name__ == "__main__":
    main()
