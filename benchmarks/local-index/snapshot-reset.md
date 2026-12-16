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

## Can two worktrees share a fixed snapshot budget?

**Protect the slot before opening its data file. Prefer reclaiming the resetting checkout's previous generation over evicting an unrelated snapshot.** Keep both choices experimental. In a private build, locking the data file after opening it let a suspended reader hold 88 KiB invisible to a directory scan. Across five further resets, simple recency also displaced a quiet sibling's reusable snapshot.

### Scope and limits

Start with the [reference handoff experiment](compact-relationships.md#can-a-second-agent-inherit-import-analysis) on `41353661`, one Intel Mac and the same two linked Frontend Lab roots. Use a private shared inventory, a trusted snapshot directory and a random key supplied by the harness. Run real `prepare-index` and `reset-index` commands in the pressure tests. Generation zero can share a snapshot. Later generations require the requesting checkout's inventory namespace. Recheck identity and generation per request. A changed scope clears the session table. Unavailable inventory forces live resolution. Reset and publication cooperate on the [checkout lock](#separate-visibility-from-publication).

Limit the entire experimental reference store to two snapshots of at most 96 KiB each, one temporary write up to 96 KiB, a one-byte last-use hint and empty lock files. Set a 320 KiB test ceiling for allocated regular files, including open unlinked data. Measure allocated blocks in 512-byte units. Exclude directory metadata, ordinary databases and their journals. This stress limit is specific to these snapshots. It is not a recommendation for total index size.

After response delivery, try the store gate once. Remove any abandoned temporary write. Touch a retained snapshot or try at most one replacement. Stage, sync, recheck scope and rename. Skip publication on contention and retry on a subsequent eligible answer. Use process-held shared locks until session exit or a scope change. Replacement needs exclusive access. File timestamps have no role in eviction or freshness.

### What gets displaced?

Fill the shared snapshot, reset the sibling and fill its private snapshot. Close both clients. Reset and refill the sibling five more times. Then return to the original checkout.

- **Last use alone.** The second sibling reset replaced the shared snapshot. The original checkout had to reconstruct all 323 records on return.
- **Prefer the obsolete generation.** Authenticate an additional 32-byte checkout identity digest for private snapshots. When the same checkout publishes a new generation, prefer its prior private slot. Keep the shared snapshot intact. Returning to the original root reused all 323 records.
- **Hold the old private generation open.** With both slots occupied, the revised policy deferred all five writes instead of displacing the shared file. Killing the holder released its pin. The next eligible search published and the following fresh client reused all 323 records.

### Count open files as well as visible files

Add 85 distinct untracked TypeScript modules on both roots. Each snapshot now contains 408 records in 86,701 bytes, occupying 88 KiB. Pause a real reader just after opening the private data file. Confirm suspension and record the open inode and allocated blocks. Reset and refill that checkout, then reset again and attempt publication with a pause after sync. Count the suspended descriptor separately only if its inode has disappeared from the directory.

| Lock placement | After first replacement attempt | During second attempt | After recovery |
| --- | ---: | ---: | ---: |
| On the data file after open | 268 KiB | 356 KiB | 180 KiB |
| On a permanent slot lock before open | 180 KiB | 180 KiB | 180 KiB |

With the late lock, two visible snapshots and a pending write accounted for 268 KiB including the hint. The reader still held the replaced file, exceeding the ceiling by 36 KiB. With the permanent lock, both replacements deferred. Terminate the interrupted processes and retry. Each build refilled automatically, then both roots reused 408 records. The deliberately interrupted reader made no completed-answer claim.

### Recovery and cost

On the permanent-lock build, stop a reader and reset the sibling eight times. The reader's snapshot retained the same inode and bytes, and resuming it reused all 323 records. Holding both slots forced live fallback for a fresh probe. Killing one holder allowed a refill. Killing the writer after sync left a pending file that the next publisher cleared. Advancing the generation instead while the writer was stopped prevented the stale rename. Changing file timestamps backwards and forwards did not trigger eviction. An exclusive inventory transaction forced live fallback. Disabled caching created no snapshot files.

The pressure, closed-session and identity controls retained 93 observations matching the ordinary `focusKey` response for each source state, including the restored-time edit. Both private roots advanced independently through five generations. Moving one linked checkout and adding a new one at its old path did not reuse the previous private generation. The largest sampled regular-file allocation in these three series was 220 KiB during staged publication.

Repeat the [two-agent restart protocol](compact-relationships.md#two-simultaneous-agents-with-one-restart-each) from an empty store. Compare public A with the permanent-lock build B in AB BA BA AB AB BA order. Include the original private single-file build C before each odd pair and after each even pair. Charge startup, publication and exit. The pressure histories above are separate from these timing trials. All 216 timed answers matched the same partial controls.

| Median elapsed | Public A | Permanent locks B | Original prototype C |
| --- | ---: | ---: | ---: |
| First round | 1,274 ms | 1,193 ms | 1,166 ms |
| Restart round | 1,258 ms | 420 ms | 449 ms |
| Six rounds | 3,780 ms | 2,746 ms | 2,780 ms |

B saved a paired median 23.03% and 857 ms against A with six wins. First-round time and peak process RSS did not regress by paired median. This passes the original restart thresholds. Against C, B saved 0.73% with three wins. There is no demonstrated speed advantage over the original prototype. The [long-lived session result](compact-relationships.md#staggered-handoff) and .NET gate remain open.

These are private, cooperating processes on one host. The last-use hint provides no time-based grace period. A stopped publisher can defer unrelated maintenance. The tests do not establish fairness, protection from uncooperative filesystem changes, a production key lifecycle or a bound on the rest of the cache. Keep automatic cleanup off pending those decisions.

| Private artifact | SHA-256 |
| --- | --- |
| Recency build | `5951145af797820054a4f06ce463cf14ec4e76d2da890b98a6e2979d41daddfc` |
| Identity preference build | `1e6475a93a180cc1f48cf2bc2988167d03f504c684df8e9a9d5c4264ac09284d` |
| Late-lock pause build | `b89f85b3661859ac992a31ad9cc551905c2b84f90be499065575542d7676052b` |
| Permanent-lock build | `2fcb1f90be65ab118b03f46a05e87caac797c1100028bdbd4217109353a08c32` |
| Late-lock race | `97095801ab38721370ba55d4e3efcd1414e8fd2c2d53881a9708bb6a833eea88` |
| Permanent-lock race | `d0540c39ba4fb95a9d713c8556a5693c9c885aa930ef75871b6cf8c0de595576` |
| Pressure and recovery | `42db2bc9599ec0ec7f3e13d41d3894cce48e7a502c4804760894bf8b5797b343` |
| Closed sessions | `f07a718a86845291bf324df38357e77cc751aa50fa399b4b4b8eea3ff9b3d444` |
| Identity changes | `423023c8cc143fb4cdb19b14e079d325b249e881b9e1b558575a1beb2edb389a` |
| Restart timing | `5303a62a6dc6c91ba4b403a141c948005dc22b27e5f57d067a7184b9c316de10` |

## What grows when a worktree resets repeatedly?

**Reusing a checkout’s storage for identical content cut settled allocation by 71% after six resets on both projects.** Keep this as a candidate for handling repeated resets. It cannot bound the store as distinct content or checkout identities accumulate. Automatic eviction remains off.

The [snapshot budget](#can-two-worktrees-share-a-fixed-snapshot-budget) excludes the existing declaration and lexical databases. Measure those separately on the public release from [#832](https://github.com/mortenbroesby/astrograph/pull/832) and a private locked Rust release based on `745071b4`. No relationship snapshots were enabled here. The public release includes the generation in the key after reset. Every reset strands another copy of unchanged records.

### Two linked checkouts

Use the [prepared-edit projects](prepared-edits.md) on one Intel Mac. Start each build and project with an empty private cache shared by two worktrees at identical HEADs. Query `slideDelta` on Frontend Lab and `GetItemsByIds` on eShop. At each step run `prepare-index`, declaration and default lexical `search_code` in the original root, then in its peer. Repeat both peer searches and list prepared roots. Use a fresh process for each operation.

Run once, then reset only the peer before each of six identical repetitions. On reset seven, first replace `return 0;` with `return 7;` in the TypeScript method or `List of ids` with `List af ids` in the C# source. Restore the modification time. Revert with the same timestamp and run again without a reset. Require identical responses and work counts between builds, a cold peer after reset, warm rereads, a warm untouched sibling and at least 50% less settled allocation after six resets on each project.

| Allocated KiB | Initial | Reset 1 | Reset 2 | Reset 6 | Edit and reset | Revert | Largest sample |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Frontend Lab public | 2,056 | 4,088 | 6,120 | 14,280 | 16,276 | 16,284 | 16,304 |
| Frontend Lab private | 2,056 | 4,104 | 4,136 | 4,136 | 4,136 | 4,136 | 4,212 |
| eShop public | 2,500 | 5,012 | 7,544 | 17,556 | 20,036 | 20,064 | 20,088 |
| eShop private | 2,524 | 5,044 | 5,088 | 5,088 | 5,088 | 5,088 | 5,160 |

Sum allocated blocks across visible cache files including inventory, locks and SQLite journals. Sample about every two milliseconds during each step. Peaks are lower bounds and exclude directory metadata and open unlinked files. Check each database with SQLite quick_check after each step.

All 108 private replies matched the public control. Check declaration paths, inclusive line ranges, byte endpoints and excerpt digests against the corresponding source bytes. Both roots remained selectable. After each reset the peer wrote 328 or 561 declaration records and scanned 334 or 625 files respectively. The immediate repeat and unchanged sibling needed no parsing or scans. Reverting required one declaration write and one lexical scan on each project.

### Who can overwrite a row?

Leave generation zero in the existing shared tables. For positive generations use a separate table per database. Key by checkout root, identity, extractor and source content. Include dialect for declarations. Require the exact requested generation in the read predicate and bind it to the payload checksum. Advance a row in place only if its stored generation is at most the writer’s generation. This still requires a cold refill after reset.

- Adding a column only to the table creation statement lost all hits when reopening public databases. Separate tables preserved shared hits and the digests of the original rows across two resets. Previously stranded keys remain on disk.
- Relabeling generation one as two without updating checksums yielded zero hits. Replaying all 1,851 older bindings directly through the guarded SQL replaced zero current rows. Removing the guard admitted all 1,851. Current reads rejected those rows and refilled them.
- Changing one generation to 99,999 blocked repair on three consecutive lookups in each project and mode. The revised build checks for a checksum inconsistent with the newly derived record at that higher generation, verifies current inventory identity and generation, then conditionally replaces only the observed generation and checksum. All four cases required one live lookup followed by two warm hits. This tests accidental damage to a single field. Checksums provide no protection against forgery.
- Pause the old background process after observing its first committed rows. Reset the same peer again and query it before resuming the process. Both lexical writers held the database write lock. In the two declaration runs a write transaction was obtainable, but only 16 old rows remained when the process resumed. No run published the new generation while stopped. All replies were current. After resumption the sibling stayed warm, the peer needed a full live pass, then its repeat was warm. The SQL replay above tests conflicting writes separately. These schedules do not establish progress while a writer is stopped.

### How much time does replacement cost?

Run six pairs per project in AB BA BA AB AB BA order with new cache directories. A is the public release and B includes conditional repair. Charge process startup and exit, preparation and first lexical lookup in the original root, preparation of the peer, two reset–prepare–lookup cycles there, then warm preparation and lookup. Reject a paired median slowdown above both 10% and 20 ms on any of the four stages or the complete sequence. Charge the peer's first preparation only to the total.

The public-store reopening check overlapped the start of the first Frontend Lab pair. Preserve every pair and repeat the entire comparison separately under the same limits.

| Series and project | Median public / private total, ms | Paired total change | Cold | Reset 1 | Reset 2 | Warm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First, Frontend Lab | 4,175 / 3,961 | -6.6% | -0.5% | -6.2% | -6.9% | -0.5% |
| First, eShop | 7,044 / 5,862 | -9.0% | -1.3% | -2.2% | -25.8% | -2.2% |
| Repeat, Frontend Lab | 3,868 / 3,694 | -5.3% | -3.5% | -5.7% | -9.0% | +1.5% |
| Repeat, eShop | 6,257 / 5,940 | -3.8% | -0.4% | -2.2% | -12.2% | -2.2% |

All 192 timed lexical replies matched and both series met the slowdown limits. Treat this as a storage result. A production decision still needs a policy for stranded keys, inventory loss and stale writers, plus a budget across distinct content and identities. Leave the [shared relationship gate](../../engineering/backlog/174.md#retrieval-roadmap) unchanged.

| Private trial artifact | SHA-256 |
| --- | --- |
| Public release | `ea089f2d164db06098193b863ef31a0502f36810743d71ddb86749d7850ee9dd` |
| Column experiment | `cd7dd99cc7146d40876a3df6ad52abbb3d5ef7d5f1d87bb1cb90c66c45028297` |
| Separate table before repair | `c7c0fc78d06f9271225d6b438422a07024bf754713d716e1854ba4604baf6ff3` |
| Conditional repair | `d1c1bc74dcf54519ac8849367e27198019f509da530a2db548fd3e92cbad0d80` |
| Public lifecycle | `f55193c68e04a31f6df8b324c5eb50692b931403c9d9167960a3b127d7018b94` |
| Private lifecycle | `76061c85a599ecb3c9ceadc9e86ad21a7d70b724faec24c857761906cf3ed914` |
| Public store reopen | `8d47bace740b000ad4d317038c97b264bebc51bc6981750c3193d01c50bbd885` |
| SQL replay | `adb8616185f15541a58b04f1df96c22c86721bc1b721b1dff50e400899c08c89` |
| Damaged generation before repair | `bb5117d08bae98a23ebbf303f2323ea38a093b5e34a0d936f608f4e0680abf9c` |
| Damaged generation after repair | `2902a8f4651cf241f6cf40178394385a9b2519394ba89b3b396c79b453775712` |
| Stopped processes | `823df1b426c140ec5c4129f4c03b66b6dc31b69a41b8fd178a3ed4ce043b2ff2` |
| First timing series | `39371cd585f92e1631917c9156766aa0f7d96c3c112cde390c6c879f19a4fa58` |
| Isolated repeat | `014454fec756b7f81a79dedfcd87adfcddbe68eb0a46d8e910bf8f5aa5cd45e5` |
