## 1. Pin the workflow

- [x] Freeze two changed TypeScript implementations, a removed price call in a third file, and an unrelated same-name function. Add a function replacement across two files as the added and removed control. Verify all working versions in Node and retain the same-source jCodeMunch observations. [Baseline](baseline.json)

## 2. Compare versioned impact

- [x] Discover multiple eligible changed JS/TS paths in the active checkout against one pinned commit. Report supported added, removed and modified named functions using exact versioned declaration evidence.
- [x] Find verified direct and second-hop callers on both sides. Cover a relative import alias, a same-file call, the historically present price route, the stable tax route and the untouched sibling.
- [x] Exercise unavailable or ambiguous evidence, HEAD moving after the pin, changed live inputs during lookup and the minimum response budget. Preserve existing single-file and current-symbol operations.

## 3. Deliver

- [x] Pass independent exact-head CI and review, merge, replay the locked install and record the supported scope in the parity inventory.

## Installed delivery

[PR #658](https://github.com/mortenbroesby/astrograph/pull/658) merged as
`295b7679c6d6e48ddfb62814157b54263874609a`. The [exact hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49009986932)
and independent verifier receipt
`a94bb39af81a604c070b215264800f8d9e67b5ec2bdda7c1ed691a6eebf484b2`
passed. The locked install from the merged commit produced binary SHA-256
`5575ac0cf9996dc8e8763217bf1155ea3d4a576dc9ad673ae660450e2ab692c1`.

Both adapters returned the exact changed declarations and verified caller
routes in the two-file, removed-price-route and replacement-tax fixtures.
The positive control preserved the unchanged tax route. In the removal
fixture, the former price caller appeared only on the committed side. The
read-only replay also checked the same-file alias with CRLF and non-ASCII
source, depth one, the unchanged linked checkout and the 320-byte serialized
response limit. Injected changes after the pin preserved the original
historical revision and withheld the response when live source or live
membership changed. The shifted-coordinate control rejected its intentionally
wrong label before integration.

| Pinned variant | CLI response bytes | MCP result bytes |
| --- | ---: | ---: |
| Two changed files | 11,058 | 12,325 |
| Removed price route | 11,994 | 13,354 |
| Replaced tax function | 8,843 | 9,850 |

The same-source jCodeMunch 1.108.501 observations are in [the pinned fixture](baseline.json).
They show changed symbols and current file-level impact. Astrograph additionally
verified version-specific caller routes in both source trees for the supported
same-file and explicit relative-import cases. Package resolution, re-exports,
dynamic dispatch and wider traversal remain outside this comparison's verified
scope. Read-only detection used bounded path inventories and direct source
reads. The installed regression confirmed the index bytes were unchanged,
Git filters did not run, and blocked ancestor paths produced partial coverage.

From a checkout of the merged revision, install with the lockfile and replay
the focused public adapter controls:

```sh
cargo install --locked --path . --root /tmp/astrograph-impact-install
python3 -B rust/tests/worktrees.py /tmp/astrograph-impact-install/bin/astrograph \
  WorktreeSearchTests.test_multi_file_change_impact \
  WorktreeSearchTests.test_multi_file_change_impact_bounds_live_discovery \
  WorktreeSearchTests.test_multi_file_change_impact_does_not_run_git_filters \
  WorktreeSearchTests.test_multi_file_change_impact_withholds_blocked_ancestors
```

[The baseline](baseline.json) retains base source, worktree edits, source
hashes, comparator revisions and expected routes for all three variants.
Recreate source-equivalent worktrees from those bytes. The original
temporary revision identifies the recorded observation. This replay creates
a fresh pinned HEAD with the same source.

```sh
baseline=openspec/changes/archive/2026-12-12-compare-multi-file-change-impact/baseline.json
fixture=$(mktemp -d)
python3 -B - "$baseline" "$fixture" <<'PYTHON'
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

baseline = json.loads(Path(sys.argv[1]).read_text())
fixture = Path(sys.argv[2]).resolve()
base = fixture / "base"
base.mkdir()

def git(*args):
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", "-C", base, "-c", "core.hooksPath=/dev/null", *args],
                   check=True, env=env)

def write(root, sources):
    for path, source in sources.items():
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(source.encode("utf-8"))

def verify(root, hashes):
    for path, digest in hashes.items():
        assert hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, path

git("init", "--quiet")
write(base, baseline["base_sources"])
verify(base, baseline["base_sha256"])
git("add", "--", *baseline["base_sources"])
git("-c", "user.name=Astrograph Fixture", "-c", "user.email=fixture@example.invalid",
    "-c", "commit.gpgSign=false", "commit", "--quiet", "-m", "Pin impact sources")
for name, variant in baseline["cases"].items():
    checkout = fixture / name
    git("worktree", "add", "--quiet", "--detach", checkout, "HEAD")
    write(checkout, variant["working_changes"])
    verify(checkout, variant["sha256"])
PYTHON
```

Run `compare-change-impact --root "$fixture/removed_route"` and MCP
`compare_change_impact` with that root. Repeat for `two_changed_files` and
`replaced_tax_function`. Compare the versioned callers, call-site paths and
lines with the labels in the respective baseline cases. The response's
`before_revision` must match the reconstructed checkout's HEAD.
