## Context

The [four declarations in #958](https://github.com/mortenbroesby/astrograph/issues/958) are distinguishable in one parse. A public jCodeMunch 1.108.501 trial returned four verified bodies but its two numbered method identifiers exchanged bodies on reorder and refresh. Source-bound selections must keep their stronger existing behavior.

## Goals / Non-Goals

Extend syntactic Rust coverage on the existing adapters. Preserve exact original bytes, deterministic order and current checkout validation. Exclude semantic trait dispatch, expansion, new CLI flags and changes to other languages.

## Decisions

- Use the Rust API of ast-grep 0.51.4 over the pinned Rust tree. Compile trusted rules once and match only at eligible nodes. Avoid a CLI subprocess, a second parse, arbitrary checkout configuration and the combined scanner, which obeyed a source suppression comment in the trial.
- Keep explicit scope and work bounds. Inspect direct children of eligible bodies without descending through expressions. Preserve checked projection and include rule inputs in prepared cache identity. Carry readable ownership through existing fields. Use declaration locations to distinguish repeated declarations.
- Compare against the original bounded walker. A 63-file prototype matched all 855 prior records. Median warm matching was 0.60 ms for the walker and 2.10 ms for bounded ast-grep over 12 alternating rounds. The owner accepts this cost for better coverage. A general Tree-sitter query also separated the four roles. The trial does not prove a speedup or measure total lookup latency.

## Risks / Trade-offs

The matcher adds dependencies and can require an owned source buffer. Limit grammars and reuse parsed trees. Preserve source, walk and response limits. Test invalid syntax, duplicate owners, comments, edited bodies and unsupported constructs. Recheck locked builds on Rust 1.90 and compare cold and warm lookup separately.
