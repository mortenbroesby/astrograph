"""Explain the next stable Rust and npm version from an immutable main snapshot."""
import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

SUBJECT = re.compile(
    r"(feat|fix|perf|refactor|docs|test|build|ci|chore|style|revert|release)"
    r"(?:\([^()\r\n]+\))?(!)?: (\S[^\r\n]*)"
)
STABLE = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
KINDS = ("none", "patch", "minor", "major")
# Reviewed pre-convention squash titles for the native 2.0 release line.
FEATURES = {
    "746fe025528a15a4e24865c6b8a83a8e12da65bd",
    "88b9898f71438e3c96ecfb2b5b0917108ffa458b",
}


def git(*args):
    return subprocess.check_output(["git", *args], text=True).rstrip("\n")


def validate(title):
    if not SUBJECT.fullmatch(title):
        raise ValueError("Expected a semantic title such as feat(cli): add source search")


def bump(base, head, title, body=""):
    paths = git("diff", "--no-renames", "--name-only", "-z", base, head).split("\0")
    if not any(p.startswith(("src/", "bin/")) or p in
               ("Cargo.toml", "Cargo.lock", "packaging/npm/stage.py") for p in paths):
        return 0
    match = SUBJECT.fullmatch(title)
    if (match and match[2]) or re.search(r"^BREAKING[ -]CHANGE: \S", body, re.M):
        return 3
    if head in FEATURES or (match and match[1] == "feat"):
        return 2
    return 1


def plan(main, head, title):
    validate(title)
    main, head = (git("rev-parse", "--verify", ref + "^{commit}") for ref in (main, head))
    tags = [t for t in git("tag", "--merged", main).splitlines() if STABLE.fullmatch(t)]
    if not tags:
        raise ValueError("No reachable stable release tag")
    tag = git("describe", "--first-parent", "--tags", "--abbrev=0", main,
              *(opt for t in tags for opt in ("--match", t)))
    version = tag[1:]
    manifest = tomllib.loads(git("show", f"{tag}:Cargo.toml"))
    if manifest["package"]["version"] != version:
        raise ValueError(f"{tag} disagrees with the tagged Cargo.toml")
    changes = []
    kinds = []
    for sha in git("rev-list", "--first-parent", "--reverse", f"{tag}..{main}").splitlines():
        subject = git("show", "-s", "--format=%s", sha)
        level = bump(sha + "^1", sha, subject, git("show", "-s", "--format=%b", sha))
        if level:
            kinds.append(level)
            changes.append(dict(commit=sha, title=subject, bump=KINDS[level]))
    pr = bump(git("merge-base", main, head), head, title)
    overall = max([pr, *kinds])
    parts = list(map(int, version.split(".")))
    if overall:
        index = 3 - overall
        parts[index] += 1
        parts[index + 1:] = [0] * (overall - 1)
    proposed = ".".join(map(str, parts))
    base = git("merge-base", main, head)
    def cargo_version(ref):
        return tomllib.loads(git("show", f"{ref}:Cargo.toml"))["package"]["version"]
    if cargo_version(head) != cargo_version(base) or title.startswith("release"):
        if cargo_version(head) != proposed:
            raise ValueError(f"Expected Cargo.toml version {proposed}")
        note = git("show", f"{head}:release/notes/{proposed}.md")
        if not note.strip():
            raise ValueError(f"Missing release notes for {proposed}")
    return dict(main=main, head=head, tag=tag, changes=changes, title=title,
                pr_bump=KINDS[pr], cumulative_bump=KINDS[overall],
                proposed_version=proposed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--message-file", type=Path)
    parser.add_argument("--main", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--title")
    args = parser.parse_args()
    if args.message_file:
        validate(args.message_file.read_text().partition("\n")[0])
    elif args.title:
        print(json.dumps(plan(args.main, args.head, args.title), indent=2))
    else:
        parser.error("supply --title or --message-file")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
