---
name: astrograph-source-correctness
description: Implement or independently verify Rust changes to source excerpts, source coordinates or reads after edits.
---

Trace one result from the bytes read from disk to the response consumed by the caller. Identify the checkout, relative path, file contents and units of each coordinate. When a contract exposes byte offsets, use a half-open byte range and check that slicing the fixture at those offsets reproduces the excerpt. Rust string lengths and indices use bytes. Use `char_indices` when character traversal must retain byte positions. [Rust string representation](https://doc.rust-lang.org/std/primitive.str.html#representation)

Exercise the public adapter with a fixture whose bytes you control. Include multibyte text where counting characters would change the result. Preserve line terminators in the comparison. For search hits, assert the path, inclusive display lines, half-open byte offsets and decoded excerpt together. Derive expected values independently of the production range helper.

As verifier, inspect the frozen candidate and replay the boundary test. In a disposable copy, substitute a character count for a byte length or shift one coordinate while keeping the excerpt plausible. Record which assertion rejects the change and rerun on the unmodified candidate. If the contract includes edits or checkout isolation, repeat the read after changing one checkout and check the result against the specific source the handle identifies.

For selected reads, run the [freshness scenario](../../../benchmarks/selected_source.py) with the candidate adapter bound to its temporary checkout. The [harness tests](../../../tests/test_selected_source.py) use scripted observations to verify the checks themselves. Record a separate result when the production adapter is exercised.
