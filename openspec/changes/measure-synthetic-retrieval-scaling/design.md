## Context

On Intel macOS, twelve cold pilot processes isolated 8, 32 and 128 eligible TypeScript files. Six processes used equal total bytes. The ordered hit/coverage fingerprint was identical across those six observations. Only foreground parser invocation and reuse counts were observed. The comparison does not attribute filesystem, background or parser CPU time.

## Decisions

Freeze the generator and manifest before measuring. Retain the labelled anchor file, declaration coordinates and expected excerpt as sizes change. Vary surrounding TypeScript declarations and deterministic padding outside the expected excerpt. Use two intersecting axes: the same aggregate eligible bytes at different file counts, and the same file count at different total bytes. Include at least three points on each axis and count the shared point once. Record source count, total bytes, generator identity, tree or content digest, language, request settings and release executable identity.

Measure a cold process using an empty private cache and a restarted process after the first has served the request and exited. Record EOF-to-exit separately and inspect foreground parsed/reused diagnostics only in the instrumented condition. Reuse public stdio, current-byte checks, monotonic boundary conventions and wait4 unit attribution from #268. Use identical release bytes with counters off/on, alternate order across at least four pairs per corpus shape, and log host load and OS cache uncertainty. No time gate on shared CI. Synthetic measurements do not directly estimate agent cost.

Replay must derive expected evidence independently from the frozen fixture definition. Keep bounded raw responses or replayable safe artifacts. Recompute grades, pair exclusions and summaries. Retain failed rows. Reject an adjacent or stale source claim even if timings fall. Missing or unsupported measurements stay null. Include deterministic runner tests, exact-head CI evidence and a separate reviewer's check of a fixture, a genuine captured response and an independently corrupted case. The writable measurement host supplies live observations; the read-only verifier can reproduce generation identities, grades and summaries from immutable artifacts.

## Scope and reversal

This contract changes benchmark code only. Existing `ASTROGRAPH_INDEX_STATS` reports foreground parsed/reused paths after live source reading, with possible background work outside those counts. If startup or cache noise masks a latency trend, report only observed counts and intervals. A new production span for source bytes or hashing needs separate sequencing with the #230 owner. A language or corpus with materially different scaling should trigger another experiment.
