# Official Rust MCP SDK evaluation

**Historical evaluation recommendation: retain the native adapter.** Both clients completed the retrieval journey with rmcp, but the prototype changes error and schema contracts, increases release size and memory, and still requires application validation. Revisit the choice if a required protocol capability outweighs those costs and a separate migration resolves the observed differences.

The trial compares Astrograph at `eb4350ba` with a stand-alone server using the official Rust SDK, rmcp 3.12.0. Both servers compile the same search, declaration, import, selection, index, filesystem and response code. The SDK adapter owns the transport and dispatches typed tool parameters into those modules. The historical replay checkout contains the trial package and its lockfile. [Issue #232](https://github.com/mortenbroesby/astrograph/issues/232) · [Replay commands](../../benchmarks/rmcp-trial/README.md) · [Rust SDK](https://github.com/modelcontextprotocol/rust-sdk)

The owner subsequently selected the official SDK for production. The [production server checks](../../rust/tests/stdio_contract.py) compare the installed adapter against the original native observations. The measurements below describe the historical prototype.

## Runtime and maintenance

The SDK package declares Rust 1.88 and Apache-2.0. The trial builds with Astrograph's Rust 1.90.0. It disables default SDK features and selects `server` and `transport-io`. It uses one current-thread Tokio runtime, Serde parameter structs, Schemars-generated input schemas and an SDK tool result decoded from Astrograph's existing result representation.

On Intel macOS, `cargo tree --locked -e normal --prefix none` lists 43 unique native dependency name/version pairs and 92 SDK dependency pairs, excluding the root packages. This measures the resolved normal tree for the host. Counting normal and build dependencies together gives 51 native and 98 SDK dependencies with all shared versions identical. The earlier 79-package Intel scratch lock included all targets and a much smaller program.

The SDK takes responsibility for protocol envelopes, transport, initialization and dispatch lifecycle. The trial still performs Astrograph-specific checks for nonblank queries, bounded lengths and budgets, globs and combinations of arguments. It keeps the selection store and warmup state behind a mutex. The native adapter starts warmup after flushing stdout. The typed handler can schedule it before returning the tool result to the transport. Both implementations join the outstanding worker at shutdown. Blocking retrieval in the current-thread handler also limits cancellation responsiveness during an active scan.

The native adapter file has 242 physical lines including CLI handling. The trial adapter has 290 physical lines including its own parameter structs, generated-schema annotations and result conversion. A production migration would need to reconcile these paths and reproduce user-visible tool descriptions and validation. Neither the line count nor the number of generated schema fields establishes future maintenance hours.

## What the clients observed

Codex CLI 0.162.1 negotiated `2025-06-18` on both adapters. Copilot CLI 1.0.117 first sent `server/discover`. Native returned method-not-found (-32601) and the SDK returned unsupported protocol version (-32022). Both accepted Copilot's subsequent `2025-11-25` initialize request. Each of the four sessions listed tools, called `search_code` in selections mode, used the returned handle with `read_selected`, followed an alias with `follow_import` and returned the fixture literal `cedar`. An earlier native-only Copilot 1.0.114 run took the same fallback path. The paired results use the version each client reported over stdio. [Client and process receipts](../../benchmarks/rmcp-trial/intel.json)

## Stdio compatibility

On Intel macOS, 27 of the 31 comparison observations matched. Both servers negotiated all four native protocol versions, fell back to 2025-11-25 for an unknown revision, returned the same default JSON and opt-in MUNCH, and agreed on complete and partial coverage. Both returned the full 470-byte result at its exact limit, truncated it at 469 bytes, and respected the 320-byte minimum. The selected excerpt matched the on-disk bytes and the previous handle became stale after an edit. Each server wrote only replies to stdout and exited within five seconds after a cache-enabled declaration search created a warmup database.

Four observations differed. All three generated input schemas changed. Schemars uses references for enums, permits null for optional arguments and omits some native parameter descriptions. Tool names, top-level descriptions, annotations, required argument names and defaults were preserved. Native ignored an extra argument despite advertising `additionalProperties: false`. The SDK rejected it. The SDK accepted an explicit null budget as omitted. Native rejected it. Both rejected a budget of 319 with -32602 and different messages.

For malformed JSON followed by initialization, native returned a parse error and continued. The SDK continued without replying to the malformed line. Empty stdin and a ping before initialization followed by EOF exited successfully on native and with status 1 and a stderr diagnostic on the SDK. Both rejected a relative root with empty stdout and a stderr diagnostic, with exit codes 2 and 1 respectively. Both completed the valid pipelined exchange. In one cancellation race native returned the outstanding search and ping. The SDK returned the ping alone. This observes reply suppression under that schedule. It does not establish that a scan already executing can be interrupted.

## Process costs

Intel macOS 13.7.8, Rust 1.90.0, release profile, ten alternating fresh-process samples per adapter after one warmup each. Startup includes process creation and the initialize exchange. Peak resident memory covers initialization, listing tools and exiting. The shared laptop had other work running, so the latency difference has limited predictive value. [Individual samples and binary hashes](../../benchmarks/rmcp-trial/intel.json)

| Measurement | Native | rmcp |
| --- | ---: | ---: |
| Release executable, bytes | 8,231,768 | 11,125,016 |
| Median startup, ms | 13.19 | 14.92 |
| Median peak RSS, bytes | 1,099,776 | 2,402,304 |

The separate trial workflow ran the same compatibility probe and lifecycle comparison on Linux, Apple Silicon macOS and Windows. The Unix jobs also reported paired process measurements. Each successful comparison uploaded both adapters' full results. Real client receipts here cover Intel macOS. There is no production dependency or public migration in this evaluation.

The hosted Linux x86-64, macOS arm64 and Windows jobs all reproduced the same four differences and passed the bounded lifecycle checks at `9941c216`. The following measurements use the same sampler and each host's native release builds. [Platform run and downloadable comparisons](https://github.com/mortenbroesby/astrograph/actions/runs/46314775259)

Each platform artifact records the checked-out revision, run identity and binary hashes alongside its comparison and lifecycle results. The Unix artifacts include individual resource samples.

| Host | Release bytes, native → SDK | Median startup ms, native → SDK | Median peak RSS, native → SDK |
| --- | ---: | ---: | ---: |
| Ubuntu x86-64 | 9,317,112 → 12,809,240 | 1.18 → 1.49 | 16,092 → 16,092 KiB |
| macOS arm64 | 8,030,992 → 10,931,056 | 6.29 → 7.92 | 2,121,728 → 3,964,928 bytes |

Every Linux RSS sample was identical. The launcher and pre-exec process footprint can set a floor for this measurement. These samples do not resolve a Linux memory difference. Windows verification covers protocol and process lifecycle. It does not include Unix process-resource measurements.
