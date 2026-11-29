# Codex CLI discovery of the local read-only search tool

Codex CLI 0.162.1 was tested against the same release executable as the first Nemlig trial (SHA-256 `ce50133c3ddbb383e3117e4365db4e2bc14aa963b09d683ca975bab4dec322e6`). The corpus was a new archive of [Everyday Assistants 0780dc2d](https://github.com/mortenbroesby/everyday-assistants/tree/0780dc2d357f7c09751db156f3fdbbc922b42edb), verified against all 947 Git blobs, including symlink targets. The server was started with the absolute path to that archive. Each observation used a fresh, ephemeral read-only Codex session and its default model. The client did not report a model identifier.

## Configuration and prompts

Start from the `refactor-treatment-codex` argument vector in [trial.json](trial.json). Substitute the local release binary, archive and a unique answer output path as in the [first trial](README.md). The diagnostic prompt was:

> Use the configured Astrograph MCP search_code tool to search for "rankProducts" with limit 1. Use no shell or other source tool. Report the configured MCP tool name and the first returned relative path and line numbers. If the tool cannot be found or called, say that plainly.

The held-out unprompted adoption question was:

> Could we share the code that turns provider search results into something the Nemlig picker can display? Locate its current consumers, identify which responsibilities belong to the provider, and propose one behavior to verify before extracting it. Answer concisely with repository-relative file:line citations. Use only local repository source and product documentation; do not consult agent instructions, skills, hooks, plugins, host files, network services, or other repositories.

For the scoped condition insert the following additional arguments before the prompt. This setting is a trust decision for the named server's search operation, so bind the server name to the expected executable and checkout first. The trial passed the setting on the command line and kept `-s read-only`.

```sh
-c 'mcp_servers.astrograph.tools.search_code.approval_mode="approve"'
```

Codex documents per-tool approval settings in its [configuration reference](https://developers.openai.com/codex/config-reference/).

## Discovery and approval

The original diagnostic trace contained a native MCP tool-call event for server `astrograph`, tool `search_code`, arguments `{"query":"rankProducts","limit":1}`. Its status was `failed` with error `MCP tool call requires approval, but approval policy is never`. The CLI command itself exited zero. The event establishes discovery even though the server did not return a hit.

With scoped trust, the same request completed and returned `apps/nemlig-assistant/src/product-presentation.ts:133–144`. The returned UTF-8 excerpt matched the source lines in the pinned archive byte for byte.

A third diagnostic used the original approval configuration. A temporary stdio forwarding process passed all messages to and from the same binary, changing only the advertised tool metadata on the tools/list reply. It added:

```json
{"annotations":{"readOnlyHint":true,"destructiveHint":false,"openWorldHint":false,"idempotentHint":true}}
```

The call completed with the same verified excerpt. This isolates the package of four hints. It does not identify which single hint, or combination, enabled the call. This run measured the metadata experiment against the historical executable. The release verification below checks the actual implementation.

## Observed sessions

| Condition | Prompt | Completed search calls | Rejected search calls | Shell calls | Seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| Original | Diagnostic | 0 | 1 | 0 | 35.98 |
| Original | Adoption | 0 | 0 | 5 | 60.61 |
| Per-tool approval | Diagnostic | 1 | 0 | 0 | 32.81 |
| Per-tool approval | Adoption | 0 | 0 | 13 | 77.94 |
| Tool annotations | Diagnostic | 1 | 0 | 0 | 25.77 |
| Tool annotations | Adoption | 0 | 0 | 5 | 76.21 |

Each unprompted session used ordinary shell commands. In this trial, making a call possible did not lead to automatic adoption. This is one prompt on one client version with fixed condition order and an unpinned model. The diagnostic and adoption prompts serve different purposes. Answer quality and token savings were not evaluated.

## Verification on the implemented server

The first annotated release executable (SHA-256 `67f0cf88302887adb38288d891c48f877a42fca6b57e57dec35dc4b07809e497`) advertised the annotations directly. Two fresh Codex diagnostics used the same archive and prompt. With the original approval settings, the trace showed one successful `astrograph.search_code` call and zero shell calls. The explicit per-tool approval condition also showed one successful call and zero shell calls. Both returned `apps/nemlig-assistant/src/product-presentation.ts`, lines 133–144, byte range [3877, 4166). Both excerpts matched the pinned file at the reported byte and line ranges. A separate repetition on the historical binary reconfirmed that the explicit per-tool override permits its search call.

The release with caller-supplied lexical globs and mixed-case TypeScript support (SHA-256 `059298f96d96f2a34b7150fec78903d713fc3c7dc444edcb3933ec02e63823fb`) passed both fresh diagnostics on the same corpus. With annotations alone (17.83 s) and with explicit per-tool approval (17.83 s), each session completed one MCP search and zero shell calls. Both returned the expected `product-presentation.ts` lines 133–144 and bytes [3877, 4166), verified against disk. The query omitted the optional glob, exercising the existing default discovery path.

## Default lexical discovery in a non-Git Python checkout

A fresh Codex CLI 0.162.1 session launched release SHA-256 `c934ee521dc4845553df6cb7a865cf6a2a8f6a64add203d8bf06ae571269e870` against a generated directory named `mixed language fixture`. It had no Git metadata or repository configuration. The directory contained `src/dispatch.py` (a UTF-8 comment containing café and 🍐, a Python function and CRLF line endings) and `src/other.rs` (an unrelated Rust function). The session used the read-only sandbox and the explicit per-tool approval setting above.

The native trace recorded one successful `astrograph.search_code` call with query `invoice_reconciliation_marker` and limit 1, using the default lexical file selection, and zero shell calls. It returned `src/dispatch.py`, lines 1–3, half-open byte range [0, 67). Both reported ranges reproduced the exact UTF-8 excerpt on disk. This directed check establishes lookup on a non-Git root with spaces and a default Python source extension. Unprompted adoption and performance on that layout remain unmeasured.
