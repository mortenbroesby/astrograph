## Context

The edit-chain pilot established three changes and a line-only control for uniquely named top-level functions in one JavaScript file. Current verified call paths and outgoing call evidence reproduce the relevant links through the shipped Rust parser in each checkout. This change makes the comparison directly available to agents.

## Decisions

Use the active checkout as the only repository. Resolve committed HEAD to a local immutable commit, check the literal tracked path is a regular blob, and read it under the existing source-size bound. Read current bytes through the established source guard. Reject ambiguous source, invalid input and unsupported scope explicitly. Keep the identity of the committed version and of the current file with the evidence.

Reuse the existing checked single-file analysis for both source snapshots. Compare verified reachable edges for one unique entry and the supported direct, top-level expression or return calls. Key stable edges by caller, supported call role and verified target. Pair competing targets as a redirect only for one unambiguous top-level return position. Preserve existing call hierarchy and call-path operations.

Recheck the live snapshot before publishing. Under an analysis or wire bound, disclose incompleteness and preserve exact whole rows with versioned coordinates.

## Verification

Run the frozen edit-chain original, edited and shifted sources. Check the three independently labelled changes, exact evidence on both versions, exclusion of the unrelated and shadowed calls, and zero differences for a line-only edit. Exercise an unchanged linked checkout, absent or invalid source and ambiguous sites. Keep verified imports and cross-file calls visible through the existing routes while this edit comparison uses the pilot's single-file scope.
