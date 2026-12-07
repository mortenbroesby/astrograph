## Why

Before editing a module, an agent needs to know which files import it. Current CLI and MCP can follow a named import from a known importer and find uses of a named exported function. The pinned checkout includes a second module importer with an unused binding and a same-named decoy. Function reference search returns the use site and leaves the module-wide incoming edges unanswered.

## What Changes

- Given one literal current module path, return direct importers with exact source evidence.
- Cover supported static relative named imports in the existing TypeScript file scope.
- Reuse the current checked parser, source paths and module resolution. Report ambiguous and unsupported scope explicitly.
- Keep results bounded and verify their identity against the active checkout.

## Capabilities

### New Capabilities

- `module-importers` gives agents a verified incoming view for a current module.

## Impact

Shared named-import traversal and file resolution, CLI and MCP, response encoding, exact native schema, and linked-checkout regression tests.
