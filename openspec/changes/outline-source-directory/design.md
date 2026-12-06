## Workflow

Use `outline-directory` in the CLI or `outline_directory` in MCP with a literal checkout-relative directory. Use `.` for the checkout root. Start in the directory's own subtree, with the checkout's existing discovery and ignore rules, and emit checkout-relative file paths. Reject unavailable, ignored, or escaping directories and withhold source outside the requested subtree. Follow an outline row with `read_source`.

Reuse the file outline's parsers and row model with a shared budget for returned rows. Keep Oxc and Tree-sitter. Read at most 32 eligible source files per request and visit at most 4,096 entries in the subtree. Visit paths deterministically and retain source order within each file. Default to 100 rows and 16 KiB, with a 64 KiB response ceiling. Count transport overhead when applying the MCP budget. Return only complete rows and report partial coverage when any limit, unreadable file or invalid supported source prevents a complete outline.

## Verification

The original fixture has a TypeScript `submit` function in `payments/checkout.ts`, a Python `submit` in `payments/refunds.py`, and an unrelated Python `submit` in `sandbox/refunds.py`. The two in-scope bodies return distinct markers. The independent oracle labels each owned path and byte interval before implementation. Reuse the current range reader to compare exact bytes. Update one linked checkout and keep the original as a freshness control. Use an ignored file and an outside-checkout symlink as eligibility controls. A directory-escape or same-name wrong-file mutation must fail the oracle.

The initial standalone fixture is original and local. Its baseline is the merged #516 tree. Use the existing harness and installed launcher smoke without expanding the agent trial matrix. Compare equivalent jCodeMunch navigation separately under the existing qualification protocol.
