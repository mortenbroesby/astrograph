# Recover a locked release replay with isolated Cargo storage

## Observation and evidence

The installed candidate and native CI passed for the module importer delivery. The post-merge install from `8022a16e9ad7d4037d8323f8ef172280d18e084f` could not resolve the locked `jiff` crate offline. A locked fetch in the shared Cargo registry then encountered a missing downloaded manifest. A fresh task-local registry fetched the same lockfile and the merged installed replay passed. [#583](https://github.com/mortenbroesby/astrograph/pull/583)

## Impact

The product was merged and integrated. Completion evidence waited for a second installation and an isolated dependency fetch. The task recovered without changing the commit, lockfile, release gate or owner permissions.

## Context

- Scope: installed post-merge replay
- Task: [#583](https://github.com/mortenbroesby/astrograph/pull/583)
- Revision: `8022a16e`
- Paths: `Cargo.lock`, `docs/development.md`
- Category: tool recovery
- Severity: low

## Hypothesis

Reusing a mutable shared registry creates a dependency on cache persistence between candidate and merged replay.

## Improvement and validation

When a locked replay reports a missing crate or manifest, keep the same revision and retry in task-local Cargo storage after a locked fetch. Measure retry time and storage cost before changing the default registry policy.
