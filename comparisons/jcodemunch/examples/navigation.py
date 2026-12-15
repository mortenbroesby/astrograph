"""Generate original navigation examples in a new directory."""

import os
import subprocess
import sys
from pathlib import Path

ts = "export function rate() { return 17; }\nexport function total() { return rate(); }\n"
examples = {
    "ts": ts,
    "py": "def rate():\n    return 17\n\ndef total():\n    return rate()\n",
    "rs": "pub fn rate() -> i32 { 17 }\npub fn total() -> i32 { rate() }\n",
    "vue": '<template>{{ total() }}</template>\n<script setup lang="ts">\n'
    + ts.replace("export ", "")
    + "</script>\n",
}


def create(base, mode):
    base.mkdir()
    if mode in examples:
        (base / ("fare." + mode)).write_text(examples[mode])
        return [base]
    if mode not in ("pair", "linked"):
        raise ValueError(mode)
    left, right = [base / side / "fares" for side in ("left", "right")]
    left.mkdir(parents=True)
    (left / "fare.ts").write_text(ts)
    if mode == "linked":

        def git(*args):
            subprocess.run(
                [
                    "git",
                    "-c",
                    "core.hooksPath=/dev/null",
                    "-c",
                    "commit.gpgSign=false",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    *args,
                ],
                cwd=left,
                check=True,
                env={
                    "PATH": os.environ["PATH"],
                    "HOME": str(base.resolve()),
                    "GIT_CONFIG_NOSYSTEM": "1",
                },
            )

        git("init", "-q")
        git("add", "fare.ts")
        git("commit", "-qm", "Initial price")
        git("worktree", "add", "-q", "-b", "alternate", str(right.resolve()))
    else:
        right.mkdir(parents=True)
    (right / "fare.ts").write_text(ts.replace("17", "29"))
    return [left, right]


if __name__ == "__main__":
    create(Path(sys.argv[1]), sys.argv[2])
