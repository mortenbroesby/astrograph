## Context

The existing opt-in control-source experiment can expose a returned object from a directly imported function. `follow_import` already verifies the local binding when the caller provides `use_line`. The response budget currently drops optional return evidence first and returns an unresolved result when the full definition still exceeds the budget. The historical edited Restart answer used this explicit request shape.

## Goals / Non-Goals

- Give a caller exact coordinates for the safe returned statement behind a verified, explicit use site.
- Preserve the resolved binding and relevant source in a compact response when the full declaration exceeds the caller’s budget.
- Keep automatic search continuations experimental and stay within the existing static return subset.

## Decisions

- Reuse the static return extractor after verifying an explicit use line. A complete result keeps the full definition and identifies the return inside it. Share existing endpoint evidence and avoid repeating the same import metadata in the compact response.
- On overflow, try a resolved response containing exact import and use-site excerpts, the declaration location, and the proved return statement. Explicitly mark the omitted declaration excerpt. Keep the existing bounded unresolved response when the compact projection also exceeds the limit.
- Preserve current-source rechecks and abstention for unsupported or ambiguous declarations. Keep the return evidence tied to the active destination after edits.

## Risks / Trade-offs

- A declaration location can be mistaken for a full implementation excerpt. Mark omission and preserve enough coordinates for a direct range read.
- Compact return evidence helps verify a hook connection. Investigation of other effects in the declaration may require a follow-up source read.
