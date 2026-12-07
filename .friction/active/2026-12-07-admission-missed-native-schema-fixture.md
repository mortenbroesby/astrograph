# Declare the native schema fixture in feature scope

## Observation and evidence

The installed ranked-symbol candidate returned the labelled definitions in both adapters and passed the source, cache, limits and rename checks. The native contract rejected the candidate at `schemas` because the additive `symbols` mode changes the exact `search_code` expectation. The approved ranked-symbol scope covered `src/tools.json` and omitted `rust/tests/stdio_contract.py`, where previous additive schema expectations are asserted. [Ranked symbol candidate](https://github.com/mortenbroesby/astrograph/pull/575)

## Impact

The release check exposed the scope omission after implementation and source review. The controller needs an approved successor before the product change and its exact native schema expectation can land together.

## Context

- Scope: ranked symbol admission and frozen native protocol
- Task: [Astrograph #575](https://github.com/mortenbroesby/astrograph/pull/575)
- Revision: `8ba9d864`
- Paths: `src/tools.json`, `rust/tests/stdio_contract.py`, `engineering/tasks.json`
- Category: acceptance scope
- Severity: medium

## Hypothesis

The product contract listed the adapter surfaces, but its scope preflight did not trace `tools/list` into the native golden replay.

## Improvement and validation

For the next additive MCP schema change, inspect the native replay expectation during admission and pin the exact protected file in the contract. Compare whether the first native checks pass on the submitted candidate without a scope recovery.
