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

## Does ordinary preparation keep writing after reset?

**Retain the explicit preparation guard in [#829](https://github.com/mortenbroesby/astrograph/pull/829).** The shipped declaration index already refused obsolete registration. An older process could still spend time preparing the rest of the discarded generation. The fix checks the captured checkout before each nonempty batch. On observing a newer generation it stops reading sources, reports pending and remaining eligible files as unprepared and skips registration. Unavailable evidence alone does not establish a reset. Keep the final identity and generation check at registration.

Use the three linked Frontend Lab roots above. Prepare all three, reset the first, start preparing it again and watch the declaration table. After observing the first new rows, stop the process, confirm suspension and reset that checkout again. While it is still suspended, count committed rows. In separate stores resume twice and kill once. Check the count after exit before running other preparations.

| Release | Rows while stopped | Rows after resume, each run | After kill |
| --- | ---: | ---: | ---: |
| [Original control](https://github.com/mortenbroesby/astrograph/pull/827) | 344 | 656 | 344 |
| Candidate `7be9cd6c` | 344 | 344 | 344 |
| Integrated `e4385e75` | 344 | 344 | 344 |

The initial shared records account for 328 rows. Both fixed builds reported 16 writes, zero reuses, 318 unprepared files, partial coverage and unavailable registration on each resume. Reset inventory counters stayed zero. The sibling reused 328 records. Fresh preparation of the reset root wrote 328 and reused none, then the warm repeat reused 328. All 15 impact replies per build matched current controls across groups of three and six agents. A disposable mutation disabling the comparison failed the deterministic regression with 33 writes, one reuse and complete coverage.

### Ordinary cost

Compare each locked release to `7b214447` on one Intel Mac using the [original project inputs](prepared-edits.md) without edits. Use six pairs per project in AB BA BA AB AB BA order. A is the base. Give each arm a fresh private store and time cold then warm CLI preparation through exit. Positive paired median changes mean slower. Reject increases exceeding both 10% and 20 ms per cell.

| Project | Preparation | Candidate change | Integrated change |
| --- | --- | ---: | ---: |
| Frontend Lab | Cold | +3.03 ms (+0.62%) | +0.68 ms (+0.14%) |
| Frontend Lab | Warm | −0.68 ms (−0.64%) | −2.37 ms (−2.20%) |
| eShop | Cold | −13.63 ms (−2.17%) | −7.86 ms (−1.20%) |
| eShop | Warm | +3.84 ms (+2.32%) | −3.43 ms (−2.04%) |

Registration and accounting matched in every pair. Both projects retained partial coverage with six and two unprepared paths respectively. The integrated tree and rebuilt release matched the reviewed candidate. The benefit is avoiding obsolete work. These small timing differences do not establish an ordinary preparation speedup. A reset can overlap an admitted group and an unreadable inventory can delay detection. Background writes, earlier committed records and automatic cleanup remain separate.

| Artifact | SHA-256 |
| --- | --- |
| Base release | `74b551f09eb5c81ea6a12ce561f86e8a8dc0d473f985aa33fcb23ad10e1c0105` |
| Candidate and integrated release | `e9ed885e0f6e9e96d720b90f4314faa900da5fab40f66f31bb975211896240a6` |
| Integrated reset histories | `a658659f96f79927949a15e60cca8d87d9b30e8e0f33b833353e3b3f7193b9e1` |
| Integrated preparation pairs | `dd4baaacffd5e8a7fe4d91486f0839f09979fc4d81dfacb28969444518654b75` |

## Does background refill stop after reset?

**Retain the worker checks** from [#832](https://github.com/mortenbroesby/astrograph/pull/832). The merged tree at `cafd3294` matched `02d85950` and the rebuilt locked releases were byte-identical. Both workers check the captured checkout generation before opening writable storage and every 16 entries. Declaration groups also check before publication. A group already admitted can finish. Earlier rows remain on disk.

### Interrupted refill

Prepare three linked Frontend Lab roots in a private store. For lexical trials warm the shared store first. Reset the first checkout, request `slideDelta` through MCP, then suspend the server after delivery and observable writes. Confirm suspension before resetting that checkout again or resetting a sibling. Count rows while stopped and again after resume and shutdown. Require at most 16 additional rows for each readable target reset and continued refill for the sibling control.

| Release | Added declaration rows | Added lexical rows | Sibling reset, declaration / lexical | Locked lexical counts | Exact replies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Base `9148d7f4` | 318, 318 | 329, 306 | 318 / 332 | 2 | 86 |
| Candidate | 0, 0 | 11, 10 | 318 / 329 | 1 | 82 |
| Integrated | 0, 0 | 11, 5 | 318 / 326 | 3 | 90 |

Each history checks the interrupted reply, a sibling, a fresh restart and a warm repeat against current source spans and an ordinary release response. Only readable counts contribute to the bound and receive additional waves of three and six agents. Reset inventory counters stayed clear. A disposable build disabling the guard wrote an obsolete row before the first group and failed the regression.

On two additional candidate runs, holding a declaration reader through journal creation and resetting before release left the count at 344 through shutdown. Fresh searches reached 678. When an exclusive inventory lock hid the reset, both declaration trials added 318 rows each. Both candidate lexical counts were unreadable while stopped. Repeating that control on the identical integrated binary produced one more unreadable count, then 323 and 330 additional lexical rows (336 to 659 and 336 to 666). The 16-entry bound depends on readable generation evidence. A failed inventory read alone cannot establish that the work is obsolete.

### Search cost including refill

Use the [original inputs](prepared-edits.md) on one Intel Mac with `slideDelta` and `GetItemsByIds`, limit five, declarations and default lexical modes. Compare each release to the base in six pairs per row in AB BA BA AB AB BA order. Each arm starts with private empty storage, followed by a warm repeat in a fresh process. Measure from launch through first reply and through exit. All 96 replies per series matched with current excerpts. Editing search.rs rotates the lexical fingerprint. These trials exclude migration of an existing cache.

Paired median changes below show milliseconds and percentages. Positive is slower. Reject a cell when both 20 ms and 10% are exceeded.

| Project | Mode | Cache | Candidate reply | Candidate exit | Integrated reply | Integrated exit |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Frontend Lab | declarations | cold | +2.62 (+0.85%) | -8.15 (-1.06%) | +5.22 (+1.71%) | +25.23 (+3.63%) |
| Frontend Lab | declarations | warm | -1.32 (-1.28%) | -2.43 (-2.25%) | +0.51 (+0.51%) | +0.51 (+0.51%) |
| Frontend Lab | lexical | cold | +0.63 (+0.81%) | -23.68 (-3.05%) | -4.60 (-5.49%) | +4.59 (+0.61%) |
| Frontend Lab | lexical | warm | -2.15 (-2.11%) | -1.85 (-1.79%) | +0.00 (+0.00%) | +0.14 (+0.15%) |
| eShop | declarations | cold | -0.14 (-0.04%) | +3.78 (+0.46%) | -0.59 (-0.15%) | +1.23 (+0.15%) |
| eShop | declarations | warm | +0.90 (+0.63%) | +0.91 (+0.64%) | +0.38 (+0.27%) | -0.33 (-0.23%) |
| eShop | lexical | cold | +3.85 (+3.23%) | +106.60 (+8.93%) | -0.88 (-0.70%) | -36.61 (-3.09%) |
| eShop | lexical | warm | -3.42 (-2.14%) | -3.29 (-2.04%) | +0.22 (+0.15%) | -0.04 (-0.03%) |

All cells passed. The cold eShop lexical exit increase did not recur on the same rebuilt binary. These measurements support reducing obsolete writes, with no reliable ordinary speedup. They leave automatic reclamation, writer fairness and broader shared storage open.

| Artifact | SHA-256 |
| --- | --- |
| Base release | `e9ed885e0f6e9e96d720b90f4314faa900da5fab40f66f31bb975211896240a6` |
| Candidate and integrated release | `ea089f2d164db06098193b863ef31a0502f36810743d71ddb86749d7850ee9dd` |
| Integrated reset histories | `d2bbbd8c3fe73045607678de250b35324239b1ba6469d447d696b7bfd795e99a` |
| Integrated search pairs | `31bfe484ced81e1bd0e2e60e5a62b458b4f028105d54d01073bffc4b986e573f` |
