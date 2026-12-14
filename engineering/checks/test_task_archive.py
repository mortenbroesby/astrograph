"""Protect task identities and verify retirement against the PR base."""
import json
import os
from pathlib import Path
import subprocess
import unittest

from runner import FROZEN_INPUTS, validate_selection_task

ROOT = Path(__file__).resolve().parents[2]
QUEUE = "engineering/tasks.json"
ARCHIVE = "engineering/tasks.archive.json"


def ids(rows):
    names = {row["id"] for row in rows}
    if len(names) != len(rows):
        raise ValueError("Duplicate task ID")
    return names


def canonical(rows):
    # Python compares True equal to 1. Preserve the JSON type of every field.
    return json.dumps(rows, sort_keys=True, allow_nan=False)


def check_retirement(previous, history, queue, archive):
    current = ids(queue + archive)
    if not ids(previous) <= current:
        raise ValueError("A task was dropped instead of being retired")
    if canonical(archive) == canonical(history):
        return  # Ordinary scheduling may add or amend active tasks.
    moved = ids(archive) - ids(history)
    if canonical(archive) != canonical(history + [row for row in previous if row["id"] in moved]):
        raise ValueError("Append original contracts in their original order")
    if canonical(queue) != canonical([row for row in previous if row["id"] not in moved]):
        raise ValueError("Keep the remaining contracts unchanged during retirement")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


class TaskArchiveTest(unittest.TestCase):
    def test_queue_and_history(self):
        queue = json.loads((ROOT / QUEUE).read_text())
        archive = json.loads((ROOT / ARCHIVE).read_text())
        ids(queue + archive)
        self.assertTrue(FROZEN_INPUTS <= ids(queue))
        for task in queue:
            with self.subTest(task=task["id"]):
                validate_selection_task(task)
        # Engineering CI supplies the base SHA. Standalone checkouts need no history.
        if base := os.environ.get("BASE"):
            previous = json.loads(git("show", f"{base}:{QUEUE}"))
            history = json.loads(git("show", f"{base}:{ARCHIVE}")) if git("ls-tree", base, "--", ARCHIVE) else []
            check_retirement(previous, history, queue, archive)
            self.assertEqual(canonical([r for r in queue if r["id"] in FROZEN_INPUTS]),
                             canonical([r for r in previous if r["id"] in FROZEN_INPUTS]))

    def test_retirement_preserves_records_and_allows_later_approvals(self):
        old, a, b, c = ({"id": name} for name in "oabc")
        check_retirement([a, b, c], [old], [b], [old, a, c])
        check_retirement([b], [old, a, c], [b, {"id": "new"}], [old, a, c])
        for queue, archive in (([b], [old]), ([b], [old, c, a]), ([b], [old, dict(a, goal="changed"), c]),
                               ([], [old, a, c]), ([b], [a, c]), ([c, b], [old, a])):
            with self.subTest(queue=queue, archive=archive), self.assertRaises(ValueError):
                check_retirement([a, b, c], [old], queue, archive)

    def test_retirement_rejects_boolean_in_place_of_numeric_budget(self):
        old = {"id": "prior", "max_attempts": 1}
        new = {"id": "new", "max_attempts": 1}
        bad = dict(old, max_attempts=True)
        with self.assertRaises(ValueError):
            check_retirement([old], [], [], [bad])
        with self.assertRaises(ValueError):
            check_retirement([old, new], [], [bad], [new])
        with self.assertRaises(ValueError):
            check_retirement([new], [old], [new], [bad])

    def test_duplicate_controls(self):
        a, b = {"id": "a"}, {"id": "b"}
        for queue, archive in (([a, a], [b]), ([a], [b, b]), ([a], [b, a])):
            with self.subTest(queue=queue, archive=archive), self.assertRaisesRegex(ValueError, "Duplicate"):
                check_retirement([a], [b], queue, archive)
