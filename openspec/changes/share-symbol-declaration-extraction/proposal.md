> Migration record. Current builds use registered Tree-sitter declarations and shared binding analysis. [Retirement evidence](../archive/2026-12-07-remove-oxc/tasks.md)

## Why

Symbol lookup and file outlines classify overlapping declarations through separate extraction paths. A developer can reach the same definition through either tool. Keeping the common rules in one place makes fixes to source selection easier to apply and verify across both paths.

## What changes

Share declaration extraction before each tool applies its own scope, formatting and limits. Use Oxc for JavaScript and TypeScript and Tree-sitter for Python. Preserve the supported syntax, exact source results and public interfaces. Verified relationships continue to use existing semantic resolution.
