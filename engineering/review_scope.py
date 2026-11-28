"""Run from the trusted base. Classify changes that require separate owner review."""
import fnmatch
import subprocess
import sys

PROTECTED = ("AGENTS.md", ".github/*", ".codex/*", ".agents/*", "engineering/*",
             "specs/*", "tests/*", "benchmarks/questions.json", "benchmarks/corpora/*",
             "benchmarks/fixtures/*", "benchmarks/replay.py")


def protected_changes(base, head):
    # Disable rename detection so moving a protected file also records its deletion.
    raw = subprocess.check_output(["git", "diff", "--no-renames", "--name-only",
                                   "-z", base + "..." + head])
    return [name for name in raw.decode().split("\0") if name and
            any(fnmatch.fnmatchcase(name, pattern) for pattern in PROTECTED)]


if __name__ == "__main__":
    paths = protected_changes(*sys.argv[1:])
    if paths:
        print("Separate review required for verification or policy changes:")
        print("\n".join(paths))
    sys.exit(bool(paths))
