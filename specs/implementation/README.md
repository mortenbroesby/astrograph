# Implementation

The first planned component locates named TypeScript function declarations. Its source ranges must recover the exact declaration from the file, including when multibyte characters precede it or two declarations share a line.

The parser and index design are open. As components take shape, document their ownership, dependencies, and invariants here. Link to the [decision log](../architecture/adrs.md) for choices that affect other components.
