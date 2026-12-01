---
name: astrograph-source-correctness
description: Implement or verify source excerpts, coordinates, ordering, and freshness.
---

- Trace the result from disk bytes to the public adapter. Preserve checkout and file identity with `Path` or `PathBuf`. Derive the excerpt and half-open byte range from the same bytes. Keep one-based inclusive display lines distinct from byte offsets. Use distinct types or a checked constructor where fields can disagree. Use `char_indices` if traversal needs byte positions.
- Assert path, display lines, byte range and exact excerpt against independent fixture bytes. Include multibyte text and original line endings where relevant. Check lexical and declaration hits if they share the changed representation.
- Define tie-breakers before limiting results. For lexical ties, test path and starting line with identical files created in reverse order across two checkouts.
- As verifier, replay the frozen candidate. Use a disposable coordinate-shifted binary or substitute a character count for byte length, then record the failing assertion. For freshness or checkout isolation, edit one checkout and check the source the handle identifies.
- Run the [selected read freshness scenario](../../../benchmarks/selected_source.py) with the actual candidate adapter. The [harness tests](../../../tests/test_selected_source.py) verify the checker with scripted observations. Select other boundary cases from the [verification guide](../../../docs/rust-verification.md).
