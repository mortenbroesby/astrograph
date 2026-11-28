# Architecture decisions

## ADR-001 — Start the reimplementation in Rust

The original Astrograph is a TypeScript project distributed through npm. We chose Rust for the new implementation so we can try running Astrograph as a native executable. The first milestone will exercise one local lookup. Distribution and broader feature coverage are open decisions.
