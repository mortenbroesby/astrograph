# mcp-transport Specification

## Purpose

Define the MCP interface that lets installed clients retrieve checkout source through the same engine as the Astrograph CLI.

## Requirements

### Requirement: Serve existing retrieval clients through rmcp

The installed binary SHALL use the official Rust SDK when invoked with `serve --root ABS`. It SHALL expose the established schemas, argument behavior, coverage, formats, selection freshness and byte limits through the same retrieval engine as the direct CLI.

#### Scenario: Follow a local binding

- **WHEN** a client initializes and searches a checkout, reads the returned selection and follows a local import
- **THEN** the server returns the corresponding source evidence through standard MCP stdio

#### Scenario: Bound lifecycle and response size

- **WHEN** a client requests a capped result, edits source and later closes its input
- **THEN** the response obeys its budget, stale selections are identified and the process releases its worker and exits
