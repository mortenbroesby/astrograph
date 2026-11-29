---
name: rust-development-review
description: Use when a Rust change affects ownership across calls, error semantics, adapter boundaries, bounded reads, dependencies or a measured hot path. Supports both implementation and independent review.
---

Start with one real caller. Write down the value or error it needs and who owns the underlying data when the call returns. For example, a search hit outlives the per-file read in the scan loop. A borrowed excerpt needs an owner that survives until serialization. Account for the cost of retaining that owner when considering an allocation saving.

Trace a success, an empty result and a failure through the same adapter. Decide which distinctions callers need. If enumeration of the checkout fails, an empty hit list can make a failed search look complete. Exercise the observable error through stdio. Document recoverable errors and any public panic conditions where the contract is defined. [Rust API Guidelines on failures](https://rust-lang.github.io/api-guidelines/documentation.html#c-failure)

When a contract caps input bytes, enforce the cap while reading. For a bounded file, Astrograph's `read_source` reads at most one byte beyond the limit to distinguish an exact fit from excess input. Test both lengths. For framed streams, establish what counts toward the limit and whether the connection continues after an oversized frame. If it continues, verify that the next valid frame is read intact. An output budget establishes only the serialized response size. [Rust bounded reads](https://doc.rust-lang.org/std/io/trait.Read.html#method.take)

When a process-level test cannot reliably trigger an I/O failure, exercise the affected operation through a standard I/O trait. For example, a protocol loop accepting `impl BufRead` and `impl Write` can receive a truncated frame or a writer that returns an error. Assert the caller-visible outcome and keep a built-binary test for real stdio wiring. [Microsoft guidance on I/O interfaces](https://microsoft.github.io/rust-guidelines/guidelines/libs/interop/)

For an architecture change, compare the proposed dependency direction and public surface with one concrete alternative using existing types. Introduce a trait when its callers need the variation. For a new crate, identify the missing capability, inspect the enabled features, licence, maintenance and advisories, and explain the effect on the locked build and minimum Rust version. [Cargo features](https://doc.rust-lang.org/cargo/reference/features.html) · [RustSec advisory database](https://rustsec.org/advisories/)

For a performance claim, pin the source revision, corpus, query set, build profile and machine. Record the metric that motivated the change, repeat the baseline and candidate under the same conditions, and compare returned paths, order and exact excerpts. Use a profiler to locate the cost before choosing an optimization. [Microsoft hot-path guidance](https://github.com/microsoft/rust-guidelines/blob/7583ec4ccd9604ba5b2f8669c9f0c89d159aa28e/src/guidelines/performance/M-HOTPATH.md)

As implementer, carry the smallest failing case through the normal caller and run the repository’s [Rust checks](../../../README.md#rust-development). As independent verifier, derive the expected result from the contract and fixture, challenge the highest-risk assumption with a negative case, and report the exact revision, assertion and remaining uncertainty. Identify the evidence required for any proposed improvement in latency or allocation count.

### Reuse decision

Apollo’s Rust skill covers borrowing, dispatch, testing and error design. Its quick reference also prescribes application and library error crates. Astrograph’s retrieval and adapter contracts determine which error information is needed, so consult the relevant chapter when that decision arises. This local procedure adds the checkout, stdio and benchmark evidence needed here. [Reviewed Apollo skill, version 1.1.2](https://github.com/apollographql/skills/blob/5f02fcfcebec678e2e55777b639e32346622a963/skills/rust-best-practices/SKILL.md)
