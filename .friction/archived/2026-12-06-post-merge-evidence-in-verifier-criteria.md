# A verifier criterion required evidence from after merge

The independent review of the submitted citation rendering confirmed the exact labels, source boundaries, fallback, and prior response bytes. It left the final criterion unverified because the frozen wording required merged-tree evidence. That evidence only becomes available after the independent review and merge. The green candidate and the rejected receipt remain under the original claim. [Preserved candidate](https://github.com/mortenbroesby/astrograph/pull/529)

- Task `render-verified-handler-citations`
- Candidate `8391c3a72a43c8d03e36d6b8e7202b8d49a42ddb`
- Claim `75b47f1428114d3a8e3fdc4b5d947e55`
- Impact One 154-second independent attempt ended without actionable product changes. The contract, candidate, and review need a successor handoff.

Keep checks the independent reviewer can prove on the submitted candidate in the acceptance criteria. Put the mandatory merged-tree replay in its own OpenSpec task. Validate the successor through the same independent review and exact-head CI before integration, then link the merged replay. Use the existing successor path and retain the original review.

The successor passed exact-head independent review and CI before merge. The merged product replay then passed on both pinned checkouts. [Accepted successor](https://github.com/mortenbroesby/astrograph/pull/531)
