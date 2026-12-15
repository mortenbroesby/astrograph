# Area 5 · Which function does this caller reach now?

**Decision.** Keep Astrograph's verified call edges and current-source
checks. Fix one misleading coverage result first. A valid call through a
forwarding module made coverage partial for an unrelated namesake.
Also make the import behind a renamed call easier to cite. See the
[relationship roadmap](../../engineering/backlog/174.md#relationship-roadmap).

## What changed when checkout switched prices?

The two `quote` functions return 17 and 41. Only the import changes in
the first edit. Only the forwarding module changes in the second. The
call expressions stay the same. Independent execution with Node 22.23.1
confirmed these results in caller order.

| Current checkout | direct | checkout via price | reader via barrel |
| --- | --- | --- | --- |
| Original | domestic 17 | domestic 17 | domestic 17 |
| Redirect checkout | domestic 17 | international 41 | domestic 17 |
| Then redirect barrel | domestic 17 | international 41 | international 41 |

- **Astrograph 2.4.0** returned all three correct caller, site and
  destination triples at every observation, including immediately after
  each save. Impact included the import and re-export for reader. For
  direct and checkout, use bound references to show the actual import.
  For example, after the first edit, checkout line 3 still calls
  `price()`. Line 2 now imports international's `quote` as price.
  Returning the old 17 here fails even with the right caller and line.
- **jCodeMunch 1.108.543** located direct at line 3 and suggested
  checkout by text without a call line. Immediately after the first
  edit it still associated checkout with domestic. Explicit indexing
  corrected that association. Reader never appeared in the incoming
  hierarchy, even after refreshing the forwarding edit. This extends
  [S3](scenarios.md#s3) with a different fixture and version.
- **Recovery.** The comparator's references surfaced four useful files
  including barrel, which executes no call. Follow the reader import
  through barrel and check both bodies. The immediate file reads still
  showed the old import on edit one and the old export on edit two.
  Explicit indexing recovered both. Match whole logical lines here.
  The comparator normalized CRLF and omitted the final newline.
  Astrograph returned all eight files byte-for-byte throughout.

### Verdict by action

Two repetitions each, same outcomes. A correct candidate still needs
the caller, call site, active binding and body for a complete citation.

| Action | Astrograph | jCodeMunch | Decision |
| --- | --- | --- | --- |
| Identify direct callers with a site and correct destination in a one-hop view | 3/3 in all five observations | 1/3 with a call line, plus one text candidate | [One-hop lead confirmed on a second fixture](#independent-one-hop-confirmation) |
| Cite all three chains from public responses on prepared and explicitly refreshed states | 3/3 by combining impact and references | 3/3 by inspecting the files | Parity for logical source evidence |
| Cite current chains immediately after either edit | 3/3 | 2/3 using file evidence | The edited binding requires recovery on the comparator route |
| Repeat with a known changed path and explicit refresh allowed | Already current | 3/3 after targeted reread within the cap | Parity for the recovered task |
| Prove arbitrary callbacks or repository-wide absence | Partial coverage | Candidate results cannot prove absence | Unresolved, preserve unknowns |

The property in note returns the string `quote()`. The callback parameter
in invoke can reach either function when passed one at runtime. Neither
justifies a fixed edge. Neither hierarchy added those callers. Independent
checks rejected 45 mutations across the three states, swapping targets,
changing caller IDs or bodies, shifting the call by a byte or removing
the import. A verified row
does not make the entire search complete.

## Why did the unused function get partial coverage?

Repeat with just domestic, international, barrel and reader. Ask for
incoming impact at depth one for each destination. In two fresh runs
domestic had one verified caller with supported-subset coverage.
International had zero callers and **one unresolved relationship**.
The only call is already accounted for. The following controls isolate
the trigger. Counts are unresolved relationships for domestic / international.

| Files alongside the two definitions | Counts |
| --- | --- |
| None, direct alone, checkout alone or barrel alone | 0 / 0 |
| Reader with a valid barrel | 0 / 1 |
| Reader with barrel missing | 2 / 2 |
| All three callers and barrel | 0 / 1 |
| Add either note or unknown to that last case | 1 / 2 |
| Add both | 2 / 3 |

The last two rows explain why making every empty result complete would
be unsafe. [Impact analysis](../../src/call_impact.rs) follows forwarding
exports for the requested destinations in `forward_imports`.
`index_with_destinations` also counts unresolved edges outside that set.
This is a plausible explanation to test. The public reproduction proves
the asymmetry. It does not show a missing positive caller.
Today, check references for both namesakes and inspect the forwarding
statement before concluding that a particular caller goes elsewhere.

## Repeat the investigation

Use [Area 4's installed binaries and isolation](budgets.md#repeat-the-investigation).
The Astrograph build at b9d36d9c has unchanged product sources and lockfile
through [#782](https://github.com/mortenbroesby/astrograph/pull/782).
Use the matching [published relationship guide](https://github.com/jgravelle/jcodemunch-mcp/blob/6c3fe3ec968368f079335d10307df2192c425738/USER_GUIDE.md?plain=1#L718).
Public operations only. Raw captures stay private.

Generate a fresh Git root with these original TypeScript files under the
repository licence. Each starts with `// ø` on line 1. Append the indicated
lines with UTF-8 CRLF throughout, including the last line. The text below
is the complete remainder of each file.

| File | Line 2 | Line 3 | Line 4 |
| --- | --- | --- | --- |
| domestic.ts | `export function quote() { return 17; }` | | |
| international.ts | `export function quote() { return 41; }` | | |
| direct.ts | `import { quote } from "./domestic.ts";` | `export function direct() { return quote(); }` | |
| checkout.ts | `import { quote as price } from "./domestic.ts";` | `export function checkout() { return price(); }` | |
| barrel.ts | `export { quote } from "./domestic.ts";` | | |
| reader.ts | `import { quote } from "./barrel.ts";` | `export function reader() { return quote(); }` | |
| note.ts | `// quote()` | `const box = { quote: () => "quote()" };` | `export function note() { return box.quote(); }` |
| unknown.ts | `export function invoke(quote: () => number) { return quote(); }` | | |

1. Commit the original. Replace domestic with international in checkout,
   then in barrel, retaining the first edit. Reserve the last state until
   the end. SHA-256 prefixes of sorted UTF-8 path + NUL + contents
   concatenations are `17b62510215584be`, `5711ec2f50d5f64c` and
   `40a6c561d760f3ec`. Import each state in a separate Node process and
   call each export, passing each quote in turn to invoke.
2. Freeze the table before retrieval. The line 3 call spans are [81,88)
   in direct, [92,99) then [97,104) in checkout and [79,86) in reader.
   Both declaration excerpts start at `function` and span [14,45) on line 2.
   Verify the path even when every coordinate agrees. Require the exact
   binding chain. Reject an import alone or a guess from matching text.
3. Reverse product order on repetition two. Keep a persistent MCP process
   per product and fresh roots per history. Prepare explicitly. For each
   save run immediately with ordinary settings, then prepare explicitly
   again and repeat. Keep refresh on read enabled, AI and network off.
   The observed stale results are specific to this sequence.
4. Given the two definition paths and name, request depth-one
   `find_call_impact` on both Astrograph symbol IDs, then `find_references`
   on both, domestic first. With jCodeMunch use JSON via `order`,
   `search_symbols` for quote (ten results), select by definition path,
   `get_call_hierarchy` for callers at depth one on each and
   `find_references` for quote. Audit the eight files in table order in
   both products using full line ranges with `read_source` or
   `get_file_content`. The known inventory earns no discovery credit.

## Complete response costs

Per observation allow 16 public calls, 65,536 reply bytes and 90 seconds.
Sum JSON-RPC replies including envelope and final LF. The first columns
include discovery. The audit includes all previous calls in that row.
Times are summed milliseconds in repetition order. No timing, token,
billing or agent outcome claim.

| Observation | Hierarchy bytes | Through references, 4 calls | Through audit, 12 calls | Audit total ms |
| --- | ---: | ---: | ---: | --- |
| Astrograph base | 5,313 | 9,052 | 11,416 | 47.9 / 45.2 |
| Immediate alias | 5,325 | 9,071 | 11,443 | 20.3 / 22.4 |
| Refreshed alias | 5,325 | 9,071 | 11,443 | 24.1 / 25.5 |
| Immediate barrel | 5,340 | 9,091 | 11,468 | 22.2 / 19.3 |
| Refreshed barrel | 5,340 | 9,091 | 11,468 | 22.5 / 22.3 |
| jCodeMunch base | 3,067 | 3,779 | 6,769 | 1387.4 / 1124.4 |
| Immediate alias | 3,259 | 3,972 | 6,964 | 79.5 / 86.0 |
| Refreshed alias | 3,573 | 4,291 | 7,288 | 107.1 / 103.5 |
| Immediate barrel | 3,265 | 3,983 | 6,980 | 87.4 / 90.4 |
| Refreshed barrel | 3,265 | 3,988 | 6,990 | 105.5 / 107.4 |

- Astrograph's two impact calls supply the three triples. The first
  complete positive citations arrive by call three on base (7,724 bytes)
  and call four after each edit. The comparator's three discovery calls
  need source verification. In the complete audit the first six file
  reads supply the positive chains by call ten on current snapshots.
  The last two test exclusions.
- Counting a stale comparator audit, indexing and a full retry as one
  attempt takes 25 calls, beyond the cap. The two totals are 15,149 and 14,880 bytes.
  A separate two-run challenge kept the failed attempt, reindexed, then
  reread only the known changed file. This worked in 14 calls for alias
  (6,964 + 897 + 416 = 8,277 bytes, 299/370 ms) and barrel
  (7,288 + 910 + 326 = 8,524 bytes, 317/413 ms). The latter history
  omitted the earlier full retry. Neither recovery reran the hierarchy.
  Reuse requires independent knowledge that the other seven files
  stayed unchanged.
- Setup outside each prepared task included initialization and actual
  tool lists (15 tools, 153 + 18,183 bytes versus six controls,
  1,183 + 4,700). Initial setup including preparation took 49.2/49.5 ms
  versus 1,431.9/1,045.2 ms. Astrograph CLI preparation added 112 bytes
  each time, 32.8–36.7 ms on refresh. Local comparator indexing added
  1,357/1,356 bytes initially and 897 then 910 on refresh, 78.3–90.1 ms
  for those refreshes. An initial harness request omitted the required
  repository argument and failed validation before any edge query ran.
  The measured runs started from fresh roots.
- Including setup, explicit refreshes and audits, Astrograph used 62
  MCP requests and three CLI preparations per history (75,910 bytes).
  jCodeMunch used 65 MCP requests (44,038/44,037 bytes). These totals span
  five observations and include different amounts of source evidence.

## Independent one-hop confirmation

The second shipping edit reused the original checkout. Before accepting
a lead, freeze a new freight fixture with different directories, names,
values and import lengths. Predict all three correct caller, site and
destination triples for Astrograph and at least one missing triple for
jCodeMunch at every observation. Withdraw the lead on a contradictory
run, false verified edge or failed control. Reuse the pinned versions,
protocol and budgets above, including the separate source audit.

Generate the eight original files from the table in order, preserving
CRLF, replacing the first line with `// æ`, and changing the following.

- Move the two definitions to `rates/north.ts` and `rates/south.ts`.
  Replace quote with weigh throughout and 17 and 41 with 53 and 89.
- Put the callers in `app/yard.ts`, `app/dock.ts` and `app/bridge.ts`,
  naming each function after its file. Yard and dock import from
  `../rates/north.ts`. Dock aliases weigh as tally. Bridge imports from
  `../gate.ts`, which re-exports from `./rates/north.ts`.
- Use `other.ts` with other and scale in place of note and box, then
  `choose.ts` with choose in place of invoke. Change north to south in
  dock, then in gate. With the same digest recipe the three prefixes
  are `442e49a83ce4c021`, `a0da025c83f9f346` and `4e8f116522c6825f`.

Independent Node execution in yard, dock, bridge order returned
53/53/53, 53/89/53 and 53/89/89. All 54 altered answers failed grading.
In both repetitions Astrograph returned **3/3** with correct line 3
sites and current destinations. Coverage remained partial. jCodeMunch
returned **1/3** with a site. Dock was a text candidate without a call
line and still pointed north immediately after its edit. Bridge was
absent even after refresh. Neither view assigned a fixed edge to other
or choose. This confirms the one-hop lead on these two fixtures only.

| Stage | Astrograph hierarchy / audit bytes | jCodeMunch hierarchy / audit bytes | Astrograph audit ms | jCodeMunch audit ms |
| --- | ---: | ---: | ---: | ---: |
| Original | 5,342 / 11,482 | 3,073 / 6,798 | 66.3 / 67.1 | 2628.6 / 2244.7 |
| Dock edit | 5,343 / 11,487 | 3,268 / 6,996 | 26.6 / 55.0 | 184.5 / 214.3 |
| Dock refreshed | 5,343 / 11,487 | 3,582 / 7,310 | 33.9 / 52.6 | 236.8 / 205.7 |
| Gate edit | 5,343 / 11,487 | 3,274 / 7,002 | 31.3 / 46.4 | 190.3 / 222.8 |
| Gate refreshed | 5,343 / 11,487 | 3,274 / 7,002 | 29.9 / 29.6 | 225.2 / 216.5 |

The hierarchy costs two or three calls respectively. Each audit total
includes that work in twelve calls. Add initialization and listing
(18,336 / 5,883 bytes) and preparation (112 / 1,360 bytes). Subsequent
preparations cost 112 each versus 897 then 908. The comparator file
audit returned the previous dock or gate line immediately after each
save. Each refreshed audit supplied all current logical lines. Combining
the stale audit, indexing and full retry would take 25 calls, outside
the 16-call cap. The shorter shipping recovery was not rerun here.

## Compiler evidence is a separate task

Reused the [eShop project, edits and independent compiler controls](../../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/stories/dotnet-project-binding.md)
at [f75cb1d7](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd)
(MIT, private checkout). The source is from that archive, with a local
fixture commit. The original build succeeds. Replacing the global
namespace import with the CatalogOptions alias gives CS1061 on the
unchanged call. Neither endpoint text alone detects this.

**Verdict.** Astrograph verifies the original call and refuses the
cross-checkout record. Its matching edited preparation correctly reports
partial coverage. The comparator's original reference after SCIP import
fails source verification. It labels a row in `src/HybridApp/MauiProgram.cs`
compiler-verified. That file lacks `MapCatalogApi`. No cause inferred.
A zero count on the edited version alone cannot establish a broken binding.

For each pass request references for MapCatalogApi and reopen the same
three lines under `src/Catalog.API`. Check `Apis/CatalogApi.cs` line 13
[380,393), `Program.cs` line 26 [748,761) and `GlobalUsings.cs` line 3.
Use the declaration ID and absolute prepared record for Astrograph
(4,000-byte reference limit), identifier for jCodeMunch. The independent
source check of the reported wrong path is outside the product calls.

| Four calls including line reads | Result in both repetitions | Reply bytes | Total ms |
| --- | --- | ---: | --- |
| Astrograph original | One exact prepared site | 1,522 | 489 / 191 |
| Edited root, original record | Unavailable, no sites | 1,128 | 24 / 19 |
| Edited root, edited record | Partial, no sites | 1,380 | 410 / 175 |
| Original revisited | Same prepared site | 1,522 | 194 / 181 |
| jCodeMunch original before import | Zero rows | 1,231 | 196 / 196 |
| After importing original SCIP | Wrong file | 1,413 | 303 / 358 |
| Edited root, ordinary indexing | Zero rows | 1,259 | 199 / 248 |
| Original revisited | Same wrong file | 1,413 | 258 / 313 |
| Separate edited index before import | Zero rows | 1,259 | 299 / 323 |
| After importing edited SCIP | Zero rows | 1,259 | 469 / 446 |

Charge preparation separately. These runs used the existing
[compiler receipts](../../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md#equivalent-questions-and-different-evidence)
for SDK 11.0.101 and scip-dotnet 0.2.14. Restore took 50.9 s, original
and edited preparations 173.8 and 185.4 s including SCIP, excluding image
construction. Artifact SHA-256 prefixes are `3406781647aea7d5` and
`634d913533e4d116`. No compiler rerun or timing comparison.

- Start fresh servers for original, edited and original again. Astrograph
  initialization and listing cost 18,336 bytes each. Declaration preparation
  added 112 each (207–1,350 ms), independent of the compiler records.
- Comparator startup and listing used 5,883 bytes before import and 5,891
  after import in the affected sessions. Indexing the original, edit and
  original again returned 4,244, 3,945/3,944 and 474 bytes (971–5,758 ms).
  In a separate fresh home the edited index returned 4,242 bytes
  (5,829–6,102 ms). Run `import-scip` against the matching repository
  then restart before querying. CLI stdout added 398 bytes and
  1,059/1,054 ms for original, 427 bytes and 1,547/2,113 ms for edited.
  These observations cover this reference operation only.
