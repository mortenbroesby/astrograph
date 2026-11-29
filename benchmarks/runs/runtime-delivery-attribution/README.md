# Astrograph runtime delivery attribution

Use the private portable replay on an existing Codex bundle with the pinned tiktoken 0.14.0 o200k_base tokenizer.

```sh
python3 -B benchmarks/runtime_delivery_attribution.py replay /absolute/path/to/private/trace
```

The existing visible_tokens.py replay remains byte-for-byte frozen because both launch manifests and historical #288 reports authenticate its source. This adjacent command delegates directly to that replay and returns the same envelope with one additional field. A second read verifies the original evidence hash before joining operations. The optional view groups each delivered model-visible parent by its observed Astrograph and shell operations. A parent can include multiple nested operations and wrapper output. A mixed parent’s tokens cannot be allocated to an individual child. Repeated delivery in a later request counts again, once for that actual presentation. An unmatched parent can carry real content. Missing terminal status is unknown, and runtime completion does not establish source correctness. The original source grades and provider snapshots are independent measurements.

## Eight previously scored #284 sessions

| Group | Control parents | Control portable result tokens | Candidate parents | Candidate portable result tokens |
| --- | ---: | ---: | ---: | ---: |
| Astrograph only | 6 | 2,058 | 4 | 2,897 |
| Astrograph and shell together | 2 | 1,795 | 2 | 1,045 |
| Shell only | 1 | 1,167 | 0 | 0 |
| No matching operation | 4 | 1,448 | 4 | 1,532 |
| Unsupported or unknown | 0 | 0 | 0 | 0 |
| **Total** | **13** | **6,468** | **10** | **5,474** |

Every parent was delivered once. The original arm had eight `search_code`, one `read_selected` and five shell invocations; twelve terminal statuses completed and two failed. The changed arm had seven `search_code` and two shell invocations; eight completed and one failed. All 23 operations joined via runtime cells. Twelve original-arm and four changed-arm operations started before their visible parent appeared in the completion event. The Astrograph-only group rose by 839 tokens while the overall result-token total fell by 994. This does not establish that individual Astrograph responses became smaller or that either arm used fewer provider tokens.

`expected.json` records the per-slot original evidence digests, independently reconstructed group counts, portable tokens, operation types and terminal statuses. The source revision, input hash, complete slots and fixed group universe are included so zero can be distinguished from unavailable private data. These counts are descriptive of eight sessions on one task; no new provider runs were made.

From the repository root, `python3 -B benchmarks/runs/runtime-delivery-attribution/verify.py --roster /absolute/path/to/roster` verifies every historical portable field, both arm aggregates and each slot against the immutable public #284 observations. Run it with the pinned tokenizer installed. The verification script exits nonzero if an expected private record is missing. In the prepared read-only review workspace use the following command to launch the preinstalled interpreter with its verified local vocabulary, including when network and filesystem writes are denied.

```sh
python3 -B -O benchmarks/runs/runtime-delivery-attribution/verify.py --prepared target/replay-review/matrix/passed.json
```

An observed output without a corresponding visible call belongs once in the unknown group with no invented parent. When a request's input or the remainder of a rollout is missing, unseen redeliveries cannot be excluded. All groups retain their observed subtotals and return null for complete result-token totals.

## Independent source reconstruction

The prepared command above also runs `independent_groups.py`, written by a separate reviewer. This reference reads the original inference requests, responses, runtime cells, invocation payloads and terminal events directly. It counts delivered strings with the same pinned tokenizer and imports neither the production replay nor the published expected groups. For this complete eight-slot roster it rejects other trace shapes, including unexpected tool families. The production replay handles missing evidence separately. The verification command compares every slot's parent counts, deliveries, tokens, operation classes, chronology and outcomes across the two implementations. The original public slot schedule determines the arm totals.

To run the independent program alone and inspect its per-slot numbers in the prepared private workspace:

```sh
inv=target/replay-review/matrix/passed.json
TIKTOKEN_CACHE_DIR="$(jq -r .TIKTOKEN_CACHE_DIR "$inv")" \
  "$(jq -r .python "$inv")" -B -O \
  benchmarks/runs/runtime-delivery-attribution/independent_groups.py "$(jq -r .roster "$inv")"
```

Its source SHA-256 is `973cedb32b1e714e3efdf1ce2841c9960721ca7de78cd67e71f0ef7bccbe238b`. Its compact JSON output including the final newline has SHA-256 `d21080c50d9ce14213ba313551d314af149eb839d28d6f45c64adf7b61eef9ef`.

The synthetic suite constructs expected trace bytes in memory and checks the public fixture files before passing them through both replay implementations where applicable. All seven permutations run with filesystem writes and network disabled:

```sh
python3 -B -O -m unittest -v tests.test_runtime_delivery_attribution
```
