## Context

The public hierarchy verifies direct calls. A function can also be passed as a callback or stored as a value. In [pinned Express](https://github.com/expressjs/express/blob/1faf228935aa0a13111f92c28ee795be64ce3f0f/lib/application.js#L171), `logerror` is used as the receiver of `.bind()` at line 171 and is declared at line 645. The checked source blob is `ebb30b51b3d6e84d33288251d11ab92d8462c181`. The current direct caller request correctly returns zero and lexical occurrence search returns excerpts spanning both positions.

## Decisions

- Resolve the selected named function on current source using the existing path and name selection and binding checks. Reuse Oxc's resolved references for its binding. For a relative named import, link the importer binding to the same exported declaration before enumerating its identifier uses.
- Include direct calls and other identifier uses of the selected binding. A separate local alias binding stays outside the returned symbol's direct references. The alias initializer can itself be a reference. Ignore unrelated properties, declaration occurrences and shadowed names.
- Return the target identity and exact reference excerpts with checkout-relative coordinates. An imported use carries the verified import evidence needed to connect its local spelling to the selected export. Keep the payload source-ordered within each file.
- Share analysis and response construction between CLI and MCP. Honor existing checkout eligibility and scan bounds. Bound response construction before retaining oversized rows, and expose when a result covers only part of the supported search.
- Keep the installed client allowlist and the frozen stdio schema check in the implementation scope. Preserve the existing direct call and plain range observations.

## Source oracles

On Express, select `lib/application.js::logerror#function`, verify the exact `logerror` identifier use at line 171 and open it through the current range reader. Preserve the zero-direct-call result.

Use an original linked-worktree fixture for a direct named import, an explicitly renamed import, a callback use and a shadowed name. Retarget the import to a peer function with the same spelling and reread it in the same server. Independently label the original, edited and wrong-target source positions before implementation.

## Scope

The initial result covers supported JavaScript and TypeScript named function bindings and direct relative imports. Reexports, dynamic properties, local alias chains, other languages, rename execution and transitive impact belong to later slices. Comparative measurement stays in the existing qualification queue.
