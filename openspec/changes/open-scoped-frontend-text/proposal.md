## Why

Scoped lexical search can find frontend documentation and configuration text. A direct range read can reject the same file, preventing the result from being reopened as exact current evidence. Both adapters reproduced this gap on the same CRLF Markdown fixture.

## What changes

- Let callers pass an explicit checkout-relative include scope to a range read.
- Apply the same glob semantics as lexical search, the existing eligibility checks and the existing response limits.

## Capabilities

- Modify `source-range` to support an explicitly scoped text handoff.
