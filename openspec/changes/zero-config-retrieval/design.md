## Context

Ordinary searches already queue bounded lexical and declaration writes after delivery. Only explicit preparation registers a checkout and publishes JS/TS import records for other processes. Search continuations already fit the result budget but depend on an environment switch.

## Goals / Non-Goals

A first useful CLI or MCP call starts preparation. A later client can reuse verified records without setup. Keep manual refresh, reset, scan-only mode, diagnostics, private storage and the existing coverage model. Exclude Unlimited Budget, package resolution and new indexing formats.

## Decisions

1. Use the existing response flush boundary. Arm it only for successful source tools, never protocol setup, listing, reset, explicit preparation or failed delivery. Do not start a daemon or issue recursive CLI commands. Keep MCP responsive and join bounded work on orderly exit. A one-shot CLI flushes first and can pay for the initial preparation before exit.
2. Share the existing bounded preparation path. Preserve normal query refill and give an active writer priority. Check the current checkout identity and generation before publishing. Skip redundant work on quick restarts, including partial checkouts. A busy or unavailable writer must leave a future opportunity. Never rely on a preparation receipt as proof of source freshness.
3. Keep the private inventory useful for inspection and reset. Disclose that it records local paths automatically. Keep explicit preparation as an immediate refresh even when the automatic path would skip.
4. Use the existing bounded continuation builder by default. A suggestion describes an action the agent may take. It never executes that action. Verify argument limits and drop suggestions before evidence. Keep historical experiment records unchanged.

## Risks / Trade-offs

Preparation consumes local CPU and disk. Protect the first response, measure cold and repeated work separately, and test busy storage and interrupted delivery. A live answer must survive any cache failure. Root replacement, reset and same-size edits challenge reuse. An altered ranked prefix under a tight budget would invalidate continuation rollout.
