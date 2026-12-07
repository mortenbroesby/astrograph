## Context

The independently generated fixture is an npm workspace with no external dependencies. Node resolves the public package subpath through its installed workspace link and literal `exports` entry. A linked checkout changes only that entry. A same-name fix in the old file fails the executable result check and the corresponding fix in the active implementation passes. Astrograph already verifies the relative import control.

## Decisions

Use the checked named import and direct-call binding already produced by the semantic analyzer. Resolve the first present package entry on the consumer's checkout-local ancestor search path. Require an installed workspace link with a canonical directory inside the active checkout and a matching package name. Verify that the consumer does not have a same-name package scope and that no nearer package shadows the link. Treat external, unreadable, ambiguous or unsupported installation shapes as unresolved.

Read the target package manifest through the existing guarded source path. Support a literal matching subpath entry that points to one regular local ESM source with a directly exported function. Reject conditional or pattern exports, nonlocal targets, missing packages and unverified aliases. Verify every source and package binding used to make the claim before publication. Keep the existing source and response limits and show omitted evidence explicitly.

Reuse the verified-call operations and native evidence shape. The existing MCP direct-callee route and CLI call-path route must agree about the resolved destination. Keep the relative-import operation and existing verified re-export controls correct.

## Verification

Run the pinned original and retargeted checkouts with Node's local resolver and the installed Astrograph adapters. Test the relative positive control, a same-name decoy, a stale-target patch that fails, the correct patch that passes, missing or competing links, and export maps outside the supported shape. Confirm exact manifest and declaration evidence and worktree isolation after editing only the manifest.
