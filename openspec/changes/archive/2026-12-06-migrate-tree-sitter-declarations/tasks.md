# Tasks

## 1. Freeze production behavior

- [x] 1.1 Complete the shared extraction prerequisite and replay its frozen fixture on the merged base through CLI and MCP. Add independently labelled cases for each currently supported filename mode and each tool's inclusions, exclusions and parse failure behavior.

## 2. Establish registered extraction

- [x] 2.1 Implement registration and grammar and query validation. Exercise an additional test-only grammar through the production extraction boundary. Assert exact name, kind, ownership and span without editing the engine or adapters, and prove that an invalid query fails verification.
- [x] 2.2 Route current JS, JSX, TS, TSX and Python declarations through registered rules and keep each consumer's existing projection. Verify frozen results, unsupported routes, negative controls and unresolved coverage through both public adapters. Confirm production declaration extraction has no Oxc fallback.
- [x] 2.3 Preserve source identity and invalidate obsolete declaration metadata where needed. Verify warm, cold and scan-only results, restart from older persisted data if affected, and same-size edits in one of two linked checkouts.

## 3. Qualify cutover

- [x] 3.1 Run the existing semantic navigation tests, release target builds and repository Rust checks on the submitted revision. Link independently reviewed evidence for CLI and MCP parity and confirm the merged revision.

## Verification

The shared extractor and registered grammar cutover merged in [#542](https://github.com/mortenbroesby/astrograph/pull/542) and [#543](https://github.com/mortenbroesby/astrograph/pull/543). The exact-head [Linux and native macOS checks](https://github.com/mortenbroesby/astrograph/actions/runs/47699684208) cover registration, incompatible queries, linked checkouts, frozen public projections, cache upgrades and shifted coordinates. On merged main `ced9b889`, the product sources matched the reviewed build and all 31 frozen stdio observations passed. [Invalid update targets](https://github.com/mortenbroesby/astrograph/issues/548) were found during final review.

[Oxc replacement evidence](https://github.com/mortenbroesby/astrograph/blob/d352fea4/benchmarks/declaration-trial/oxc-retention.md) records the remaining lexical, import and semantic consumers and their qualification cases.

The update-target comparison also identified a grammar recovery gap for standalone postfix updates of contextual `yield` in script mode. The eight reproductions and expected predecessor results are tracked in [#550](https://github.com/mortenbroesby/astrograph/issues/550).
