## Why

[The Cart example](https://github.com/mortenbroesby/astrograph/issues/964) shows a missing handler in all four JS-family dialects. Moving an arrow function from a module binding to a class field hides its definition.

## What Changes

- Share the callable initializer walk across variable bindings and direct class fields.
- Expose direct callable fields in named top-level classes through existing outlines, declaration discovery and selections.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `file-outline` includes callable JS-family class fields with source ranges and owners.

## Impact

JS, JSX, TS and TSX declaration records, cache identity, tests and guides change. No semantic caller edges, CLI flags or dependencies change.
