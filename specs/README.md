# Astrograph specifications

Start with the [product goal and release scope](roadmap.md#product-goal). The [acceptance scenarios](implementation/acceptance.md) connect each product requirement to a response, measurement and milestone.

| Design question | Specification |
| --- | --- |
| How does a developer install the Rust CLI for Codex? | [Native distribution](implementation/native-distribution.md) |
| How does another tool handle this task? | [Product comparisons](../comparisons/README.md) |
| What did the earlier tools teach us? | [Predecessor and comparison research](architecture/retrieval-research.md) |
| What principles and decisions govern the system? | [Architecture](architecture/README.md) |
| What can an agent ask and what evidence does it receive? | [API design](api-design/README.md) |
| Who owns source identity, retrieval and response size? | [Implementation](implementation/README.md) |
| How will we tell whether an answer cost fewer tokens? | [Benchmark protocol](implementation/benchmarks.md) |
| In what order should we build and decide? | [Delivery milestones](roadmap.md) |

These documents describe intended behavior. Performance targets, client journeys and design hypotheses require evidence from the Rust implementation.

## Changes and completed tasks

Use the [OpenSpec workflow](../openspec/README.md) for proposed capability requirements, designs, task checklists and dated archives. The [issue index](../engineering/BACKLOG.md) links roadmap work to its change and delivery evidence.
