# The outline contract missed its frozen stdio check

## Observation and evidence

The reviewed file-outline contract included the tool registry, installed Codex allowlist and client tests. Its write scope omitted `rust/tests/stdio_contract.py`, which compares the complete discovery schema. The first implementation attempt found the omission when the new tool appeared in the frozen comparison. [Approved scope](https://github.com/mortenbroesby/astrograph/pull/504)

## Impact

The first implementation attempt ran for about nine minutes. The scope mismatch then required its own reviewed PR before the original claim could be rebased and submitted. No owner intervention or replacement claim was needed. Worker token totals are unavailable. [Stdio correction](https://github.com/mortenbroesby/astrograph/pull/505)

## Context

- Date: 2026-12-06
- Scope: MCP tool discovery and contract write roots
- Task: `outline-known-source-file`
- Revision: `bf80fffa3d550801e92f1dda2da34d554b42469b`
- Paths: `src/tools.json`, `bin/astrograph-codex`, `rust/tests/stdio_contract.py`, `tests/test_codex_launcher.py`
- Category: acceptance scope
- Severity: medium

## Hypothesis

The scope review followed the product wiring and installed launcher checks but missed the separate frozen transport verification.

## Improvement and validation

When preparing the next MCP operation, trace discovery through the registry, launcher and frozen stdio verification before approval. The reference contract includes all three paths and requires exact schema verification. Check whether the implementation reaches first submission without a scope correction. [Reference tasks](../../openspec/changes/archive/2026-12-06-find-verified-symbol-references/tasks.md)

## Resolution

The separate stdio change preserved all 31 frozen observations and required the exact new schema after registration. The original outline claim integrated on reviewed main. The next reference claim included the frozen stdio file, updated the schema and reached first submission without a scope correction. All 31 frozen observations passed on that delivery. [Merged outline](https://github.com/mortenbroesby/astrograph/pull/506)

Both the schema and the actual installed tool discovery were verified independently through merge. [Reference delivery](https://github.com/mortenbroesby/astrograph/pull/508)
