## Why

Astrograph verifies the Restart handler on both retained checkouts, but its copyable citation omits the label on the same JSX component. A local replay confirms that the intrinsic-button rule accounts for the difference. [Observed evidence](https://github.com/mortenbroesby/astrograph/pull/616)

## What changes

- Include a bounded citation for the source occurrence of a named JSX component when its direct static text and already verified handler are in the delivered excerpt.
- Preserve exact source, verified relationships and the existing response budget in CLI and MCP.

## Capabilities

- Modified `source-range` to cover the authored JSX use site alongside intrinsic buttons.

## Impact

The Rust source-range resolver and existing adapter tests cover the change. The citation describes the authored element. Rendering and forwarding behavior remain separate relationships.
