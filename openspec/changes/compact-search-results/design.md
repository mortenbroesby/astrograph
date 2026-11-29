## Context

Astrograph sends a JSON hit array inside the first MCP text item. Coverage and truncation are in the outer result. Repeated keys and JSON escaping both contribute to the wire size.

## Goals / Non-Goals

Start with the repeated hit rows of search_code. Preserve JSON clients, source bytes, handles, order, coverage and truncation.

## Decisions

Use the published MUNCH/1 envelope and generic gen1 table schema. Decoding the first compact text item yields an object with a hits array equivalent to the JSON text array. Keep human-readable notices and structured coverage in the MCP envelope. Omitted format and json select the current representation. Explicit compact selects MUNCH for representable results. Auto compares serialized envelopes for identical rows and selects MUNCH at 15 percent byte savings. Re-evaluate encoding and size when dropping a row to satisfy the existing budget. Fall back to JSON for shapes that cannot be represented losslessly and document that compatibility choice. [Pinned upstream specification](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/SPEC_MUNCH.md)

## Risks / Trade-offs

Byte savings are a cheap dispatch signal. Count tokens separately with a named tokenizer over actual tool text and record the cost of the additional schema. Test upstream decoding of excerpts containing quoting, line breaks, Unicode and blank lines. Never truncate an excerpt merely to make its encoding round-trip. Use a JSON fallback at the protocol minimum if the compact envelope cannot fit. Record session cost only in paired correctly cited answers.
