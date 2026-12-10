## Why

Module importer lookup identifies files that depend on a verified workspace export, including unused imports. A developer preparing a symbol change also needs to locate the source sites that actually use the selected declaration. In the pinned workspace fixture, call tracing verifies the call through both export mappings, but reference lookup omits it.

## What changes

Return verified symbol uses reached through the existing literal workspace package resolver. Reuse the current binding checks and scan limits. Show exact source, import and manifest evidence. Update the MCP catalogue and its checked discovery snapshot together.

## Capabilities

- Modified capability `semantic-references`.
