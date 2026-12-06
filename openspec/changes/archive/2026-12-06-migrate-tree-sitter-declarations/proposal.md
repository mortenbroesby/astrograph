# Migrate declaration extraction to Tree-sitter

## Why

Adding a language currently requires parser-specific extraction work in the navigation paths. A shared Tree-sitter declaration engine will make a language's syntax rules independently testable before Astrograph exposes them in navigation tools.

## What Changes

- Route production declaration extraction through registered Tree-sitter rules for the JavaScript, TypeScript and Python variants each navigation tool already supports.
- Prove that a grammar and its declaration rules can be added without editing the shared matcher or public adapters. Exercise the registration with test-only rules for an additional language.
- Preserve the existing declaration subsets, source evidence, coverage and bounds across exact lookup, exact symbol search and file and directory outlines.

## Capabilities

### New Capabilities

- `declaration-language-support` defines how Astrograph registers a language and verifies its declaration rules before exposing them through a navigation tool.

### Modified Capabilities

Existing [exact declaration](../../../specs/exact-declaration/spec.md) and [file outline](../../../specs/file-outline/spec.md) requirements govern the migration.

## Impact

The shared declaration path, parser dependencies, and any reusable declaration results in the local index are affected. Full Oxc retirement is a subsequent milestone. It needs independent evidence for import resolution, semantic references, call traversal and handler analysis.
