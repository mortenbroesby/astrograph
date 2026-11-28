import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class SearchHookTests(unittest.TestCase):
    def test_registered_command_routes_both_shells(self):
        routes = json.loads(Path(".codex/hooks.json").read_text())["hooks"]["PreToolUse"]
        route, = [r for r in routes if "jcodemunch-search" in r["hooks"][0]["command"]]
        repo = str(Path.cwd())
        with tempfile.TemporaryDirectory() as tmp:
            cli = Path(tmp) / "jcodemunch-mcp"
            cli.write_text("""#!/usr/bin/env python3
import json, os, sys
p = json.load(sys.stdin)
assert sys.argv[1:] == ["hook-pretooluse"] and os.environ["JCODEMUNCH_ENFORCE"] == "strict"
assert p == {"tool_name":"Bash","cwd":os.getcwd(),"tool_input":{"command":"rg run_suite engineering"}}
print(json.dumps({"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny"}}))
""")
            cli.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"])
            env.pop("JCODEMUNCH_ENFORCE", None)
            for name, cwd, args, deny in [
                ("exec_command", "/", {"cmd": "rg run_suite engineering", "workdir": repo}, True),
                ("Bash", repo, {"command": "rg run_suite engineering"}, True),
                ("exec_command", repo, {"cmd": "git status --short"}, False),
            ]:
                self.assertRegex(name, route["matcher"])
                reply = subprocess.check_output(["sh", "-c", route["hooks"][0]["command"]],
                    input=json.dumps({"tool_name": name, "cwd": cwd, "tool_input": args}),
                    env=env, text=True)
                if deny:
                    self.assertEqual(json.loads(reply)["hookSpecificOutput"]["permissionDecision"], "deny")
                else:
                    self.assertEqual(reply, "")
