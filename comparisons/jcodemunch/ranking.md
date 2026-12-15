# Area 3 · Search ranking and ambiguity

**Goal.** Can a developer cite the implementation within the first one,
three or five results? When the question admits several interpretations,
can they see what is missing and recover the right declaration?

**Decision.** Prioritize the two excerpt boundary misses. In the 15 framework
lookups Astrograph found an eligible file 14 times but returned the required
lines only seven times. For TypeScript, preserve explicit ambiguity and
give developers a way to narrow by verified owner. Keep the existing
lexical route for overload bodies.

[Measured attempts](ranking-attempts.md) · [Roadmap R7–R10](../../engineering/backlog/174.md#search-roadmap) · [Area 2 owner recovery](identity.md)

## Which questions reached the evidence?

These are distinct questions per run. Both repetitions produced the same
ranks. A match needs at least one independently labelled source span.

| Installed route | First result | First three | First five | Eligible path in five |
| --- | ---: | ---: | ---: | ---: |
| Astrograph 2.4.0 lexical excerpts | 5/15 | 7/15 | 7/15 | 14/15 |
| jCodeMunch 1.108.543 symbol search and source | 3/15 | 5/15 | 6/15 | 10/15 |

The prediction that three results suffice for every question failed for
both. At depth five both found five answers. Astrograph alone found
Express routing and request/response. jCodeMunch alone found Express
middleware. Neither found the other seven. The tools use different routes
and these are known development cases. There is no general winner.

The [earlier FastAPI miss](../../benchmarks/jcodemunch-matched/implementation-lookup.md)
has changed. For `error exception`, Astrograph now returns
`fastapi/exception_handlers.py` lines 20–26 at rank two, including the
labelled return at 23. The first file still lacks the required span.
Keep that case as a passing control.

## Recover a missing passage

For `middleware`, inspect the following ranges with `read_source`.
These are follow-up calls. The original ranks stay unchanged.

| Pinned repository | What Astrograph gave the developer | What to read next |
| --- | --- | --- |
| Express | Fourth excerpt, `lib/router/index.js` lines 469–480 | Lines 481–486 contain the registration at 483 |
| Gin | First excerpt, `gin.go` lines 301–312 | Lines 313–318 include the middleware installation at 313 |

We requested the next six lines after each of five excerpts for all 15
questions. Each repetition recovered exactly those two additional questions.
In rank order, reaching the Express anchor took four additional calls
and 1,574 reply bytes. Gin took one and 346 bytes. We replayed these reads
in a separate server with another 18,336 bytes of initialization and tool
listing per repository. Nine of 75 requests per run were unresolved.
Automatically expanding all five results would add work even on successes.

The [lexical search](../../src/search.rs) scores blocks of 12 lines and
can refine their boundaries. These two selected blocks ended just before
the evidence. The experiment establishes the cutoff, without proving a
particular scoring change will help other projects.

## Which declaration did we get?

Two original TypeScript repositories tested the same decisions with different
identifiers. The reserved repository also moved files under a directory and
reversed creation order. Neither tool was tuned. Each table entry is the
first rank that contained the required source in both repositories and runs.
A dash means no credit through five. The first three questions reuse the
same short name query. They are separate grading rules for that one list.

| Required evidence | Astrograph symbols | jCodeMunch symbols |
| --- | ---: | ---: |
| Only the function returning 5 in f.ts | — | — |
| Either the e.ts or f.ts implementation | 5 | — |
| The requested class method returning 9, excluding Mock | — | 1 |
| The executable convert body, excluding signatures | 3 | 1 |

**Same-name candidates.** Astrograph returned a.ts through e.ts, reported
nine matches and indicated that hits were omitted. The comparator showed
two qualified methods and a.ts through c.ts. It reported five results
without a total in this reply. Neither claimed a single answer. At limit
ten both exposed eight exact declarations and one longer preview name.
The bare query contains no information that would justify preferring f.ts.

**When a path is known**, supply the bare name in Astrograph symbols mode
with `include` set to `f.ts` or `lib/f.ts`. This returned the one correct
body. Scoping to `owners.ts` instead returned both methods. Named lookup
reported ambiguity and the outline identified the correct class at line
five. Comparator search restricted to that file returned both qualified
names. Without the path, the comparator reached the requested owner
at rank one in these fixtures. Astrograph's dotted queries
`Invoice.computeFee` and `Flight.reserveSeat` returned zero. Widening to ten
and checking the outline recovers the evidence. The [name comparison](../../src/declarations.rs)
uses the declaration name and breaks equal ranks by path and byte position.
It cannot distinguish the owner from the bare name alone.

**When the question asks what runs**, try Astrograph lexical search for
`convert`. At limit one it returned the implementation at line three.
Symbol mode at limit one returned the signature at line one and reported
two omitted matches. At limit three it supplied both signatures and the
body. Named lookup reported all three as ambiguous. The comparator returned
the implementation. A single executable body cannot establish the complete
public overload contract. Preserve the [existing implementation check](../../src/search.rs)
and the choice of route.

## Repeat the investigation

- Use the three [pinned framework checkouts](../../benchmarks/jcodemunch-matched/README.md)
  with LF and the five queries in [attempt order](ranking-attempts.md#ranked-results).
  Keep the existing [anchor alternatives](../../benchmarks/jcodemunch-matched/anchors.json).
  Some are calls or return statements. The framework score measures evidence
  for the implementation question. The TypeScript tests separately require
  the correct declaration or executable body.
- Use the [Area 1 Astrograph binary and isolation settings](indexing.md#repeat-the-check).
  The product tree was unchanged through #777. Install
  [jCodeMunch 1.108.543](https://pypi.org/project/jcodemunch-mcp/1.108.543/)
  in a separate Python 3.13 environment. Follow the [matching public tool guide](https://github.com/jgravelle/jcodemunch-mcp/blob/6c3fe3ec968368f079335d10307df2192c425738/USER_GUIDE.md#L700).
  Both runs used network denial, fresh homes and caches, disabled AI summaries,
  15 Astrograph tools and six comparator controls including `order`.
  Preserve local indexing with refresh on read. Verify the advertised tools
  in each process. Keep raw replies and framework source private.
- Run twice, reversing tool order. Prepare each comparator index with local
  identity and the default 2,000-file ceiling. Issue the first query once
  for warm-up. Start a fresh MCP server per scored query. Request five
  JSON results from `search_code` or `search_symbols`. Expand comparator
  results in order using verified `get_symbol_source`. Grade prefixes of
  the same list. Stop charging at the first qualifying answer or exhaustion.
  Cap each lookup at six public calls, 512 KiB complete replies and 90 seconds.
  Record preparation separately. This changes version, encoding and expansion
  depth from the 1.108.473 series. Keep the historical scores unchanged.
- Verify every credited excerpt against checkout bytes, path and coordinates.
  Require the complete non-whitespace portion of a labelled line range.
  Reject a matching path with unrelated code or a shifted span. Five
  comparator views per FastAPI run were bounded and did not establish
  the required anchors. Neither truncated views nor path matches alone
  receive credit. Repeat the direct diagnostics after the primary runs.
- Use the fixture recipe below for symbols mode. Grade actual method or
  function bytes, allowing omission of an outer export modifier. The valid
  alternative rule admits return 4 or 5 only for the second question.
  For ambiguity require visible alternatives or an explicit warning. Score
  omissions separately. Observe overloads and same-name methods with
  `find_declaration` and `outline_file` or scoped symbol search. No speed,
  billing or agent outcome claim follows from these trials.

### Original TypeScript fixtures

Written for this repository under its license. Use UTF-8, CRLF and a final
newline in every file. For development use `computeFee` and `Invoice`.
For the reserved set use `reserveSeat` and `Flight`. Substitute NAME and OWNER
below. No external files are required.

- Create a.ts through f.ts with first line `// ø` and second line
  `export function NAME() { return N; }` with N from 0 to 5 in order.
- In preview.ts write `export function NAMEPreview() { return 8; }`.
- In owners.ts and contract.ts write the respective blocks below.
  In the reserved set move a.ts through f.ts and contract.ts into lib/
  and create the files in reverse order. Verify the Git trees before use.
  Development is `e5e920f07e7a4ee2d3b1b7ef41ceeb80a2713dcb` and the
  reserved tree is `f8f978ad4da6861c1fb75c938d49a8a67cc59547`.

```typescript
class Mock {
  NAME() { return 8; }
}
class OWNER {
  NAME() { return 9; }
}
```

```typescript
export function convert(x: string): string;
export function convert(x: number): number;
export function convert(x: any) { return x; }
```
