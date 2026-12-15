# jCodeMunch · developer reference

**Question to keep asking:** What evidence would let the agent make the correct change, even if the first search result looks convincing?

[Tool lookup](tools.md) · [Feature catalog](functionality.md) · [Behavioral scenarios](scenarios.md) · [Astrograph assessment](assessment.md) · [Evidence and limits](sources.md)

## Use the comparison during development

| I want to… | Start here |
| --- | --- |
| Check language support or qualify a new member rule | [Area 6 · language boundaries](languages.md) |
| Verify where a call goes after an import changes | [Area 5 · relationship evidence](relationships.md) |
| Choose excerpts or selections under a call and byte limit | [Area 4 · context budgets](budgets.md) |
| Find a missing implementation or distinguish tied names | [Area 3 · ranking and ambiguity](ranking.md) |
| Recover a moved method or reject an old selection | [Area 2 · identity and relocation](identity.md) |
| Recover the current method after a save, restart or timestamp-preserving edit | [Area 1 results and roadmap · 1.108.542](indexing.md) |
| Check real-project references, calls and callback misses | [Frontend Lab comparison](frontend-lab.md) |
| Check earlier experiments, prior decisions or different comparator versions | [Earlier comparisons](studies.md) |
| Find the nearest Astrograph operation or identify missing evidence | [Capability comparison](capabilities.md) |
| Follow a question from first lookup to a supported answer | [Five workflows](workflows.md) |
| Understand selection, ranking, relationships and limits | [How to interpret a result](behavior.md) |
| Resolve two apparently inconsistent reports | [When results disagree](limitations.md) |
| Challenge a proposed feature with a counterexample | [Design questions](principles.md) |

## Look up a tool

Use the [alphabetical index](tools.md) for a name seen in an agent session. Use the [workflow catalog](functionality.md) for a developer need. Each entry describes what to supply, how the tool selects or groups results, what the study actually established and how to check the result independently.

For instance, [call traversal](functionality.md#c48) distinguishes direct callers from callers reached through another function. [Reference checking](functionality.md#c24) can still find an import when traversal misses a call. The [comparison table](tools.md#choices) covers six common points of confusion.

## Choose a task

| Developer question | Study | Astrograph journey |
| --- | --- | --- |
| Which of two declarations is mine? | [S2 · duplicate names](scenarios.md#s2) | J1 · exact definition |
| Does the answer reflect my last edit? | [S5 · freshness](scenarios.md#s5) | J2 · saved edit |
| Am I in the right branch? | [N1 · isolation](scenarios.md#n1) | J3 · worktree isolation |
| What needs changing if I rename this? | [R1 · refactoring](scenarios.md#r1) | J4 · refactor discovery |
| Who calls this through an alias? | [S3 · relationships](scenarios.md#s3) | J5 · cross-file evidence |
| Can I trust a negative result? | [S1 · omissions](scenarios.md#s1) | J6 · partial answers |
| Can an outline lead me to the actual body? | [N2 · language boundaries](scenarios.md#n2) | J1 and J6 |
| Is the retrieved context sufficient? | [N4 · evidence budget](scenarios.md#n4) | J5 and J6 |

## Results of the six investigations

Use the [ordered investigations](../../openspec/changes/archive/2026-12-15-qualify-jcodemunch-parity/tasks.md) and their [decision rules](../../openspec/changes/archive/2026-12-15-qualify-jcodemunch-parity/design.md) with the [delivery sequence and stop conditions](../../engineering/backlog/174.md#delivery-sequence). Each verdict applies only to its tested action, versions and limits.

| Investigation | Reuse | Evidence or remaining question |
| --- | --- | --- |
| 1. Indexing and invalidation | [S5](scenarios.md#s5) | [Refresh histories](indexing.md) |
| 2. Symbol identity and relocation | [S2](scenarios.md#s2), [S5](scenarios.md#s5) | [Copies and decoys](identity.md) |
| 3. Search ranking and ambiguity | [S1](scenarios.md#s1), [S2](scenarios.md#s2) | [Ranked evidence and alternatives](ranking.md) |
| 4. Context selection and budgets | [N4](scenarios.md#n4) | [Complete citation costs and omissions](budgets.md) |
| 5. Relationship verification | [S3](scenarios.md#s3) | [Current edges, retargeting and compiler controls](relationships.md) |
| 6. Language extensibility | [N2](scenarios.md#n2) | [Operation matrix and contributor exercise](languages.md) |

## Read differences by their effect on a developer

| What looks like a gap | What to establish before proposing work |
| --- | --- |
| The other product has more search controls. | Can a developer isolate the right declaration with fewer unverified assumptions? Compare [C18](functionality.md#c18) with [C88](functionality.md#c88). |
| One tool returns more references. | Are the extra locations true consumers, forwarding modules or textual mentions? Separate [C23](functionality.md#c23) from [C48](functionality.md#c48). |
| A tool supplies a short briefing. | Can the reader justify the answer without another source read? Compare [C26](functionality.md#c26), [C76](functionality.md#c76) and [C77](functionality.md#c77). |
| A language appears on a support list. | Check file discovery, outline, exact body and callers independently. [N2](scenarios.md#n2) shows why. |
| A risk report recommends a change. | Which measured inputs were available? An unconfigured rule or missing runtime history can explain an empty report. See [R4](scenarios.md#r4). |

## One question across four features

Checkout calls a local name, **price**. Two modules each declare **quote**. One returns 17 and the other 41. Finding both names is useful. Choosing the first result is a guess. To justify 17, the agent needs the import binding, the call and the selected implementation. After editing the value to 29, yesterday’s correct answer becomes a regression.

That single example connects [search](functionality.md#c18), [callers](functionality.md#c48), [source retrieval](functionality.md#c16) and [context selection](functionality.md#c76). It gives four ways to test a proposed change without installing jCodeMunch.

## What stays fixed

The [catalog](functionality.md) and [observations](scenarios.md) describe MCP 1.108.501. Their IDs belong to this study. Keep them stable when reorganizing topics. The [assessment](assessment.md) is the place to add newer Astrograph results and links to decisions. No capability is automatically a backlog item.
