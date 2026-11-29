"""Validate the public commitments offline, or retrieve all five again with --live.

In the hosted PR verification job, --ci uses its checked-out BASE and CANDIDATE
to enable live verification when the study evidence changes. Every run verifies
the committed records. The JSON proof lists the mode, IDs, creation dates and
digests so the exact revision's job log can be inspected independently.
"""

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
REPO = "mortenbroesby/astrograph"
API = "https://api.github.com/repos/" + REPO
PINS = {
    7261709915: "8485050aa318a5ec1f8a68ea0913d34fbbe136c14eae959d032df9868fc3eea8",
    7262448875: "85709702855e3e98cc3119dff516809ce49152b292172dfad687ba263daf6f28",
    7262541559: "5483c5008c8f7d51c0e9e2194ff5ad06443054d1840698b74938aa97413f5b10",
    7263274631: "6da823d5bbd893abd03385561ecd8da356c1849aab96a6e65754e5db04bbf0ad",
    7263328080: "eec35dc554ab4025d8703c5c395fc864d88f7ab40e859002f613230c2e691530",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fetch(identifier):
    request = Request(
        f"{API}/issues/comments/{identifier}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "astrograph-provenance",
        },
    )
    with urlopen(request, timeout=12) as response:
        data = json.load(response)
    return {
        **{
            k: data[k]
            for k in ("id", "html_url", "issue_url", "created_at", "updated_at", "body")
        },
        "author": data["user"]["login"],
    }


def validate(records, protocol, seals):
    require([r["id"] for r in records] == list(PINS), "wrong public record inventory")
    previous = None
    receipts = []
    for r in records:
        identifier = r["id"]
        require(
            r["author"] == "mortenbroesby"
            and r["issue_url"] == API + "/issues/299"
            and r["html_url"]
            == f"https://github.com/{REPO}/issues/299#issuecomment-{identifier}",
            "wrong public issue or author",
        )
        created = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        require(
            r["updated_at"] == r["created_at"]
            and (previous is None or previous < created),
            "comment edited or chronology invalid",
        )
        previous = created
        raw = json.dumps(
            r, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == PINS[identifier], "public record digest changed")
        receipts.append(dict(id=identifier, created_at=r["created_at"], sha256=digest))
    require(protocol == records[1]["body"], "registered rules differ from public text")
    for key in ("packet/reader-manifest.json", "packet/custodian-manifest.json"):
        require(
            seals[key] in records[0]["body"] and seals[key] in protocol,
            "packet commitment differs",
        )
    for key in ("first.json", "second.json"):
        require(seals[key] in records[2]["body"], "judgment commitment differs")
    return receipts


def changed_on_host():
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("GITHUB_JOB") != "verify"
    ):
        return False
    result = subprocess.run(
        [
            "git",
            "diff",
            "--quiet",
            os.environ["BASE"] + "..." + os.environ["CANDIDATE"],
            "--",
            "benchmarks/citation-calibration",
            "tests/test_citation_calibration.py",
        ]
    )
    require(result.returncode in (0, 1), "unable to check study changes")
    return result.returncode == 1


def check(live):
    saved = json.loads((HERE / "public-records.json").read_bytes())
    records = [fetch(identifier) for identifier in PINS] if live else saved
    require(records == saved, "GitHub comments differ from offline records")
    receipts = validate(
        records,
        (HERE / "protocol.md").read_text(encoding="utf-8"),
        json.loads((HERE / "report.json").read_bytes())["seals"],
    )
    return {
        "study": "issue-299-provenance",
        "source": "live GitHub API" if live else "offline pinned records",
        "receipts": receipts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--live", action="store_true")
    modes.add_argument("--ci", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(check(args.live or (args.ci and changed_on_host())), sort_keys=True)
    )
