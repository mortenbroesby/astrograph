# Shell agent retrieval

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
