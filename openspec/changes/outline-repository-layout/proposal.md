## Why

An agent opening an unfamiliar checkout needs to see its root files and source directories before choosing a symbol to inspect. On the labelled mixed checkout, the current CLI and MCP root outlines find TypeScript and Python declarations. The root manifest, README and Rust subtree have no rows. The existing declaration outline answers a different navigation question.

## What Changes

- Add a layout view to the existing directory outline in CLI and MCP.
- Show immediate files and directories in stable path order. Report the visible regular-file count for a directory when traversal completes.
- Reuse the same checkout guard, ignore rules and bounds, with explicit partial coverage when limits or source visibility prevent a complete answer.

## Capabilities

### Modified Capabilities

- `file-outline` adds a checkout layout view alongside the existing declaration view.

## Impact

Directory walk projection, public outline arguments, result serialization, exact native schema expectation, and the existing CLI and MCP outline tests.
