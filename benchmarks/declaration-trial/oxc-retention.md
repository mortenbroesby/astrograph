# Oxc replacement evidence

The declaration migration uses per-language Tree-sitter registration to browse and open current source. Keep Oxc for comment-aware lexical evidence, syntax validation and verified JavaScript and TypeScript relationships until a replacement preserves the results below. [Declaration migration PR](https://github.com/mortenbroesby/astrograph/pull/543)

The prototype results here are local. The declaration correction was tested from `cf2b1a0c0075470b50bb22a46e283b04f3db1800`. The classifier, lexical selector, and import destination experiments used disposable builds. The hosted runs attached to the declaration PR qualify their own submitted revisions.

## Declaration parsing and filename routing

The local grammar classifier matched pinned Oxc file eligibility, JavaScript versus TypeScript mode, and declaration cache key bytes on 810 paths. The matrix covered mixed-case filenames, CommonJS, ESM, JSX, TypeScript definition files including asset declarations, Unicode paths and unavailable or unsupported suffixes.

A CLI and MCP upgrade replay used identical UTF-8 CRLF source in eight differently named files. Four files resolved to the declaration, including `asset.D.CSS.TS`. The other four correctly kept partial coverage. Scan-only, cold and warm responses matched. The changed cache namespace preserved seven previous rows, inserted seven new rows and reused all eight lookups after restart. A separate lexical cache replay also rebuilt once because its namespace hashes search source and the lockfile. The result bytes matched and the previous row remained available.

A private locked build removed the unused direct `oxc_ast_visit` dependency. The crate remains transitively required by `oxc_semantic`. The candidate with local dialect ownership and the direct dependency removed passed 51 Rust tests.

## Lexical evidence and syntax fallback

The combined prototype obtained comments from the registered parser's existing validity walk. Thirteen original CLI and MCP cases and all seven archived source-label observations matched. The uppercase `.TS` control retained the original lexical fallback. Identical bytes under lowercase `.ts` selected the implementation. [Archived excerpt fixture](../../openspec/changes/archive/2026-12-06-select-complete-search-evidence/cases.json)

A 33-case tail-syntax comparison exposed five result changes in JavaScript. For each row, Oxc returned the original excerpt at lines 1–12, bytes `0..338`. Tree-sitter returned the implementation at lines 16–19, bytes `344..464`. CLI and MCP agreed within each build. Both results had exact source bytes. The Tree-sitter grammar accepted these inputs without an error node.

| Appended source | Why the candidate selected a different excerpt |
| --- | --- |
| `import value from "local" with { type: "json", type: "text" };` | Duplicate import attribute keys appeared as two ordinary pairs. |
| `if (ready) using value = open();` | A resource declaration appeared as the direct consequence of an if statement. |
| `switch (mode) { case 1: using value = open(); break; }` | A resource declaration appeared directly under a switch case. |
| `label: using value = open();` | A resource declaration appeared directly under a label. |
| U+2060 WORD JOINER followed by `const joiner = 1;` | The grammar skipped the three bytes before the declaration token. |

The controls with a block-bodied if, a using binding in a for-of header, and the same character inside a string or comment kept the baseline excerpt. Preserve those controls when testing a correction.

To reconstruct the fixture, join the following 20 lines with CRLF and add the final CRLF. Append a blank CRLF line, one suffix above, and one CRLF. Use a lowercase `.js` filename. Run CLI or MCP lexical search for `state hydration finish listeners` with three results, a 4,000-byte response limit and disk cache disabled.

```js
// café 梨 🎛
const options = {
/**
 * state hydration finish listeners options
 * state hydration finish listeners options
 * state hydration finish listeners options
 * state hydration finish listeners options
 * state hydration finish listeners options
 * state hydration finish listeners options
 */
  enabled: true
}



function notify() {
    state = current()
    hydrated = true
    finishHydrationListeners.forEach(cb => cb(state))
}
```

The next prototype added lexical checks for duplicate attribute keys, unbraced resource declarations and word joiners skipped between tokens. It matched 51 of 52 expanded CLI and MCP cases, including all five original failures. Distinct lone surrogates remained distinct keys. The remaining duplicate-key case uses different spellings of the same lone UTF-16 surrogate.

```js
import value from "local" with { "\uD800": "x", "\ud800": "y" };
```

Append that suffix to the same fixture. Oxc returns lines 1–12, bytes `0..338`. The guarded Tree-sitter prototype still returns lines 16–19, bytes `344..464`.

On two pinned Zustand queries with equal MCP results, the guarded prototype measured paired median latency increases of 2.58 ms for migration implementation and 2.46 ms for hydration behavior. Both arms were locked Intel macOS release builds. The comparison used persistent MCP, disk cache disabled, four warmup pairs and 24 alternating measured pairs. This measures those two queries on one host.

## Imports and verified relationships

| Oxc use | Replacement evidence and required behavior |
| --- | --- |
| Browse the destination of a named TypeScript import | A Tree-sitter-only destination prototype matched 19 public fixtures, including an edited export, declarations for asset imports, and exact UTF-8 CRLF spans. At 501 exports, median persistent MCP latency was 3.13 ms with Oxc and 10.40 ms with the prototype. The 1-export and 21-export controls were within 0.3 ms. Each result had 24 alternating pairs with full response equality. In a separate instrumented build, parsing and validation accounted for 3.846 ms and 1.984 ms at 501 exports. A faster top-level scan alone would leave the main costs. |
| Resolve the import active at a TSX use site | The original Tree-sitter implementation missed the active import when a sibling component shadowed the name and when an unrelated object used the same property name. Oxc returned the exact destinations. Keep both cases, the four real demo links, the four abstentions and the persistent retarget control. [Matched binding trial](oxc-bindings.md) |
| Return the verified object and callable member | A factory returned `{ act: execute }` when an outer and an inner function had the same name. The proof selected the inner function at bytes `90..129`. A same-size edit with restored mtime added `execute = replacement;` in its scope. The factory return remained exact at bytes `157..181`; the callable member target disappeared. Check both direct import continuation and source ranges for the TSX handler. [Public continuation tests](../../tests/test_control_source_continuation.py) |
| Report references, callers, paths and impact | A same-size edit replaced a comment with `known = String;` above a caller. The TypeScript 5.9.3 compiler still resolved the same symbol at the call. Astrograph kept the exact reference at bytes `108..113`. The verified caller and impact counts went from one to zero, and the route changed from verified to incomplete. CLI and MCP matched where both routes exist. A replacement needs the write-aware callable decision in addition to lexical identity. [Call hierarchy tests](../../tests/test_call_hierarchy.py) · [References](../../tests/test_semantic_references.py) · [Call paths](../../tests/test_verified_call_path.py) · [Impact](../../tests/test_verified_call_impact.py) |

The import timing compares two local Intel release builds with requests to a file exporting distinct trivial functions followed by the one imported function. It establishes a regression for that workload. The binding and write probes establish specific behaviors a replacement needs to reproduce. Repeat them on the merged declaration revision and the exact proposed replacement before adopting another parser for any retained path.
