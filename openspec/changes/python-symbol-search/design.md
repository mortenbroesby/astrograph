## Existing evidence

A checked-in-equivalent synthetic probe uses a CRLF Python module with two differently owned methods called `settle_order` and an unrelated nested function. The existing outline returns Alpha at lines 4–5 and Beta at lines 8–9, with exact byte intervals and class owners. The range reader opens Beta's current source. Checkout-wide exact search returns zero matches within its TypeScript scope and exact lookup of the Python path is unresolved. [Pinned source labels](cases.json)

## Product scope

Reuse the existing outline traversal for module-level functions and classes and direct named methods, including supported decorators and async definitions. Share its source ranges between outline and exact lookup. Verification must use the exact source snapshot for the selected checkout. Apply the existing access rules, stable order and row and byte bounds. Preserve the supported TypeScript workflow.

The Python branch should start with the existing parser and verification. No new cache or query mode is needed for this slice. Keep Python-specific ownership on the reported declaration when the parser verifies it. Use the existing source reader or same-session selected-source verification to open a match.

## Checks

Use the independently labelled Python fixture. Both adapters find the two methods across the checkout and within the literal file, omit the nested function and distinguish the owners. Open Beta, retarget or rename one definition in a linked checkout and verify the original remains intact. Require honest omissions under both limits and incomplete coverage for invalid Python syntax. Reject a same-name wrong-owner or shifted-coordinate result. Replay symbol discovery and source retrieval in the installed Codex client, then repeat against the merged tree.

## MCP discovery and frozen wire check

The tool descriptions must advertise the supported Python subset accurately. The preceding TypeScript delivery showed that an unexplained description change fails the frozen stdio comparison. Scope review of the Python change to the affected description strings, and add narrow exact-description assertions to the existing stdio contract. Keep its original TypeScript fixture, request roster and all other expected observations. Run the exact stdio replay locally before submission.
