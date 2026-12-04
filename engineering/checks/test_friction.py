import json
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class ReminderTests(unittest.TestCase):
    def test_registered_reminders_are_advisory_and_private(self):
        hooks = json.loads(Path(".codex/hooks.json").read_text())["hooks"]
        for event in ["Stop", "Interrupt"]:
            registered = [hook for entry in hooks[event] for hook in entry["hooks"]
                          if "friction-reminder.mjs" in hook["command"]]
            self.assertEqual(len(registered), 1)
            hook = registered[0]
            self.assertLessEqual(hook["timeout"], 3)
            for payload, advisory in [
                (json.dumps({"hook_event_name": event, "transcript_path": "PRIVATE_SENTINEL"}), True),
                (json.dumps({"hook_event_name": event, "stop_hook_active": True}), False),
                ('{"hook_event_name":"Other"}', False), ("{", False), ("x" * 70000, False),
            ]:
                with self.subTest(event=event, advisory=advisory):
                    result = subprocess.run(hook["command"], shell=True, input=payload,
                                            capture_output=True, text=True, timeout=3, check=True)
                    self.assertEqual(result.stderr, "")
                    self.assertLess(len(result.stdout.encode()), 500)
                    reply = json.loads(result.stdout)
                    self.assertEqual(set(reply), {"systemMessage"} if advisory else set())
                    if advisory:
                        self.assertIn(".friction/README.md", reply["systemMessage"])
                        self.assertNotIn("PRIVATE_SENTINEL", reply["systemMessage"])


class CaptureTests(unittest.TestCase):
    def test_capture_in_disposable_checkout(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in [Path("engineering/friction.mjs"), Path(".friction/templates/record.md")]:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, root / path)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                            "commit", "-qm", "Fixture", "--allow-empty"], cwd=root, check=True)
            revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            def capture(slug):
                return subprocess.run(["node", root / "engineering/friction.mjs", "new", slug],
                                      cwd=root, capture_output=True, text=True, check=False)

            self.assertNotEqual(capture("../escape").returncode, 0)
            result = capture("fixture-delay")
            self.assertEqual(result.returncode, 0, result.stderr)
            record = Path(result.stdout.strip())
            self.assertEqual(record.parent.resolve(), (root / ".friction/active").resolve())
            self.assertRegex(record.name, r"^\d{4}-\d{2}-\d{2}-fixture-delay\.md$")
            content = record.read_text()
            self.assertIn(record.name[:10], content)
            self.assertIn(revision, content)
            self.assertIn("# fixture delay", content)
            self.assertNotIn("{{", content)
            record.write_text("A filled observation\n")
            self.assertNotEqual(capture("fixture-delay").returncode, 0)
            self.assertEqual(record.read_text(), "A filled observation\n")
            archived = root / ".friction/archived" / record.name
            archived.parent.mkdir()
            record.rename(archived)
            self.assertNotEqual(capture("fixture-delay").returncode, 0)
            self.assertFalse(record.exists())
