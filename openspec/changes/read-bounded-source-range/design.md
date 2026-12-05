# Design

Implement the operation once in Rust. Reuse checkout-relative path validation and bounded reads from the shared source reader. Check eligibility with the same ignore configuration as discovery, descending only through the requested path's ancestors. Walk the returned UTF-8 buffer with Rust’s `split_inclusive('\n')` to retain original separators, including CRLF. Each slice already carries its byte length. Use the resulting start and end byte positions to produce the evidence and enforce the existing per-excerpt cap.

Expose the operation through a read-only MCP tool and a native CLI command. Use clap to parse and validate documented CLI arguments. Apply the existing serialized byte budget to the adapter's output. If exact evidence cannot fit, report it so the caller can ask for fewer lines. Direct path reads require neither indexing nor a language parser.

A request identifies the current lines on disk. A subsequent request after a line insertion can refer to different text. The existing declaration handle remains the operation for verifying a previously selected source revision.
