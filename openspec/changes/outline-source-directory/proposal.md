## Why

When a developer knows the subsystem but has neither a filename nor a symbol name, Astrograph can search known text and outline individual files. It cannot show declarations across the subsystem. A public CLI and MCP replay at the merged #516 tree returned an unsupported result for a directory containing two valid source files. Both individual outlines succeeded. A known-name declaration search returned the TypeScript definition alone.

## What changes

Add a bounded outline for a literal checkout-relative directory, with `.` for the checkout root. Reuse the shipped JavaScript, TypeScript and Python file-outline extraction and exact source reads. Show path, name, kind, owner and coordinates so a developer can choose between same-named declarations. Report incomplete coverage when traversal, source, entry or output limits prevent a full result.

## Impact

CLI and MCP expose the same workflow. The existing known-file outline and source-range contracts still apply. The selected row can be opened through the current range reader. [Known-file outline proof](../archive/2026-12-06-outline-known-source-file/tasks.md)
