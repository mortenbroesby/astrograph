## Decision

Use the exact source excerpt already read from the active checkout. Determine whether a whole-line prefix would fit through the same response formatter and byte check. Reuse the handler-omission behavior when it allows a successful read. The fit check uses the exact base result needed for a successful range read, including its coordinates and the adapter's encoding. Use a bounded search over line ends within the already accepted excerpt. The caller can then request the recommended prefix and inspect current source again.

Keep the range-specific retry behind the existing failure path. Do not emit partial source from a rejected request. The existing EOF and source excerpt-cap handling still applies.

## Verification

Resource case one uses the independently verified edited Restart checkout. At 4,000 bytes, CLI lines 1–116 and MCP lines 1–109 succeed, and adding the next line fails. Case two uses six identical lines with quotes, backslashes, UTF-8, and CRLF. At 430 bytes CLI accepts three whole lines and MCP accepts one. Verify each recommendation with the actual next request. Test the exact-success boundary and the case where the first line cannot fit. Use a shifted endpoint or another adapter's endpoint to reject a plausible incorrect hint.

The [pinned request and byte evidence](cases.json) includes a continuation in two exact MCP slices. Together they recover the original 1–120 bytes and retain the verified active return in the second slice. The 4,000-byte budget is a separate test of the retained source fixture.
