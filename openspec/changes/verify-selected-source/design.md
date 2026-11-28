## Context

The lexical pilot returns excerpts. Stage 1 adds a second operation that reads a selected declaration after discovery.

## Goals

Keep the checkout, declaration and source revision identifiable across those calls.

## Decisions

Bind the selection to its worktree-relative path, source fingerprint and half-open byte range. On read, validate the allowed path, read the file once, then derive its fingerprint and excerpt from that buffer. Both public adapters consume the same typed retrieval outcome. The wire encoding of handles and the fingerprint algorithm are open decisions for the Stage 1 contract.

## Risks and verification

Two files can contain the same name. A same-length edit can invalidate an otherwise plausible range. Exercise both cases through the public adapter and compare the returned bytes to the fixture. Record stale status separately from a successful read.
