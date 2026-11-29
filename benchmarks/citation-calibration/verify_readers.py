"""Verify authorized local reader evidence against the public commitments."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_session_start(row, audit):
    require(row["started_at"] == audit["session_started"], "session start mismatch")


def verify(root):
    public = json.loads((HERE / "reader-access.json").read_bytes())
    packet, rules, sealed = json.loads((HERE / "public-records.json").read_bytes())
    manifest = sha256((root / "packet/reader-manifest.json").read_bytes()).hexdigest()
    rosters = []
    session_ids = set()
    for row in public["readers"]:
        name = row["reader"]
        raw = (root / f"{name}-audit.json").read_bytes()
        require(sha256(raw).hexdigest() == row["assignment_and_tools_sha256"], "reader audit changed")
        audit = json.loads(raw)
        check_session_start(row, audit)
        session_ids.add(audit["session_id"])
        require(sha256(audit["session_id"].encode()).hexdigest() == row["source_session_sha256"], "wrong reader")
        require(audit["assignment"]["fork_turns"] == "none", "reader inherited a conversation")
        require(audit["reader"] == name and manifest == row["reader_manifest_sha256"], "reader identity")
        ops = audit["operations"]
        require(len(ops) == row["tool_calls"] and ops[0]["timestamp"] == row["first_tool_at"]
                and ops[-1]["timestamp"] == row["last_tool_at"], "operation inventory")
        at = datetime.fromisoformat
        require(at(packet["created_at"]) < at(rules["created_at"])
                < at(audit["assignment"]["timestamp"]) <= at(audit["session_started"])
                <= at(ops[0]["timestamp"]), "study chronology")
        if name in ("first", "second"):
            require(at(ops[-1]["timestamp"]) < at(sealed["created_at"]), "judgment chronology")
        else:
            require(at(sealed["created_at"]) < at(ops[0]["timestamp"]), "supplemental replay chronology")
        data = (root / f"{name}.json").read_bytes()
        require(sha256(data).hexdigest() == row["judgments_sha256"], "judgments changed")
        rosters.append({r["id"]: r["verdict"] for r in json.loads(data)})
    require(len(session_ids) == len(rosters) == 3, "expected three independent sessions")
    a, b, third = rosters
    require(a.keys() == b.keys() == third.keys() and len(a) == 16, "incomplete replay")
    disputes = sorted(i for i in a if a[i] != third[i])
    require(public["primary_reader_agreement"] == sum(a[i] == b[i] for i in a)
            and public["supplemental_replay_disagreements"] == disputes
            and public["supplemental_replay_agreement"] == len(a) - len(disputes), "replay disagreements")
    print(f"Verified three distinct reader sessions; independent replay agreement {len(a)-len(disputes)}/{len(a)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    verify(parser.parse_args().inputs)
