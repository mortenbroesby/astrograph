"""Prepare source-only review inputs after the roster finishes. The mapping stays private."""
import argparse
import hashlib
import json
import secrets
import shutil
from pathlib import Path

import capture


def prepare(roster, dest):
    dest.mkdir(mode=0o700)
    mapping = {}
    for slot in range(1, len(capture.ROSTER)+1):
        blind = secrets.token_hex(8)
        mapping[str(slot)] = blind
        path = roster/f"slot-{slot}"/"answer"
        answer = path.read_text() if path.is_file() else ""
        capture.write(dest/(blind+".json"),dict(id=blind,answer=answer,
                      answer_sha256=hashlib.sha256(answer.encode()).hexdigest()))
    capture.write(roster.parent/"blind-map.json",mapping)
    shutil.copyfile(capture.HERE/"grading.md",dest/"grading.md")
    shutil.copyfile(capture.HERE.parent/"oracle.json",dest/"oracle.json")
    for source in ("src/react/shallow.ts","src/vanilla/shallow.ts"):
        target = dest/source
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(roster/"slot-1"/"corpus"/source,target)
    (dest/"format.txt").write_text("""Return grades.json as an object keyed by opaque ID. Each value must contain answer_sha256, facts, contradiction, appropriate_abstention and rationale. facts maps each of cache, invoke, equal and different to {"correct":boolean,"claims":[zero-based supporting claim indices]}. Mark unsupported semantic facts false and preserve partial or absent citations. Supply rationale as brief public-source text. No other metadata.\n""")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roster",type=Path);parser.add_argument("destination",type=Path)
    args=parser.parse_args();prepare(args.roster,args.destination)
