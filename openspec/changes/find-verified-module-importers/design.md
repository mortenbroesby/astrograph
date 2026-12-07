## Context

The existing import operation verifies a selected local binding in a known importing file. Reference search starts from one function and returns matching identifier uses. A module-level incoming view starts from a known target path and verifies eligible import edges, including unused bindings.

## Decisions

Use the registered checked parser to examine top-level static relative named import statements in eligible TS and TSX files. Resolve each relevant statement through the existing direct file rules, including checked configuration and refusal of ambiguous destinations. Reuse shared discovery, ignore, source containment and analysis bounds. Attribute an edge only when the resolved file identity equals the selected current target. Keep the exact quoted specifier evidence and return one row per importing statement in path and byte order.

Report checked scope, unresolved resolution and response omissions. Keep package resolution, unqualified language expansion and transitive traversal as separate capabilities. Preserve the existing forward import and symbol reference routes.

## Verification

The labelled sequence has a real importer, a second unused importer with exact evidence, and a same-named decoy module. Retarget the second importer only in one linked checkout. Include an ambiguous case, textual decoys, limits and a stale-source negative. Qualify the exact candidate through both adapters before integration and replay after merge.
