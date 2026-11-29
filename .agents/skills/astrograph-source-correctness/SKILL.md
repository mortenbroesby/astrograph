---
name: astrograph-source-correctness
description: Implement or independently verify Rust changes to source excerpts, source coordinates, retrieval ordering or reads after edits.
---

Trace one result from the bytes read from disk to the response consumed by the caller. Identify the checkout, relative path, file contents and units of each coordinate. When a contract exposes byte offsets, use a half-open byte range and check that slicing the fixture at those offsets reproduces the excerpt. Rust string lengths and indices use bytes. Use `char_indices` when character traversal must retain byte positions. [Rust string representation](https://doc.rust-lang.org/std/primitive.str.html#representation)

When editing a hit producer, trace the one-based inclusive display lines and the half-open byte range separately. If callers can swap units or construct inconsistent fields, use distinct types or a checked constructor that derives the fields from the same source. Check both lexical and declaration hits against an independent fixture. [Rust API Guidelines on type safety](https://rust-lang.github.io/api-guidelines/type-safety.html)

When retrieval promises reproducible results, define the tie-breakers before applying the result limit. Lexical search breaks equal scores by path and starting line. Filesystem discovery order can vary. As a reviewer, create two identical checkouts with equal-scoring files created in opposite orders. Query each through the adapter with a limit of one and assert the expected winning path and excerpt in both. [Rust directory iteration order](https://doc.rust-lang.org/std/fs/fn.read_dir.html)

Exercise the public adapter with a fixture whose bytes you control. Include multibyte text where counting characters would change the result. Preserve line terminators in the comparison. For search hits, assert the path, inclusive display lines, half-open byte offsets and decoded excerpt together. Derive expected values independently of the production range helper.

As verifier, inspect the frozen candidate and replay the boundary test. In a disposable copy, substitute a character count for a byte length or shift one coordinate while keeping the excerpt plausible. Record which assertion rejects the change and rerun on the unmodified candidate. If the contract includes edits or checkout isolation, repeat the read after changing one checkout and check the result against the specific source the handle identifies.

For selected reads, run the [freshness scenario](../../../benchmarks/selected_source.py) with the candidate adapter bound to its temporary checkout. The [harness tests](../../../tests/test_selected_source.py) use scripted observations to verify the checks themselves. Record a separate result when the production adapter is exercised.

For coverage, serialized budgets, checkout isolation or index refresh, select the corresponding boundary test in the [Rust verification guide](../../../docs/rust-verification.md).
