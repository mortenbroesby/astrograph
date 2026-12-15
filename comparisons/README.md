# Product comparisons

**Can an agent explain unfamiliar behavior, cite the current checkout and verify a change within budget?** Use that question to evaluate ideas from other products. The product goal lives in the [roadmap](../specs/roadmap.md). The tests of success live in the [acceptance journeys](../specs/implementation/acceptance.md).

| Product | Evidence | Start here |
| --- | --- | --- |
| [jCodeMunch](jcodemunch/README.md) | MCP 1.108.501 inventory · [1.108.542 indexing](jcodemunch/indexing.md) · [1.108.543 ranking](jcodemunch/ranking.md), [budgets](jcodemunch/budgets.md), [relationships](jcodemunch/relationships.md) and [languages](jcodemunch/languages.md) · 15 December 2026 | [Tool lookup](jcodemunch/tools.md) · [91 actions](jcodemunch/functionality.md) · [Astrograph assessment](jcodemunch/assessment.md) |

[Earlier comparisons and measurements](jcodemunch/studies.md) · [Cross-product research on Astrograph, Aider, Semble and SigMap](retrieval.md)

## Where to update a finding

Keep the comparison here. Add a task or change its evidence link in the [capability matrix](jcodemunch/capabilities.md). Record the dated conclusion and its limits in the [assessment](jcodemunch/assessment.md). Link to original measurements and reproduction instructions in benchmarks. Backlog items and proposals track decisions, priority and delivery work. Link them to the relevant comparison instead of copying a second inventory.

## Use this during development

1. Start with a developer question. Find the nearest workflow and its stable comparison IDs.
2. Read the recorded behavior and its limits. Choose the smallest scenario that distinguishes a correct answer from a convincing wrong answer.
3. Check current Astrograph behavior against that example. Record the revision, evidence and remaining uncertainty in the assessment or link to a benchmark that already records them.
4. If the gap matters, follow the normal proposal and planning process. Reference the scenario and acceptance journey. Keep priority and work status in the existing engineering records.

A useful proposal can say “J5 needs the current binding across a re-export. See jCodeMunch C48 and case S3. Reject the same-named sibling.” A feature name alone does not establish a product requirement.

## Keep the record useful

Preserve old observations with their edition. Correct factual errors explicitly. Research the other product again only when a specific decision depends on an untested behavior, a changed release or conflicting evidence. A new Astrograph revision alone requires no competitor investigation.

Keep public documentation links, original scenarios and independent observations here. Keep study captures, response dumps, account details, vendor code and private notes outside the repository. Follow [clean-room guidance](../.agents/instructions/clean-room.md). Use [benchmarks](../benchmarks/) for measured experiments and [retrieval research](retrieval.md) for broader design lessons. Link evidence once instead of maintaining competing scores.

Use the [investigation template](investigation-template.md) to record a new action and its next decision.
