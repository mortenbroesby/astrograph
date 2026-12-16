## Context

On 2026-12-16 an offline installation of `82c843a179eb9bc3835fc0bd3071ae5cbb51a93f`
reproduced both gaps. Intel macOS binary SHA-256
`5ce2e1071d70bd82acb121973a95ebb655af7dbe6ad29750b56762310030c126`.

- [R2 swap and copy](../../../../comparisons/jcodemunch/identity.md#reproduce-the-hard-case).
  Both search modes returned unowned hits at 37 and 112 after the swap.
  The old handle refused. Joining the outline by path and exact span
  recovered Envelope only at 112. With two unchanged copies both paths
  qualified at 37. After stale refusal, selection recovery took search,
  outline and read. Direct declarations took search and outline.
- [R7 framework replay](../../../../comparisons/jcodemunch/ranking.md#recover-a-missing-passage).
  In each [pinned checkout](../../../../benchmarks/jcodemunch-matched/README.md)
  search for `middleware` in lexical mode with limit five. No returned hit
  contained any [accepted action](../../../../benchmarks/jcodemunch-matched/anchors.json)
  for that question. Express rank four ended at 480 and Gin rank one at 312.
  Reading the following six lines recovered 483 and 313 respectively.

## Goals / Non-Goals

Verify the developer can distinguish a usable citation from a misleading
one and recover through existing operations. Keep separate results for
each journey. This work measures neither agent success nor a ranking gain.

## Decisions

Use the existing stdio client and worktree runner. Keep one public test
per journey in a small module. Use independent source bytes for grading.
Exercise a same-body decoy and two paths. Move an action across a passage
boundary without changing the query. A correct direct answer also passes.
Keep the framework checkouts private and use original CI examples.

## Risks / Trade-offs

Freezing a miss could prevent a future improvement. Check exact evidence
and recovery, with explicit negative substitutions even when the first
answer improves. Removing these tests leaves production unchanged.

## Replay inputs and grading

Use the installed binary as `$install/bin/astrograph serve --root CHECKOUT`
with a private cache and one fresh stdio session per clean LF checkout.
Use the Express and Gin Git commits in the matched benchmark README.
Send `search_code` with `{"mode":"lexical","query":"middleware","limit":5}`.
Check each excerpt against the exact file slice. Derive first and last
lines independently by counting LF before the first and final included byte.
For each repository use the second question in anchors.json. Require the
matching path and byte coverage from the start of an accepted action line
through its last non-newline byte. A claimed line range alone earns no credit.
Accept any direct hit that qualifies. Otherwise call `read_source` on each
returned path in rank order for lines end + 1 through end + 6 until one
qualifies. Record rank and recovery separately. Use the named public test
for the original Parcel inputs and owner checks. No external service or
ignored test generator is needed.
