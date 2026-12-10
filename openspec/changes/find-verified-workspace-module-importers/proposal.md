## Why

Before editing a workspace package export, a developer needs to know which files import its current target. In the pinned workspace fixture, call tracing verifies the same named import before and after the manifest retargets the export. Importer lookup rejects both targets. An unused named import also matters during change impact analysis.

## What changes

List directly importing files for the existing verified literal local workspace package export subset. Include the exact import specifier and manifest evidence. Preserve the existing relative TypeScript importer results and safety bounds.

## Capabilities

- Modified capability `module-importers`.
