## Context

The existing Oxc-backed declaration collector already extracts and selects exact names for supported TypeScript source. Current MCP declaration search enumerates checkout files and accepts a glob. CLI search returns lexical evidence. Known-file lookup needs to use a literal path and current declaration identity in both adapters.

## Goals / Non-Goals

- Return the exact declaration within its known checkout and file, with honest ambiguity and bounded output.
- Preserve the original and edited source evidence so an agent can cite the result after a move or rename.
- Reuse the existing declaration parser and live source boundaries. Language expansion and cross-file reference resolution are separate slices.

## Decisions

- Resolve the known path with the same checkout and ignore rules as bounded range reads. Use the existing declaration extractor and current source evidence. Avoid translating the literal path to an include glob or walking unrelated file content.
- Use one shared result path for both adapters. Verify against original bytes and report the same source coordinates and coverage.
- Treat multiple real declarations as an ambiguous result with bounded evidence. Distinguish a missing name in readable supported source from unsupported or inaccessible source.

## Risks / Trade-offs

- The existing extractor supports a subset of declaration forms and formats. Reuse its behavior and state the actual scope. Distinguish parse failure and output truncation from an exhaustive miss.
- An excerpt with the correct identifier can still come from the wrong file or declaration. The independent fixture contains a similarly named file, a text-only mention and two declarations with the same name. The edit retargets one checkout while preserving the other.
