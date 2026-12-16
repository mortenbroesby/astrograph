# Which declaration keys do live readers need?

**Keep testing a bounded per-process filter. Reject periodic cleanup during active searches.** Six readers needed 1,796 of 3,574 keys. Both selective approaches protected every one. A cleaner that tried to delete other keys every 10 ms nevertheless forced 40 of 108 warm searches to parse source again.

## Derive the active set

Start from [the two-project reset history](retention.md#reproduce-the-pressure) at `8ba03a14`. An offline locked release rebuild matched the [#803 binary](mixed-preparation.md) byte for byte. Run the same declaration search on each original, restored-time edit and third sibling after three resets. Start each with inventory intact and an empty declaration table. Close, restart and require zero parses. Use those six resulting key sets as independent expectations. Compare the entire MCP reply with the original or edited control and reopen the returned byte span on every request.

Each Frontend Lab view used 334 distinct keys and each eShop view 563. Across six views the original and edited siblings shared all but one key per project. Reset generations were separate. Add the 16 distinct foreground-only records to the 3,558 prepared rows. Use a fresh private copy of that union per test.

A private release probe at [declaration key construction](../../src/index.rs) accumulated every requested key, including misses, for the process lifetime. Only cooperating processes and declaration searches participated. The probe used a single fixed store per process. The cleaner ran separately in the test harness.

- Precreate eight slots and a shared gate. Take a nonblocking shared lock on the gate before opening the index and hold through closing the index, including publication of changed tracking data. Claim one slot with an exclusive process lock until exit. If busy or full, use the live path.
- Compare a whole-store veto, a set capped at 1,024 distinct 32-byte keys per process and a 4,096-byte Bloom filter. For each key use its first six little-endian 16-bit words modulo 32,768 as bit positions. Check membership within each live filter before taking the union. A positive only prevents eviction. It never authenticates an answer.
- Frame each slot with one mode byte and a 32-byte BLAKE3 checksum. The cleaner needs the exclusive gate, skips slots it can lock and defers on malformed data, checksum mismatch or exact-set overflow. Keep the gate through a zero-wait transaction deleting up to 16 eligible keys. The checksum detects damage only. These trusted scratch files do not establish safe production ownership or protection against tampering.

## Reader protection

Require zero active losses and at least 95% of inactive keys eligible with six clients. Check eligibility separately from actual deletion. Each selective trial deleted one 16-row batch while one client was suspended. Resume, repeat every lookup, kill the suspended client after the repeat, recheck survivors, close everyone and check that all locks release.

| Six live processes | Eligible of 1,778 inactive | Tracking bytes | Allocated slot bytes |
| --- | ---: | ---: | ---: |
| Whole-store veto | 0 | 198 | 24,576 |
| Exact | 1,778 | 86,310 | 98,304 |
| Bloom | 1,778 | 24,774 | 49,152 |

Both selective options also matched all 669 active keys for three Frontend Lab sessions and 1,127 for three eShop sessions. Separately, choose 16 victims before a late reader opens the reset view. Its first lookup made all 16 ineligible even while suspended. Across three overlapping six-client rounds per option, deleting a batch after each round spared every required key. The original 16 became eligible after exit.

In separate controls, disabled caching, a busy gate and a ninth client all gave exact live answers. Damaging an occupied slot deferred deletion. After a Frontend Lab reset, both selective options protected the old and new sets together. A fresh process reused the new set. Polling SQLite during background refill disturbed the first trial, which ended with only 308 of 334 new keys present. Use the gate to find an idle window before inspecting the table.

One eShop reset exceeded the exact cap with 1,126 keys. With the filter, eight resets in a single session protected all 5,067 keys but unnecessarily retained 140 of 3,011 inactive ones. Longer histories can saturate a filter. A saturated filter must defer cleanup or admission safely.

## Reader cost and cleanup scheduling

For each original root rotate the plain release, veto, exact and filter through three starting positions with a fresh process and populated store per observation. Median milliseconds include initialization through the first reply, then the combined time of two repeats. No option exceeded the predeclared 10% slowdown flag. Three samples per cell only detect large effects.

| Option | Frontend Lab first / repeats | eShop first / repeats |
| --- | --- | --- |
| Plain | 116.09 / 115.72 | 151.26 / 202.44 |
| Veto | 113.90 / 112.41 | 148.19 / 199.34 |
| Exact | 117.10 / 110.68 | 149.05 / 200.90 |
| Filter | 118.10 / 114.32 | 146.11 / 201.21 |

Then warm six filter clients and issue six rounds of concurrent searches in each of three rotated orders. Precompute candidate batches in binary key order on the fixed store. Before each transaction take the exclusive gate without waiting and require all occupied slot names and bytes to match the initial snapshot. Defer on change. In this experiment there were no concurrent resets or changes to demand. A real cleaner must recheck generation, publication and recent use too.

| Trigger | Rows deleted per run | Warm searches parsing again | Median / slowest round ms |
| --- | --- | ---: | --- |
| None | 0 / 0 / 0 | 0 of 108 | 230.45 / 238.3 |
| Try during requests, sleep 10 ms after each attempt | 912 / 176 / 592 | 40 of 108 | 284.55 / 987.6 |
| Once after all six answers | 96 / 96 / 96 | 0 of 108 | 239.35 / 251.5 |

All source answers matched and all active keys survived. Fourteen searches in the periodic arm reused zero paths. Round times include harness scheduling, polling and any cleanup. The synchronized quiet point assumes knowledge independent clients lack.

Finally stagger starts by 15 ms per client. Let each run six searches without a round barrier. Rotate no maintenance, a nonblocking attempt after every answer and an attempt after each client's sixth answer. Reserve disjoint 16-key batches per attempt. Each maintenance strategy completed just **one batch per run** in all three rotations. Every successful attempt came after that client's sixth answer. None of the 324 warm searches reparsed. This gives no guarantee of progress under sustained traffic.

**Decision.** Test bounded cleanup after publication or a quiet transition, with admission limits when no safe window occurs. Measure convergence against the write rate. Reject an aggressive timer and a fixed exact list as sole protections. Keep [automatic reclamation](../../openspec/changes/index-verified-relationships/retention.md) open. These private declaration probes omit lexical entries, durable relationship dependencies, filesystem failures, production slot management and end-to-end physical recovery.
