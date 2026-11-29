## Context

The lexical pilot returns excerpts. Stage 1 adds a second operation that reads a selected declaration after discovery.

## Goals

Keep the checkout, declaration and source revision identifiable across those calls.

## Decisions

Bind the selection to its worktree-relative path, source fingerprint and half-open byte range. On read, validate the allowed path, read the file once, then derive its fingerprint and excerpt from that buffer. Both public adapters consume the same typed retrieval outcome. The wire encoding of handles and the fingerprint algorithm are open decisions for the Stage 1 contract.

## Risks and verification

Two files can contain the same name. A same-length edit can invalidate an otherwise plausible range. Exercise both cases through the public adapter and compare the returned bytes to the fixture. Record stale status separately from a successful read.

## Implementation

The stdio session retains up to 32 selections. Each entry records its relative path, coordinates and the verified UTF-8 file snapshot. Multiple hits from one file in a query share the snapshot. The existing 512 KiB file limit bounds retained source to 16 MiB. Handles have session-specific randomized identifiers. A read checks current discovery eligibility and compares the entire current file with the snapshot before slicing. Discovery I/O failures remain tool errors. Expired and foreign handles report stale, which directs the caller to search again.
