## Context

The pinned fixture imports the same implementation directly and via a named alias in an intermediate module. The direct control resolves through CLI import following and MCP import and call routes. The intermediate route cannot resolve in either linked checkout, including after the intermediate export retargets the source.

## Decisions

Keep the existing relative source resolution rules. When the importing file has a verified named value binding and its module exposes exactly one matching named re-export, follow that explicit relative source and exported name once. Use the existing destination check on the final declaration. Preserve aliases as written in the import and export ranges.

Treat duplicate or competing destinations, wildcard and package exports, type-only bindings, cycles and additional intermediate exports as unresolved. Recheck source identity for evidence from the importer, intermediate module and final declaration. Apply existing parser, filesystem and response bounds.

Reuse one resolution path for existing import following and verified direct call delivery. Retain the current direct-import path. This slice does not change module importer results, which describe relationships between literal modules.

## Verification

Run the direct control and explicit alias case through CLI and MCP. Confirm final declaration and provenance, rejecting a same-name decoy, shadowed use and ambiguity. Change only the re-export in a linked checkout and verify each checkout independently.
