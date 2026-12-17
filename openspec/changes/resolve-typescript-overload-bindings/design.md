# Design

## Context

Exact lookup counts records. The lexical index rejects duplicate owners and the export scan rejects repeated public names. Search already recognizes adjacent overloads for bounded excerpts.

## Goals / Non-Goals

Prove a single implementation from syntax. Leave argument type dispatch, ambient declarations, new import forms and caller budgets outside this change.

## Decisions

Use existing tree-sitter nodes and source spans. Check adjacent siblings in one scope with matching names and export form. Reuse the structural checks from search where they agree, keeping excerpt limits local to search. Preserve declaration tokens and outline spans. Collapse only proven signatures for binding ownership and export collisions. Keep existing checks for competing declarations and writes.

## Risks / Trade-offs

A global preference for bodies would silently select a different scope. Retain ambiguity on unrelated matches. Avoid repeated suffix scans for long groups. Check live source after edits and verify exact UTF-8 bytes from fixtures.
