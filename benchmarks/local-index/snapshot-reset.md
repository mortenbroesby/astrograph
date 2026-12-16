# Can an impact writer outlive a checkout reset?

**Keep generation checks on every request. Reject a last-minute check alone and holding the global inventory transaction through file publication.** A separate checkout lock let unrelated resets proceed on this host. That approach requires cooperation by every writer and reset client.

These are private Rust release experiments at `3cc15c6a`. The [existing registration path](../../src/repository_inventory.rs) already checks generation and checkout identity in a transaction. The experiment concerns [relationship snapshots](coordination.md#what-if-agents-pay-to-build-and-retire-snapshots) stored outside that transaction. Astrograph does not ship these snapshot files or locks.

## Separate visibility from publication

Use the [Frontend Lab impact question](coordination.md#workload-and-accounting) and three linked checkouts. Prepare each root with the ordinary CLI in a common temporary cache. Give each MCP process its own home. Compare each surviving reply byte for byte with an ordinary control on that checkout and reopen reported excerpts and lines. Use the actual inventory and reset sequence. Keep one snapshot version per generation in a trusted temporary directory. Capture identity and generation before each request. Clear the session table if the scope changes or cannot be read. Generation zero shares syntax by content. Later generations use the inventory's checkout-specific namespace.

Stop a publisher after its answer has been flushed and its temporary file synced. In separate histories, stop it immediately before rename, after any final validation. Confirm the process stopped, invoke `reset-index`, then resume the writer or kill it. Look for an old ready file **before** any recovery query. Count a late publication even when the new generation cannot read that file.

| Publication rule | Stop after sync | Stop before rename |
| --- | --- | --- |
| A. Use only the captured namespace | Reset succeeded. Old file published. | Reset succeeded. Old file published. |
| B. Recheck identity and generation | Reset succeeded. No old file. | Reset succeeded. Old file published. |
| C. Check under an immediate SQLite inventory transaction through rename | Reset succeeded. No old file. | Both the target and a sibling reset returned unavailable. Writer published before successful retries. |
| D. Coordinate on the checkout directory | Reset succeeded. No old file. | Target reset returned unavailable. Sibling reset succeeded. Writer published before successful target retry. |

The ordinary reset CLI participated in A–C. In D the experimental reset took a nonblocking exclusive advisory lock on an open checkout directory before accessing the inventory. The writer took the corresponding shared lock for the final check and rename. **Using the ordinary CLI against the stopped D writer reproduced late publication.** It did not honor the experimental lock.

In each late publication from generation zero, a third checkout could reuse all 327 records. The reset checkout reused zero on its first new request. Both returned current answers. Separating the key space protected the reset reader but did not cancel the old publication.

## What happens after interruption?

- Killing a C or D publisher while stopped before rename left no ready file. Retrying reset succeeded. With the writer stopped after sync, both rules also rejected a generation-one write after reset advanced the checkout to generation two.
- Reverse the order in D. Stop reset after taking the checkout lock and before opening the inventory. A writer still answered and skipped publication. The sibling reset succeeded. Both resuming reset and killing it then retrying advanced the target generation.
- After each of the eight A–C histories and seven D histories, issue one fresh request per root, then restart three or six agents together. Every client in those groups reused 327 records. These are recovery controls after refill. They do not measure simultaneous cold-start fairness.
- In continuing sessions under C and D, a warm request hit 327 records, the first after reset hit zero and the next hit 327. Holding an exclusive inventory transaction forced live fallback with zero hits. Access recovered after release. Redirecting the relative import at equal length with the original modification time gave 326 hits and the changed answer. The sibling and revert gave 327 hits and the original answer.
- Replace the checkout directory while the writer is stopped. Both C and D declined publication after the early stop. C still published when replacement followed validation. D checked identity again after the second pause and declined. Reset on the replacement reported stale in both builds. A directory lock does not prevent filesystem rename. Replacement after the last check remains possible.

## Do resets leave obsolete files behind?

Keep the generation-zero snapshot for siblings. Reset one checkout eight times in a continuing session, answering the same question after every reset. Each first answer after reset must compute from current source. Close, query a sibling, then restart groups of three and six agents.

| Storage rule | Ready snapshots after eight resets | Serialized bytes | Allocated file bytes including metadata |
| --- | ---: | ---: | ---: |
| D with a separate directory per generation | 9 | 1,780,506 | 1,880,064 |
| D with two reusable slots per checkout identity plus the shared base | 3 | 593,502 | 634,880 |

These are file samples after responses in the relationship store only. They exclude directory overhead and inventory storage. All eight first requests had zero hits, the sibling stayed warm and both groups reused every record. Disabled caching created no relationship files. A separate lock held on the root prevented publication but still left temporary data until the next writer.

In the second build, choose the private slot by sequence parity. Require the exact generation tag before reuse. Hold a shared directory lock for the lease lifetime. Replacing the contents requires exclusive slot access, a shared checkout lock and a fresh scope check. Remove the tag before clearing known files, write the new tag last and check it again after acquiring a shared lock.

1. Pin generation one twice. Prepare generation two in the other slot and advance to three. Stop one reader and query generation three. Kill that reader and repeat. Both requests answered live without replacing the protected tag. Once the other reader closed, a new process refilled and a subsequent process hit all 327 records.
2. Advance to four. Stop the process after clearing the slot and before installing its new tag. A second process answered without publishing. A sibling still hit 327 records. Kill the stopped process. The next fresh process refilled and the following one reused all 327 records. Three and six simultaneous clients stayed warm.
3. In a separate history, leave the generation-three client open when the last generation-one reader exits. The next two calls each hit all 327 records in process memory but never retried publication. A restarted client had to reconstruct every record.

A final private build retried missing slot acquisition once per delivered scan, after flushing the reply. Repeat step 3. No publication occurred while the old reader held the slot. The next request after release reused all 327 records from memory and published 197,834 bytes. Both subsequent fresh clients hit every record. Repeating the pin and interrupted replacement controls preserved the same outcomes.

## Decision and limits

Keep checkout-scoped coordination, tagged slots and a bounded retry for further testing. Reject a directory per reset generation. Do not enable these prototypes. The writer coordinates only new snapshot renames. Demand updates, pressure work and staging can still occur outside the checkout lock. Two slots bound generations for one checkout identity, leaving total growth across replaced or removed roots unresolved. Directory locking was exercised on one Intel Mac in cooperative processes. Neither other filesystems nor power loss, secure storage, starvation, physical cleanup across all stores or the cost of the new locks were qualified.

Across the four builds, all 266 captured impact replies matched the controls, including three edited answers. One process per interrupted slot replacement was intentionally killed before answering. This is a correctness experiment for one partial JS/TS question. It leaves the .NET, held-out and measured-benefit requirements open.

| Private evidence | SHA-256 |
| --- | --- |
| Ordinary release | `74b551f09eb5c81ea6a12ce561f86e8a8dc0d473f985aa33fcb23ad10e1c0105` |
| Manifest of four experimental binaries | `89426021113f9145a32dfffa11830d8ac3f108570d7587b67cf70f1b00e6d701` |
| Manifest of eleven raw histories | `9ac9765365bf58606de2ab277de2cc7ffe02b46713c096e340899d16d2869470` |
