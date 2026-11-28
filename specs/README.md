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

## Changes and completed tasks

Use the [OpenSpec workflow](../openspec/README.md) for proposed capability requirements, designs, task checklists and dated archives. The [issue index](../engineering/BACKLOG.md) links roadmap work to its change and delivery evidence.
