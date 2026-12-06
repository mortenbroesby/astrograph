# Tasks

## 1. Freeze production behavior

- [ ] 1.1 Complete the shared extraction prerequisite and replay its frozen fixture on the merged base through CLI and MCP. Add independently labelled cases for each currently supported filename mode and each tool's inclusions, exclusions and parse failure behavior.

## 2. Establish registered extraction

- [ ] 2.1 Implement registration and grammar and query validation. Exercise an additional test-only grammar through the production extraction boundary. Assert exact name, kind, ownership and span without editing the engine or adapters, and prove that an invalid query fails verification.
- [ ] 2.2 Route current JS, JSX, TS, TSX and Python declarations through registered rules and keep each consumer's existing projection. Verify frozen results, unsupported routes, negative controls and unresolved coverage through both public adapters. Confirm production declaration extraction has no Oxc fallback.
- [ ] 2.3 Preserve source identity and invalidate obsolete declaration metadata where needed. Verify warm, cold and scan-only results, restart from older persisted data if affected, and same-size edits in one of two linked checkouts.

## 3. Qualify cutover

- [ ] 3.1 Run the existing semantic navigation tests, release target builds and repository Rust checks on the submitted revision. Link independently reviewed evidence for CLI and MCP parity and confirm the merged revision.

## Workflow follow-up

- Archive after confirming the implementation merge. Track full Oxc retirement in its subsequent milestone.
