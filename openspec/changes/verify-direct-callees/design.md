## Context

The existing analysis builds direct named-call edges using Oxc symbol identities, immutable aliases and relative named imports. Incoming lookup verifies the target against a unique current function. The outgoing view starts from a verified caller declaration and links only the calls owned by that function. Both endpoint identities must be checked before publishing source bytes.

## Goals / Non-Goals

- Verify supported depth-one direct calls from a selected function and expose exact current source for each relationship.
- Show unresolved or unsupported calls from that function without claiming inferred destinations as verified.
- Preserve incoming calls, bounded analysis and worktree isolation. Deeper traversal, dynamic dispatch and additional languages remain separate work.

## Decisions

- Use the existing hierarchy request to add an outgoing direction. Resolve the selection from the active checkout and keep only edges owned by its declaration span. Exclude calls owned by nested functions and mark potentially relevant unsupported calls explicitly.
- Reuse the current source, alias and named-import validation. Verify each target against a unique declaration. Apply existing scan and output bounds and recheck source evidence before publication.
- Use the installed launcher to run one exact declaration lookup followed by the outgoing view, then repeat after retargeting a local import.

## Risks / Trade-offs

- Same-spelled nested bindings can look correct in a text search. Pin source identity and require a retargeted destination to change independently of the unedited checkout.
- Dispatch through object members or runtime values exceeds the supported analysis. Preserve explicit uncertainty and keep its evidence bounded rather than guessing a destination.
