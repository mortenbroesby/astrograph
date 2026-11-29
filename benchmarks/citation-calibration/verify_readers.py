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
    packet, rules, sealed, _, _ = json.loads(
        (HERE / "public-records.json").read_bytes()
    )
    manifest = sha256((root / "packet/reader-manifest.json").read_bytes()).hexdigest()
    rosters = []
    session_ids = set()
    for row in public["readers"]:
        name = row["reader"]
        raw = (root / f"{name}-audit.json").read_bytes()
        require(
            sha256(raw).hexdigest() == row["assignment_and_tools_sha256"],
            "reader audit changed",
        )
        audit = json.loads(raw)
        check_session_start(row, audit)
        session_ids.add(audit["session_id"])
        require(
            sha256(audit["session_id"].encode()).hexdigest()
            == row["source_session_sha256"],
            "wrong reader",
        )
        require(
            audit["assignment"]["fork_turns"] == "none",
            "reader inherited a conversation",
        )
        require(
            audit["reader"] == name and manifest == row["reader_manifest_sha256"],
            "reader identity",
        )
        result_bytes = (root / f"{name}-tool-results.json").read_bytes()
        require(
            sha256(result_bytes).hexdigest() == ORIGINAL_TOOL_SEALS[name],
            "original tool results changed",
        )
        ops = audit["operations"]
        results = json.loads(result_bytes)
        require(
            len(results) == len(ops)
            and all(
                r["input"] == op["command"]
                and r["timestamp"] == op["timestamp"]
                and r["output"]
                for r, op in zip(results, ops)
            ),
            "original tool inputs or results mismatch",
        )
        require(
            len(ops) == row["tool_calls"]
            and ops[0]["timestamp"] == row["first_tool_at"]
            and ops[-1]["timestamp"] == row["last_tool_at"],
            "operation inventory",
        )
        at = datetime.fromisoformat
        require(
            at(packet["created_at"])
            < at(rules["created_at"])
            < at(audit["assignment"]["timestamp"])
            <= at(audit["session_started"])
            <= at(ops[0]["timestamp"]),
            "study chronology",
        )
        if name in ("first", "second"):
            require(
                at(ops[-1]["timestamp"]) < at(sealed["created_at"]),
                "judgment chronology",
            )
        else:
            require(
                at(sealed["created_at"]) < at(ops[0]["timestamp"]),
                "supplemental replay chronology",
            )
        data = (root / f"{name}.json").read_bytes()
        require(
            sha256(data).hexdigest() == row["judgments_sha256"], "judgments changed"
        )
        rosters.append({r["id"]: r["verdict"] for r in json.loads(data)})
    require(
        len(session_ids) == len(rosters) == 3, "expected three independent sessions"
    )
    a, b, third = rosters
    require(a.keys() == b.keys() == third.keys() and len(a) == 16, "incomplete replay")
    disputes = sorted(i for i in a if a[i] != third[i])
    require(
        public["primary_reader_agreement"] == sum(a[i] == b[i] for i in a)
        and public["supplemental_replay_disagreements"] == disputes
        and public["supplemental_replay_agreement"] == len(a) - len(disputes),
        "replay disagreements",
    )
    print(
        f"Verified three distinct reader sessions; independent replay agreement {len(a) - len(disputes)}/{len(a)}"
    )


ORIGINAL_TOOL_SEALS = {
    "first": "e6716c37741290c6f94355e01f2684b86a9ce25c77cbab3f3aabdcc6ef1b0a21",
    "second": "a46c76e347990f51cddd1f503f03f61ee5dad2b3107621871d279389ead6917c",
    "third": "de6d524c4d0854da68ec6f0d1d38df3d51e2a3cab01d0cb0e36505b99cd501f0",
}


