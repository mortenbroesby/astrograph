# What can six agents safely give back?

**Keep pressure as the trigger and protect live dependencies before ranking by recency. Defer automatic deletion.** Two simulated histories on real declaration databases lost no protected prepared keys with a known dependency list. The running product lacks that list. A preparation receipt misses records written by foreground searches. Deleting rows alone also left the database at its original size.

## Reproduce the pressure

Use the [same two exports, labels and restored-time edits](prepared-edits.md#repeat-the-comparison) and the [merged reader recovery build](mixed-preparation.md) at `5ae213e5` (unchanged product at `e10f0453`). Intel Mac, private local store, caching and index statistics enabled. Use disposable copies throughout. Do not copy inventory across checkout identities.

For Frontend Lab and then eShop, commit the export in a new repository and create two detached linked siblings. Prepare all three, edit and prepare the second, then reset and prepare only the third three times. Record newly present declaration keys after each preparation. Call the original set G0, the single additional edited key D and the successive reset sets G1 through G3.

| Project | G0 keys | Each unchanged sibling adds | D payload bytes | Each reset adds | First preparation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frontend Lab | 328 | 0 | 638 | 328 keys / 202,571 bytes | 484 ms |
| eShop | 561 | 0 | 2,134 | 561 keys / 152,340 bytes | 619 ms |

The two original sets plus edits cost 357,683 payload bytes. After churn, 3,558 rows held 1,422,416 payload bytes in a 3,239,936-byte file. The original store including inventory occupied 4,239,360 bytes by allocated blocks. Resetting one root cannot retire the original keys while another uses them.

## Frozen experiment

Use twice the original plus edits as high water (715,366 bytes), and 1.5 times rounded up as target (536,525). Count each prepared key once. Compare age over 30 days, LRU down to target and LRU skipping protected keys. Break ties by ascending binary key. Give closed views 24 hours of grace unless above high water, then stop at high water if only recent victims remain. Require zero protected losses. These test constants apply only to prepared declaration payloads.

- **A** gives both projects G0 and D on days 0 and 1, G1 through G3 on days 29 through 31. At day 32 two clients per original and one per edited sibling still depend on G0 and D. Ignore subsequent touches. Replaying just the protected policy at day −1 and 365 also lost no active keys.
- **H** is an independently chosen demand sequence on the same keys. Give G0, D, G1 and G2 days 0 through 3. Give eShop G3 day 4 and Frontend Lab G3 day 38.75. Touch and close eShop G0 plus D at day 39.5. At day 40 two clients each protect Frontend Lab original, Frontend Lab edited and eShop G3. This tests a quiet old view against new inactive work. It does not use the held-out R5 project.

| History | Policy | Active keys lost | G3 missing keys, Frontend Lab / eShop | Prepared payload bytes left |
| --- | --- | ---: | ---: | ---: |
| A | Age | 891 | 0 / 0 | 1,064,733 |
| A | LRU | 891 | 0 / 0 | 536,373 |
| A | Protected | 0 | 164 / 249 | 536,436 |
| H | Age | 890 | 0 / 561 | 357,045 |
| H | LRU | 329 | 0 / 0 | 535,503 |
| H | Protected | 0 | 284 / 0 | 535,627 |

Age and plain LRU are counterfactual key counts. Only protected deletion ran against database copies. Precompute victims from the known sets. Give each MCP process an inherited shared file lock for its view. Query once, suspend one client during deletion, resume and query all again. Kill that client and check its duplicate still blocks exclusive acquisition. Close the rest and check all locks release. Check both edited siblings again. The locks probe process lifetime. The cleaner used a fixed list and did not derive or revalidate ownership from the locks.

Each initial burst added eight records (32 bytes) outside the prepared sets. Preserve those too. Compare every surviving key, payload and checksum before and after the second burst. A future implementation needs to account for foreground writes and any unknown dependencies before selecting victims.

## Return cost

Start fresh MCP processes on G3. Rotate intact, cleaned and empty declaration stores through three orders, each on a new copy with inventory intact. Match prior foreground writes for intact and cleaned copies. A preliminary comparison without matching them gave cleaned eShop H two extra hits. Time from process start through first response, including initialization. Compare the entire response with the pinned control and reopen the returned range. All 36 return replies and 28 reader and sibling replies matched, including partial coverage.

| History | Project | Intact median ms | Cleaned median ms | Empty median ms |
| --- | --- | ---: | ---: | ---: |
| A | Frontend Lab | 121.41 | 240.18 | 321.12 |
| A | eShop | 166.86 | 289.63 | 386.09 |
| H | Frontend Lab | 121.15 | 316.11 | 322.95 |
| H | eShop | 148.92 | 152.03 | 385.40 |

All increases stayed within the predeclared allowance of one cold preparation over intact for each project. That allowance is generous. Frontend Lab H retained 44 G3 keys and came within 7 ms of starting empty. Three rotations cannot establish a latency guarantee. Key counts differ from paths because of duplicates and gaps.

## Disk and interruption

Delete at most 16 rows and 128 KiB of payload per transaction with zero busy wait. A took 137 transactions and H took 129. The ordinary files gained 459 and 453 reusable pages respectively. Both still occupied 3,239,936 bytes after deletion and each individual return. On separate disposable prepared copies, rebuild with incremental vacuum enabled before deleting. Both started at 3,035,136 bytes, freed 401 pages and reached 1,392,640 bytes after 51 calls capped at eight pages each. File length and allocated blocks agreed at those endpoints. The largest journal length sampled before delete commits was 78,488 bytes across the four runs. This excludes shrink journals and is no upper bound.

Kill a separate SQLite process after deleting 16 rows inside an uncommitted transaction with a two-page cache. Reopening passed the integrity check and all 3,558 rows matched. A stopped writer holding an immediate transaction forced a zero-wait busy result. Killing it allowed a fresh cleanup pass to finish.

**Next test** the cost of recording real dependencies against conservative whole-store deferral. Require a late reader to win before commit. Include reset, replacement, disabled caching, publication, bounded admission and repeated refill. The scratch rebuild cannot justify rewriting a live database. Keep [automatic cleanup](../../openspec/changes/index-verified-relationships/retention.md) open until physical recovery, ownership and diagnostics hold together.
