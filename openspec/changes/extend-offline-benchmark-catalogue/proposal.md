## Why

The common benchmark command still advertises resource report v1 after the collector moved to v2. Six merged offline workflows require users to locate a separate command or Python module.

## What Changes

Register comparator, predecessor, scheduler, scoped abstention, token-budget and cross-study report operations in the existing benchmark command. Make the required tokenizer clear and preserve each underlying scorer and status code.

## Capabilities

- New capability: benchmark-offline-catalogue

## Impact

The command catalogue, its tests and usage documentation. No new study, provider request, source grading rule or dependency is needed.
