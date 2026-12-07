## Why

An agent often knows part of a symbol name before it knows the spelling or file. The same fixture returns exact TypeScript and Python declaration hits for `createInvoiceExporter` and `create_invoice_exporter`, while `InvoiceExporter` and `invoice exporter` return no declaration hits through CLI or MCP. Word and partial-name discovery is an open feature-set gap against the ranked symbol route in the competitive inventory.

## What changes

- Add an explicit ranked symbol search mode to both existing search adapters.
- Reuse the registered declaration extraction and return exact current source with distinct owner and location information.
- Rank exact names first and normalize identifier words for ordered token and prefix matches. Disclose coverage and evidence omitted under limits.
- Retain the current exact-name and default lexical workflows.

## Capabilities

### Modified capabilities

- `exact-declaration`: Add ranked symbol discovery alongside exact source retrieval.

## Impact

Shared declaration lookup, CLI and MCP search routing, tool schema, response metadata, targeted worktree fixtures and user documentation. The language scope is the existing TypeScript and Python declarations.
