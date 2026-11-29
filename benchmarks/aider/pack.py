"""Prepare offline tree proofs for mapped source paths without sending labels to Aider."""
import argparse
import base64
import json
from pathlib import Path
import subprocess

from benchmarks.comparators.source import resolve
from .capture import HERE, advertised


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout",type=Path)
    parser.add_argument("record",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    existing = json.loads((HERE.parent/"comparators/source-objects.json").read_bytes())
    collected = {}
    def read(kind,key):
        data = subprocess.check_output(["git","-C",str(args.checkout),"cat-file",kind,key])
        if key not in existing:
            collected[key] = base64.b64encode(data).decode()
        return data
    for event in json.loads(args.record.read_bytes())["setup"]:
        for path in advertised(event.get("display","")):
            resolve(path,read)
    args.output.write_text(json.dumps(collected,sort_keys=True,indent=2)+"\n")


if __name__ == "__main__":
    main()
