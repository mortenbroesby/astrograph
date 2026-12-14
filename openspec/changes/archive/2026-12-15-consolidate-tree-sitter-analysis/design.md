## Reference architecture

jCodeMunch uses language-specific extraction feeding shared symbol records, cached source spans and separately bounded context. Use the [comparison and exit criteria](comparison.md) to decide which parts improve Astrograph's active-worktree retrieval.

## 1. Source and syntax

Treat the checkout, path and verified bytes as the identity of source evidence. Language registration owns parsing and syntax-specific extraction. A consumer that already holds the matching tree can pass it to the next analysis. An independent request must still obtain current source. Use request-local reuse first and add longer-lived state only after measuring recurring work that remains. The first story shares the caller tree between verified handler selection and import resolution.

## 2. Retrieval and relationships

Text search, files, ranges, indexed symbols and outlines form the general retrieval path. Return exact current bytes or locations with clear bounds and coverage. Resolve callers, imports and references against their real bindings and attach that evidence through the shared CLI and MCP path. Preserve fallback and explicit uncertainty when a target is ambiguous, unsupported or unavailable.

Restart exercises verification and post-edit retargeting. A non-UI frontend module exercises the same relationship mechanics. A text configuration or documentation example exercises exact retrieval without parser-dependent enrichment. Hold draft #618 while checking whether the shared paths adequately support the authored use site.

## 3. Milestone sequence

First prove the frontend journey on TypeScript, JavaScript and text. Start from a search result or outline and continue to exact evidence, then verify the active destination after an edit. Remove repeated work within that journey and record the savings in operations.

Next select a representative .NET solution and prove discovery, exact opening and a concrete cross-file change investigation. Qualify the C# source and project context needed by that workflow. Record which relationships can be verified and where the operation must abstain. Bring in other file types or ecosystems when the chosen workflow exposes a gap.

Python remains supported. The earlier duplicate-parse observation is an optional follow-up after the .NET milestone.

## 4. Verification

For each shipped story compare exact CLI and MCP evidence, operation counts before and after, bounds and coverage. Include original and edited source, an unrelated same-name declaration and a linked-checkout negative. Use focused fixtures and repeatable local probes for implementation. Run broader matched comparisons after the frontend refactor stabilizes.
