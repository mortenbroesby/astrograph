## Context

The checked Rust tree already distinguishes inline modules from external declarations. The bounded matcher from #958 visits file items and skips every module.

## Goals / Non-Goals

Find nested inline declarations with exact original source. Leave macro expansion, semantic paths, external module loading and cfg evaluation outside discovery.

## Decisions

Use the embedded ast-grep rules and the existing file-item traversal for each inline body. Pass the nearest module name as an original range. Keep method and local owners unchanged. Preserve one checked parse, source order, cache input hashing and a shared visit and depth budget. A full-tree scan would enter unsupported expression blocks and complicate accounting.

## Risks / Trade-offs

Two modules can have the same last segment. Show the immediate owner and use path and span for identity. Increased result counts can cause truncation, so exercise bounded output and compare complete per-file outlines before and after the change.
