## Context

The same-file comparator pins one Git revision and compares a bounded live snapshot of the entry file. Direct caller navigation already verifies supported relative import bindings against live source. Applying the live resolver to the committed entry would risk publishing present-day destination bytes as historical evidence.

## Goals / Non-Goals

Support one direct named import relationship at the selected entry while retaining existing same-file behavior. Keep the existing public arguments. Out-of-scope forms include package exports and re-export chains, propagation beyond the external destination, and a repository-wide snapshot diff.

## Decisions

- Pin the commit once. Resolve committed caller and destination source against that commit using regular Git blobs. Resolve the live side against the active checkout using the existing source checks and recheck all files that support any returned relationship. Each side uses its own path eligibility, candidate existence and applicable configuration. Start with explicit supported file paths and report incomplete coverage when the comparison cannot establish equivalent eligibility within either snapshot.
- Reuse the current supported syntactic binding and named-export checks and the comparison's pairing logic. Identify an external destination by file and declaration. Compare identities independently of line shifts and include each version's exact call site and declaration evidence.
- Bound resolution to the selected relationship and control response serialization using the existing budget. Missing, invalid or ambiguous evidence on either side keeps the relationship unresolved and the coverage partial. Preserve independently verified same-file results.
- Qualify the product change with baseline and current-source reads from the same three-file fixture. When historical and live contents of a destination differ, verify each endpoint against its own source version.

## Risks / Trade-offs

- A same-name export in a second file makes matching by name an invalid oracle. The tested jCodeMunch 1.108.501 commit comparison listed the changed entry file and zero changed symbols. Two independently indexed snapshots returned both same-name AST-inferred callees in both call hierarchies. These observations only describe the pinned fixture and tool version.
- Versioned multi-file reads introduce more opportunities for a concurrent edit. Bound the observed files and keep freshness and explicit partial coverage when evidence cannot be verified.
