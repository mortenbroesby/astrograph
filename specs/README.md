# Astrograph specifications

Consider an agent asked why a renamed function still appears in search. It needs to find how the checkout is identified, where an edit invalidates an index entry, and which code serves the next query. A list of files is a start. A useful answer identifies the responsible path, cites the implementation, and acknowledges any missing link.

| Design question | Specification |
| --- | --- |
| What did the earlier tools teach us? | [Predecessor and comparison research](architecture/retrieval-research.md) |
| What principles and decisions govern the system? | [Architecture](architecture/README.md) |
| What can an agent ask and what evidence does it receive? | [API design](api-design/README.md) |
| Who owns source identity, retrieval and response size? | [Implementation](implementation/README.md) |
| How will we tell whether an answer cost fewer tokens? | [Benchmark protocol](implementation/benchmarks.md) |
| In what order should we build and decide? | [Delivery milestones](roadmap.md) |

These documents describe intended behavior. Performance targets, client journeys and design hypotheses require evidence from the Rust implementation.

## From a requirement to a checked task

For a new or changed behavior, write a requirement in its owning spec using **MUST** for a binding outcome. Add a named scenario specifying **GIVEN** the starting state, **WHEN** the caller acts and **THEN** an observable result. Include a failure case when the caller needs to distinguish outcomes. Use the [function lookup scenarios](api-design/function-lookup.md#scenario-an-edit-invalidates-the-selected-handle) as an example.

Link the issue to its roadmap stage or [backlog checklist](../engineering/BACKLOG.md). Give each task one verifiable outcome. Mark it complete with a link to the evidence. Promote the next approved slice through the existing engineering task queue. These conventions adapt OpenSpec’s requirements, scenarios and task checklists. [OpenSpec concepts](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md)
