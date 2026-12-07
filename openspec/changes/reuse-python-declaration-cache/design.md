## Context

Declaration search already discovers live files and reads current bytes. It performs a content-keyed cache lookup for TypeScript, extracts on a miss, and submits bounded warmup work after the response. Python uses the shared extraction projection and currently skips the cache.

## Goals / Non-Goals

Reuse valid Python declarations across fresh CLI and MCP processes. Preserve exact evidence and explicit partial coverage when source cannot be read or parsed. The change concerns declaration search. Named-file reads and outlines, explicit index management, and new language support are outside this slice.

## Decisions

Use the existing SQLite declaration store, content verification, and bounded post-response worker. Key Python records separately from TypeScript records and include the applicable registered grammar and extraction inputs. Preserve the existing automatic cache and scan-only modes. A miss or unavailable storage falls back to fresh extraction.

## Risks / Trade-offs

A registry or grammar identity error could admit records produced by a different parser. A warm malformed record could hide partial coverage. Verify cache isolation, complete and incomplete syntax and current source from a linked worktree. Preserve the established native parser and cache replay.
