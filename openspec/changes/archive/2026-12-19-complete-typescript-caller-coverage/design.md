## Context

On 9240eaca, removing a single padding byte recovered an exact caller in all three operations. At 524289 bytes, references named the file, impact gave a generic reason and hierarchy reported supported_subset with skipped_files. A missing relative import also produced empty hierarchy results with no path diagnostic. These public probes do not identify the cause of the private report.

## Goals / Non-Goals

Prefer slower verified answers. Never infer absence from a cutoff. Keep ordinary discovery local and deterministic. No private inputs, new flag, background task, retry loop, dependency, compiler or relaxation of file safety. Preserve selected-symbol validation and existing ambiguous and unsupported binding behavior.

## Decisions

- Give the public hierarchy, JS/TS references and impact requests a single shared allowance of 16 million visits, four times the original allowance. One scan avoids repeating work and mixing source versions. Preserve the separate path, change, preparation and scan test policies. An explicit unlimited impact query still removes only the visit cap.
- Keep 512 KiB per file, 16 MiB per scan, 2000 eligible files and existing config, relationship and output limits. At scope exhaustion return a truthful partial result. Retain verified evidence already found. Do not truncate the import candidate universe in a way that creates false uniqueness. A refusal before scanning can return empty rows and the exact limit. Never fabricate a resolved declaration.
- Reuse the scan's skipped files and observed unresolved imports. Give relative path examples with bounded size, deterministic order and an omission signal when necessary. Do not expose absolute paths or source text as diagnostic metadata. Preserve distinct reasons for interruption and output omission. Prefer whole verified rows over optional details, including with escaped MCP output. Preserve the minimum wire budgets.
- Existing commands and response shapes remain usable. A skipped source or unresolved import makes a caller search partial even when verified callers remain. Do not conflate an unsupported runtime expression with an unresolved import. Leave valid no-match results distinguishable. Use existing scoped search guidance.

## Risks / Trade-offs

Longer scans can cost more CPU and clients can time out. Four times the allowance is a finite policy choice, not a latency guarantee. Content and transport limits still apply. The private workload remains unknown. Preserve the original pressure corpus and verify a forced visit cutoff separately even if the historical cutoff now completes.
