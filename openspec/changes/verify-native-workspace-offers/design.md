## Context

The [custom provider replay](../../../benchmarks/workspace-repair/agent-offers/README.md) verified the checkout and six annotations but lacked attribution. At f7a83187 the stock client 0.162.1 with the [built-in provider URL override](https://learn.chatgpt.com/docs/config-file/config-reference#openai_base_url) sent the missing field to a local terminal HTTP server in all four cases. The exploratory run swapped CLI and MCP and moved the original executable for MCP. Exclude these captures. A separate local shell probe received the scripted call and delivered its result in a second POST.

## Goals / Non-Goals

Prove preflight can check a complete native offer, detect a contaminated request and observe the actual tool handoff without spending a coding slot. Keep the authenticated transition unverified outside the original shell observation. Leave the scored [repair task](../compare-workspace-agent-repairs/tasks.md) open.

## Decisions

1. Reuse the stock launch, empty disposable homes, private evidence directory, anonymous checkout paths, denied siblings, existing adapter profiles and host script. Override only the built-in provider base URL to the assigned loopback server. Record and validate upgrade attempts, both POSTs, the terminal rejection and effective provider ID. Never read or forward login data. Keep client limits explicit. Endpoint routing does not prove OS network confinement of the entire client.
2. Keep the existing review, freeze and replay flow. Use shell, MCP, CLI, prepared jCodeMunch and the separate blocked-menu diagnostic in the existing order. Pin current executable bytes and paths, catalog, tools, runtime, environment, source revision, permissions and budgets. Check freshness within each set and across the independently reviewed reference and validation. Reject reordered or reused evidence. No historical receipt may count as native validation.
3. Reuse the provider checks on the full first request before creating stable fingerprints. Validate the actual checkout, attribution, turn identities, timestamp windows and exact annotation roster before replacing dynamic values. Preserve complete context, ambient instructions, skills and schemas. Require the second request to retain the first input, carry the exact scripted invocation and deliver the observed outputs. Validate the extra call and output metadata explicitly, including IDs and time. Preserve byte-equivalent native and wire evidence. Keep historical provider modes distinct and fail closed on missing metadata.
4. Retain the current, stale and failed observations separately. A scripted edit proves the path is usable. It supplies no agent answer or natural adoption observation. Preserve all failed attempts in the evidence record and require a fresh reviewed reference after changing conditions.

## Risks / Trade-offs

The built-in provider can attempt multiple upgrades. Reject them locally without a model response and bound the whole client. Startup timing may affect checkout metadata. Record any missing evidence as invalid. Keep both the unmodified historical pilot rejection and the old custom-provider comparison reproducible. A new scored run needs a separate decision and its own pre-dispatch and actual-request checks.
