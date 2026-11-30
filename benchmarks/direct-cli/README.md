# Shell agent retrieval

## First-hand acceptance journey

From the repository root, build the release binary with `cargo build --release`
if it is not already available. A shell-capable reviewer can answer this question
using the commands below: what literal does `renderColor` return, and where is
its definition? Run the commands directly; no stored receipt is needed.

```sh
target/release/astrograph search --help --root benchmarks/direct-cli/fixture
target/release/astrograph search renderColor --root benchmarks/direct-cli/fixture --limit 10
target/release/astrograph occurrences view.ts renderColor --root benchmarks/direct-cli/fixture --limit 10
target/release/astrograph follow-import view.ts renderColor --root benchmarks/direct-cli/fixture
target/release/astrograph follow-import view.ts missingName --root benchmarks/direct-cli/fixture
shasum -a 256 target/release/astrograph
```

Help lists the direct operations. Search and occurrences identify the alias in
`view.ts`; follow-import resolves it to `palette.ts`, inclusive line 1, whose
excerpt returns `"saffron-73"` (destination bytes 7–54). The negative case
exits 0 with `status` `unresolved` and reason `import not uniquely found`.
The command must precede `--root`. The digest of the binary used in the
recorded run was
`81861ad75236686ee591fac1d2c3a75373f5beecc1591781609a82ba3790adbf`;
compare it with the last command's output to identify that binary. A different
build may have a different digest, and a match alone does not authenticate its
provenance.

## Recorded directed run

A read-only Codex CLI session received the executable path and a directed
question about the two original TypeScript files in [fixture](fixture/).
It used built-in help, search, scoped occurrences and import resolution.
Its answer cited `palette.ts` line 1 and the literal `"saffron-73"`. The
[receipt](agent.json) records every completed shell command and its output.
The [Codex JSONL events](codex-events.jsonl) retain the turn, including command
starts, exits, output and the final answer; the initial thread identifier was
omitted. The executable was linked as `./astrograph` in the temporary checkout.
The base binary rejected the same search command with exit 2 and empty stdout.
The recorded release binary SHA-256 matches `target/release/astrograph` at the
candidate revision.

Run `python3 -B benchmarks/direct-cli/verify.py` to compare the receipt with
the retained completed command and final-message events. This checks internal
consistency, not the authenticity of the client or binary provenance.

To replay, build the release binary and copy the two fixture files into an
empty directory. From that directory, run Codex with the following arguments
and the prompt from the receipt. First link the release binary as `./astrograph` in the fixture directory.

```sh
codex exec --ignore-user-config --ephemeral --skip-git-repo-check -s read-only \
  --disable apps --disable plugins --disable hooks --disable multi_agent \
  -c project_doc_max_bytes=0 --json 'PROMPT'
```

The base required the persistent server for retrieval; the candidate completed
the three operations directly and returned the requested literal and location.
This single directed run still required the prompt to name all three actions.
It does not measure unprompted adoption, reliability across clients, or cost;
the separately scheduled comparison covers adoption and costs.
