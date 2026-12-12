## Context

`prepare-index --root` already verifies bounded declaration writes. The
private SQLite store keys declarations by source and parser identity, so
identical content can be reused across worktrees. CLI and MCP both require a
selected local root and recheck live source before returning evidence.

## Decisions

- Record a checkout only through explicit preparation. Use the existing
  private cache directory and report inventory persistence separately from
  verified declaration writes. Discovery considers only recorded roots.
- Use canonical root identity that distinguishes linked worktrees and roots
  with the same basename. An alias of the same root must not create another
  entry. A missing or replaced directory must not look ready to open.
- Return a stable ordering with a documented record and response limit.
  Preserve exact paths as selection inputs and mark omitted or unavailable
  items explicitly. The CLI provides discovery. Existing `--root` selects
  the checkout for each CLI command or fresh MCP process.
- Keep shared cache record keys, live source revalidation, private storage
  checks and scan-only behavior. Registration is inventory metadata.
  Ordinary explicit root selection continues to work independently.

## Verification

Prepare two linked worktrees that share one Git common directory and have
identical basenames. Restart before listing. On one side edit a same-path
declaration; verify exact source, coordinates and sibling isolation through
fresh CLI and MCP. Repeat with an alias path, disabled storage, unavailable
storage, replaced root and bounded results. Replay the existing native
stdio and fixed discovery-budget controls unchanged. Verify the merged
installed build and record the scoped outcome in #174 and #458.
