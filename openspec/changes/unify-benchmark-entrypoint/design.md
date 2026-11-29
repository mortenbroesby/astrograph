## Context

The migrated suites already implement their own domain-specific evidence checks. The historical regrader takes no arguments. The grounded comparator accepts raw native-pilot baseline/candidate bundles, fresh_native_replay takes sanitized session records and paired_resources selects read-only replay with --replay. These record formats are not interchangeable. Native trial execution and private visible-token capture may invoke a real provider.

## Decisions

Keep the operation catalogue close to the entrypoint. Each entry identifies the suite or available task IDs, compatible operation(s), inputs, output record kind, execution environment and whether a real client may launch. `list` and help must work offline with no provider, tokenization or profiling dependencies. Reuse trusted repository modules or subprocess argument vectors. Preserve current working-directory semantics for user-supplied paths, including paths with spaces. Keep public entrypoints usable from outside the repository. Forward output and exit status faithfully. Reject unknown operations and extra arguments to zero-argument runners before launch.

Use the same public entrypoint for a deterministic baseline replay, a fresh native client run or replay, a historical baseline/candidate comparison and a paired binary run or replay. Do not translate a missing measurement into zero or relabel historical records as fresh. Reports are the versioned outputs of their owning runners; a new cross-suite schema or subprocess manager is unnecessary here.

## Verification and extension

Run the already-pinned historical data directly and via the shared entrypoint twice. Reproduce a wrong-citation rejection and an incomplete comparison. Exercise native argument routing with a controlled client stub and replay a real committed sanitized native record. Verify process return codes and separate stdout/stderr. A reviewer runs the documented journeys and confirms listing, help and offline replay never invoke a provider. Document the smallest example of registering a new suite without modifying a frozen scorer.
