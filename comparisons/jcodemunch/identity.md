# Area 2 · Symbol identity and relocation

**Can I still cite the method I selected before editing?** On Astrograph,
reopen the handle. If it is stale, discover again and verify the owner.
Keep this refusal. The gap to fix is the extra work needed to distinguish
two TypeScript methods whose bodies are identical.

[Measured attempts](identity-attempts.md) · [Actionable backlog](../../engineering/backlog/174.md#retrieval-roadmap) · [Selected source](capabilities.md#c16)

## Reproduce the hard case

Use the [original Parcel files](../../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md)
with UTF-8 and CRLF. Ask for the TypeScript method
`Envelope.MeasureParcel`. Save the selection at lines 3–5, bytes [37,87).
In Parcel.ts change the first class name from Envelope to Impostor,
the second from Crate to Envelope, and the second literal from gul to blå.
The two method bodies now match byte for byte.

| What you might trust | What the edited file actually says |
| --- | --- |
| The old path, method name, range and body all match | Lines 3–5 now belong to Impostor. Citing them is wrong. |
| A search for the exact method name returns both | The new Envelope method is at lines 8–10, bytes [112,162). |

**Recovery today.** In an Astrograph MCP session, call `read_selected`
on the saved handle. On `stale`, use `search_code` in selections mode.
For each candidate TypeScript path without an owner, call `outline_file`.
Join the method by path, start byte and exclusive end byte. Require the
requested owner, then read the new handle. Retry discovery if the file
changed. For short excerpts in a stable checkout, declarations mode already
includes the text and saves the last call. If two files both qualify, show
both and ask which path the developer means.

## What failed and where

**Protection worked.** The [selection store](../../src/selection.rs) checks
the current file against the selected snapshot. Astrograph refused all 14
changed or deleted originals and still read both unchanged originals after
copying. We found no silent rebind in Astrograph.

**The two-call prediction failed.** Search plus selected read could not
establish the TypeScript owner from the returned method alone in the swap.
The [JavaScript strategy](../../src/declarations/registered/javascript.rs)
deliberately sets `exact_owner` to false. The [checked projection](../../src/declarations/projection.rs)
therefore omits the parent from exact declarations while retaining it for
outlines. The [response builder](../../src/response.rs) only emits the
parent when supplied. This is a workflow limitation in the current contract.
It is reproducible with a fresh process and does not require stale storage.

**A fresh query can still read an old index.** jCodeMunch 1.108.542
returned the indexed original for the 14 changed or deleted targets.
It flagged an edit or unknown freshness in these cases. Its content check
did not establish worktree identity. After explicit incremental indexing,
the original ID found the updated location after a line shift or class
swap, remained valid after a copy, and supplied no body in the other cases.
In both swaps the saved ID now returned the second declaration. It had
acquired the original qualified name. That is correct for a new lookup
and unsafe as evidence that the first declaration survived. The attempt
table grades this saved-reference case as rebound. A session handle and
an indexed ID have different lifetimes.

## Results by action

Both repetitions produced the same outcomes. Counts below start with
rediscovery and exclude the one saved-reference probe. The prepared
comparator column starts after explicit indexing. The direct Astrograph
column is a separate follow-up using declarations and outlines.

| Case | Astrograph selections | Astrograph direct | jCodeMunch after indexing |
| --- | ---: | ---: | ---: |
| Move, rename, line shift or class swap | 3 | 2 | 2 |
| Copy, return both | 5 | 3 | 3 |
| Delete, exclude the old result | 1 | 1 | 1 |
| Move with a decoy, including reserved variant | 4 | 3 | 2 |

- **Immediate recovery.** Astrograph returned the independently expected
  set in 16/16 histories with the outline step. jCodeMunch returned 0/16
  complete sets before refresh. Even in the copy case the original was
  correct but the copy was missing. The reserved move also passed twice
  in Astrograph and failed twice before comparator refresh. This is an
  advantage for this immediate route only.
- **Recovery with preparation.** Both returned the required set in 16/16
  after explicit preparation. From the saved probe through the first correct
  set Astrograph required 2–6 actions and jCodeMunch 5–7. In the swap the
  totals were four calls and 2,347 bytes versus six calls and 5,772 bytes.
  A user who refreshes first need not incur the failed attempt.
- **Decision.** Preserve stale refusal. Prioritize a bounded owner hint
  for verified methods, subject to compatibility and budget tests.
  Avoid guessing continuity from matching bodies. This study did not test
  autonomous rename inference, concurrent edits between calls or general
  ranking quality.

## Repeat the investigation

Use [Area 1's installed versions, isolated settings, tools and binary digest](indexing.md#repeat-the-check).
The product tree was unchanged through [#776](https://github.com/mortenbroesby/astrograph/pull/776).
Use the [published retrieval interface](https://github.com/jgravelle/jcodemunch-mcp/blob/5e98247f584d8dde9b2225f9ed1c5ae7f76d0b69/USER_GUIDE.md#L700).
For each row start with a fresh checkout, caches and servers. Prepare,
discover and read the original. Apply just that edit without committing.
Keep other files unchanged. Byte ends are exclusive. Each method spans three
lines. The prefix is `// ø` followed by CRLF, seven bytes.

| Case | Edit to Parcel.ts | Expected Envelope path, first line and bytes |
| --- | --- | --- |
| move | Rename file | Moved.ts · 3 · [37,87) |
| rename | Rename only the first method to MeasurePacket and supply that query | Parcel.ts · 3 · [37,87) |
| copy | Duplicate the entire file | Copy.ts and Parcel.ts · 3 · [37,87) each |
| delete | Remove file | No TypeScript target, C# namesakes remain |
| decoy | Copy original to Moved.ts with one prefix, replace Envelope in the original with Impostor | Moved.ts · 4 · [44,94) |
| shift | Prepend one prefix | Parcel.ts · 4 · [44,94) |
| swap | Apply the three substitutions above | Parcel.ts · 8 · [112,162) |
| held | After other cases, copy original to Away.ts with two prefixes and replace Envelope in the original with Dispatch | Away.ts · 5 · [51,101) |

Run twice in reverse product order. Read the original reference, then
rediscover with limit ten. Filter to TypeScript. Match Envelope using the
outline join or the indexed qualified name. Read every qualifying result.
Repeat discovery after explicit incremental preparation, then separately
retry the old reference. Require exact path, owner, inclusive lines and
UTF-8 body, plus offsets where returned. Check deletion only against this
bounded fixture. Charge failures through the first complete result. Stop
at ten actions, 256 KiB complete replies or 90 seconds per recovery.
Keep setup and later diagnostic calls separate. Repeat the direct route
in a new Astrograph session on the edited fixture. Its comparison covers
reply bytes and calls only. No timing or agent-cost advantage is inferred.

Independent replay checked all 16 paired histories and 16 direct runs.
It rejected 400 deliberately incorrect observations, including wrong
owners, shifted coordinates and synthetic wrong-root substitutions.
The linked-checkout experiment is in Area 1. This series used a single
checkout per run. A separate swap setup pilot is excluded.
