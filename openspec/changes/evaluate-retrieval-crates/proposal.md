## Why

A faster scan only helps when a client chooses the tool and receives enough correct source to answer its question. The Nemlig pilot established one paired observation for each client. We need reproducible local measurements and held-out source questions to decide which Rust dependencies earn a place in the product.

## What Changes

- Establish a repeatable public-stdio baseline before changing file discovery or parsing.
- Trial an in-process ignore-aware walker, property-based source tests and syntax-aware TypeScript retrieval in separate increments.
- Gate promotion on exact source, worktree isolation, honest coverage and the measured cost of a correct answer.

## Capabilities

### New Capabilities

- `retrieval-evaluation`: Comparable evidence for selecting or rejecting retrieval dependencies.

## Impact

The first increment adds a development-only benchmark and uses the existing lexical server. Later experiments may change the runtime dependency graph after review. The roadmap retains Codex discovery as the next client acceptance task.
