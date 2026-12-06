## Why

Both ordinary Restart sessions read the complete Restart handler in a range with other click handlers. The shipped reader returned exact source but omitted the connection. Each Restart connection was individually verifiable on the same active checkout. [Observed delivery gap](https://github.com/mortenbroesby/astrograph/pull/501)

## What Changes

- Return individually verified handler connections in the existing source-range response when one or more eligible handlers are fully contained in the requested TSX slice.
- **BREAKING** Replace the optional `verified_handler` object with the source-ordered `verified_handlers` collection across CLI and MCP. Each entry carries the coordinates of its own handler, binding, import and return.
- Preserve the original range and omit whole optional connections under the existing response budget. Keep unsupported, clipped and ambiguous handler relationships out of the result.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- The source-range capability preserves independent connections when the requested range contains several handlers.

## Impact

Reuse the existing Oxc range and handler checks, relative import resolution, current-byte checks and shared response budget. The product test uses the two actual broader ranges and performs no additional model attempts.
