# Shell agent retrieval

A read-only Codex CLI session received the executable path and a directed
question about the two original TypeScript files in [fixture](fixture/).
It used built-in help, search, scoped occurrences and import resolution.
Its answer cited `palette.ts` line 1 and the literal `"saffron-73"`. The
[receipt](agent.json) records every completed shell command and its output.
The absolute executable path is represented as `astrograph`. The base binary
rejected the same search command with exit 2 and empty stdout.

To replay, build the release binary and copy the two fixture files into an
empty directory. From that directory, run Codex with the following arguments
and the prompt from the receipt, substituting the absolute binary path.

```sh
codex exec --ignore-user-config --ephemeral --skip-git-repo-check -s read-only \
  --disable apps --disable plugins --disable hooks --disable multi_agent \
  -c project_doc_max_bytes=0 --json 'PROMPT'
```

This exercise verifies direct shell use with an explicit instruction. The
separately scheduled comparison covers unprompted adoption and costs.