def plaintext_votes(root):
    repeat = root / "prospective-repeat"
    records = json.loads((HERE / "public-records.json").read_bytes())
    before, after = records[-2:]
    views = []
    for directory in sorted((root / "packet/reader").iterdir()):
        answer = json.loads((directory / "answer.json").read_bytes())
        require(
            set(answer) == {"question", "claims"}
            and all(
                set(c) == {"text", "citations"}
                and all(
                    set(cite) == {"path", "start", "end"} for cite in c["citations"]
                )
                for c in answer["claims"]
            ),
            "unexpected fields in blind answer",
        )
        source = {
            f.relative_to(directory / "source").as_posix(): f.read_text(
                encoding="utf-8"
            )
            for f in sorted((directory / "source").rglob("*"))
            if f.is_file()
        }
        views.append(dict(id=directory.name, answer=answer, source=source))
    require(len(views) == 16, "unexpected case inventory")
    ids = {v["id"] for v in views}
    panels = []
    sessions = set()
    invocation = (repeat / "reader_invocation.py").read_bytes()
    require(
        sha256(invocation).hexdigest()
        == "520fec62b88b120c38c8f3d02d434538cfbac4efdfb375e2eab033e77635cb88",
        "invocation changed",
    )
    for role, expected in (("alpha", views), ("beta", views[::-1])):
        prompt = (repeat / f"{role}-prompt.txt").read_bytes()
        text = (repeat / f"{role}-response.txt").read_bytes()
        receipt_bytes = (repeat / f"{role}-receipt.json").read_bytes()
        receipt_hash = {
            "alpha": "72074f9675c3262b02d94cf0771db5caa6097a0607990f80e6cfd754ed5a700d",
            "beta": "26f01aa2f4bdbfd945777b21d00602765d3ed5f902634fb84ff1cda52865041f",
        }[role]
        require(
            sha256(receipt_bytes).hexdigest() == receipt_hash,
            "plaintext session receipt changed",
        )
        receipt = json.loads(receipt_bytes)
        p, r = sha256(prompt).hexdigest(), sha256(text).hexdigest()
        require(
            p in before["body"]
            and r in after["body"]
            and (p, r) == (receipt["prompt_sha256"], receipt["response_sha256"]),
            "plaintext commitments changed",
        )
        rule, cases = prompt.decode().split("\n", 1)
        require(
            json.loads(cases) == expected and "Use no tools." in rule,
            "unexpected plaintext input",
        )
        require(
            datetime.fromisoformat(before["created_at"]).timestamp()
            < receipt["started"]
            < receipt["ended"]
            < datetime.fromisoformat(after["created_at"]).timestamp(),
            "plaintext reader chronology",
        )
        require(
            receipt["argv"]
            == [
                "codex",
                "exec",
                "--ignore-user-config",
                "--ephemeral",
                "--skip-git-repo-check",
                "--disable",
                "apps",
                "--disable",
                "plugins",
                "--disable",
                "memories",
                "--disable",
                "multi_agent",
                "--sandbox",
                "read-only",
                "--model",
                "gpt-6.1-terra",
                "--json",
                "-",
            ]
            and receipt["exit_code"] == 0
            and receipt["tool_free"] is True
            and receipt["item_types"] == ["agent_message"]
            and receipt["events"]
            == ["thread.started", "turn.started", "item.completed", "turn.completed"]
            and len(receipt["session_ids"]) == 1,
            "invocation or tool events mismatch",
        )
        sessions.update(receipt["session_ids"])
        failed = json.loads(
            (repeat / f"unsupported-model-{role}-receipt.json").read_bytes()
        )
        require(
            failed["exit_code"] != 0
            and not (repeat / f"unsupported-model-{role}-response.txt").read_bytes(),
            "unexpected judgment from failed invocation",
        )
        lines = text.decode().strip().splitlines()
        body = (
            "\n".join(lines[1:-1])
            if lines[0].startswith("```") and lines[-1] == "```"
            else text
        )
        items = json.loads(body)
        require(
            len(items) == 16
            and {i["id"] for i in items} == ids
            and all(
                set(i) == {"id", "verdict", "reason", "format"}
                and i["verdict"] in ("accept", "reject", "disputed")
                and i["format"] in ("pass", "fail", "unknown")
                and i["reason"].strip()
                for i in items
            ),
            "invalid plaintext decisions",
        )
        panels.append({i["id"]: i["verdict"] for i in items})
    require(len(sessions) == 2, "expected two distinct plaintext readers")
    return panels


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    inputs = parser.parse_args().inputs
    verify(inputs)
    plaintext_votes(inputs)
    print("Verified both plaintext prompts, tool-free sessions and decisions")
