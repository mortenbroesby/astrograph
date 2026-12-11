# Verifier shortened a frozen criterion

- Task `serve-prepared-csharp-references`
- Candidate `28d1af219d9489d42d08d9f876ea544dbda77c79`
- Category verifier retry
- [PR #642](https://github.com/mortenbroesby/astrograph/pull/642) · [Passed exact-head CI](https://github.com/mortenbroesby/astrograph/actions/runs/48678868869)

The verifier reported `accepted` and marked all four criteria passed. Its
second criterion omitted two sentences from the frozen string. The controller
rejected the result as incomplete and a fresh verifier attempt was needed.
The candidate, CI and observed acceptance results remained the same.

The output schema currently permits any string for the criterion key.
Test constraining that field to the frozen literal set when generating the
schema. Verify that a shortened string is rejected before the report reaches
the controller and that a valid report still requires independent nonempty
evidence for every exact criterion. Keep the existing acceptance checks.

The next attempt copied every key verbatim but treated a historical format
diagnostic as missing product evidence. A read-only rerun isolated the
actual check. Both public adapters returned only the compiler-labelled
startup file with exact coordinates, while the comparator returned a
different file. Preserve attempt history separately from the active
evidence index. The [reviewed successor](https://github.com/mortenbroesby/astrograph/pull/643)
split exact-byte and wrong-file checks into a distinct criterion and kept the
original checks and candidate history.
