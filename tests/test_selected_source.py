import unittest
from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import Mock, call

from benchmarks.selected_source import Read, Selection, run_selected_source


class SelectedSourceTests(unittest.TestCase):
    def setUp(self):
        left = Selection("lib/first.ts", 10, 40, "left")
        right = Selection("src/second.ts", 29, 68, "right")
        fresh = replace(right, handle="fresh")
        renamed = replace(right, handle="renamed")
        self.lookups = [[right, left], [left, fresh], [left], [renamed]]
        first = Read("current", left.path, 10, 40, b"function price() { return 1; }")
        second = Read("current", right.path, 29, 68, 'function price() {\r\n  return "🍐";\r\n}'.encode())
        final = replace(second, excerpt='function total() {\r\n  return "🍎";\r\n}'.encode())
        self.reads = [first, second, Read("stale"), second, Read("stale"), first, final]

    def run_script(self):
        snapshots = []
        adapter = Mock()
        adapter.lookup.side_effect = self.lookups

        @contextmanager
        def open_adapter(root):
            observations = iter(self.reads)

            def observe(_handle):
                snapshots.append((root / "src/second.ts").read_bytes())
                return next(observations)

            adapter.read.side_effect = observe
            yield adapter

        run_selected_source(open_adapter)
        self.assertEqual(adapter.lookup.call_args_list, [call("price")] * 3 + [call("total")])
        self.assertEqual(adapter.read.call_args_list, [
            call("left"), call("right"), call("right"), call("fresh"),
            call("fresh"), call("left"), call("renamed"),
        ])
        original, outside_edit, rename = snapshots[1], snapshots[2], snapshots[4]
        self.assertEqual(original[29:68], self.reads[1].excerpt)
        self.assertEqual(rename[29:68], self.reads[-1].excerpt)
        self.assertIn(b" A\r\n", original)
        self.assertEqual(outside_edit, original.replace(b" A\r\n", b" B\r\n"))
        self.assertEqual(rename, outside_edit.replace(b"price", b"total").replace("🍐".encode() + b'"', "🍎".encode() + b'"'))
        self.assertEqual(len({len(original), len(outside_edit), len(rename)}), 1)

    def test_scripted_observations(self):
        self.run_script()

    def test_current_after_outside_edit_fails(self):
        self.reads[2] = self.reads[1]
        with self.assertRaisesRegex(ValueError, "expected stale"):
            self.run_script()

    def test_wrong_duplicate_fails(self):
        self.reads[1] = self.reads[0]
        with self.assertRaisesRegex(ValueError, "expected current read from src/second"):
            self.run_script()

    def test_stale_with_empty_excerpt_fails(self):
        self.reads[2] = Read("stale", excerpt=b"")
        with self.assertRaisesRegex(ValueError, "without excerpt"):
            self.run_script()

    def test_correct_excerpt_at_wrong_offset_fails(self):
        self.reads[3] = replace(self.reads[3], start_byte=28)
        with self.assertRaisesRegex(ValueError, "byte range"):
            self.run_script()

    def test_retained_record_after_rename_fails(self):
        self.lookups[2] = self.lookups[1]
        with self.assertRaisesRegex(ValueError, "lookup paths"):
            self.run_script()
