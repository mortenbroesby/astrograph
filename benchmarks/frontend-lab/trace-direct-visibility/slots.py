"""One-attempt receipt lifecycle rehearsal. Caller must verify the frozen plan."""
import json
from pathlib import Path
import sys
import os
import shutil
import signal
import subprocess
import time

# Reuse the launcher and trace readers from the preceding qualification.
sys.path.append(str(Path(__file__).resolve().parents[1] / "trace-connecting-source"))

import launch


def run_slot(slot, plan, catalog, deadline, auth_file):
    terminal = slot / "terminal.json"
    reserved = slot / "launch.json"
    if terminal.exists() or reserved.exists():
        raise ValueError("Slot already has a reservation or terminal receipt")

    start = time.monotonic()
    with reserved.open("x") as receipt:
        json.dump(dict(plan=plan, started_unix_ns=time.time_ns()), receipt)
        receipt.write("\n")
    code, state, child = None, "launch-failed", None
    profile = slot / "client-config"
    auth = profile / "auth.json"
    try:
        profile.mkdir(mode=0o700)
        shutil.copyfile(catalog, profile / "models.json")
        if not auth_file.is_file():
            raise FileNotFoundError("Expected the configured client credential file")
        auth.symlink_to(auth_file)
        env = {key: value for key, value in os.environ.items()
               if key not in ("CODEX_THREAD_ID", "CODEX_SESSION_ID", "CODEX_TOOL_CALL_ID", "CODEX_CI")}
        env.update(CODEX_HOME=str(profile), CODEX_ROLLOUT_TRACE_ROOT=str(slot / "traces"),
                   PATH=str(slot / "tools") + os.pathsep + os.environ["PATH"])
        with (slot / "events").open("xb") as events, (slot / "stderr").open("xb") as errors:
            child = subprocess.Popen(plan["argv"], cwd=slot / "corpus", env=env,
                                     stdout=events, stderr=errors, start_new_session=True)
            launch.native.write(slot / "process.json", dict(pid=child.pid, pgid=child.pid,
                                                          observed_unix_ns=time.time_ns()))
            try:
                code = child.wait(timeout=deadline)
                state = "completed" if code == 0 else "failed"
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                code = child.wait()
                state = "timeout"
    except OSError as error:
        if child is not None and child.poll() is None:
            raise
        # Keep setup/spawn failure in the denominator without exposing credentials.
        with (slot / "launch-error").open("x") as output:
            output.write(type(error).__name__ + "\n")
    finally:
        if auth.is_symlink():
            auth.unlink()
    launch.native.write(terminal, dict(state=state, exit_code=code,
                                      seconds=time.monotonic() - start))
    return state
