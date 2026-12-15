# Area 6 · Can a developer retrieve the right method?

**Decision.** Keep Astrograph's catalogue, operation-specific language
rules and checked source projections. Both products recovered Deck's
method across all eight shared suffixes. The clearest usability gap
is distinguishing an unsupported file from a genuine miss. Scope
language expansion to a demonstrated developer need. See the
[language roadmap](../../engineering/backlog/174.md#language-roadmap).

## Results by action

The question is “Which rate belongs to Deck and what does it return?”
Cabin returns 17. Deck returns 41. The two names share a file.
We required the right owner, method and original lines. Values below
are half-open byte offsets for the Deck declaration in the original file.
Astrograph supplied offsets. For jCodeMunch the reviewer derived them
from the returned source, path and lines.

| Source | Deck span and lines | Astrograph 2.4.0 | jCodeMunch 1.108.543 |
| --- | --- | --- | --- |
| JS, JSX, TS, TSX | [59,80) line 3 | Exact. Join the selection to its outline by span for the owner. | Exact with owner-qualified identifier |
| Python | [77,111) lines 6–7 | Exact with owner | Exact with owner, including internal CRLF |
| C# | [70,102) line 3 | Exact with owner and public modifier | Same |
| Rust | [92,119) line 5 | Exact inherent method with owner | Same, plus a separate trait implementation |
| Zig | [88,119) line 3 | Includes `pub` | [92,119) omits `pub `. Read line 3 for visibility. |

**Parity for the method question.** Both outlines distinguished Cabin
and Deck for each shared case. Astrograph's named lookup reported two
matches and ambiguity throughout. Its selection rows named the parents
in Python, C#, Rust and Zig. The four JS-family selections required
the outline to establish ownership. This reinforces [R3](../../engineering/backlog/174.md#retrieval-roadmap).
The Zig alternative was allowed for the body question. It would fail
a requirement to quote the full public declaration without another read.

**Visibility depends on the operation.** Astrograph found the TypeScript
alias Fare on line 4 at [84,103) but omitted it from the outline by design.
The comparator included the alias in both views. The Rust trait method
returning 99 stayed out of Astrograph's inherent methods. The comparator
returned it separately on line 6 with a Ticket-qualified ID and no outline
parent for that method. Do not assign it to Deck. These syntax checks
establish neither compilation nor caller identity.

### Outside the shared set

- **Java and Go.** Astrograph is behind for structural retrieval on these
  examples. jCodeMunch returned both Java methods and the Go function.
  Astrograph returned unsupported outlines and unresolved named lookups
  with partial coverage. File reads still recovered the exact source.
  This establishes a capability difference. It does not establish demand.
- **Vue, reserved until last.** Only jCodeMunch located rate structurally
  on line 3. Its search reported zero bytes. A verification request
  returned empty source, even with a fresh label. Searching before the
  outline in a second experiment gave the same result. Neither product
  completed selected-source retrieval. Both recovered the implementation
  by file range. This extends [N2](scenarios.md#n2) on a smaller input.
- **Markdown.** Astrograph's default read refused the file. Adding an
  explicit include recovered all 12 bytes. Comparator indexing found no
  source in the isolated root. In a separate mixed root it indexed the
  four code files, omitted Markdown and reported the file missing on read.
  No conclusion about other document tools follows.

**A complete search can still return nothing useful.** In all four
outside cases Astrograph returned zero selections with complete coverage,
even when filtered to that exact path. Coverage concerns eligible files.
Check the file outline or named lookup before treating an empty list as
evidence of absence. Use an explicit range for text. This is a guidance
gap under the [current coverage contract](../../openspec/specs/search-source-coverage/spec.md).

## Repeat the investigation

Use [Area 4's installed pins and isolation](budgets.md#repeat-the-investigation).
The Astrograph binary at b9d36d9c predates the concurrent preparation
change in [#783](https://github.com/mortenbroesby/astrograph/pull/783).
Its declaration sources and lockfile match f15809dc. Results here belong
to that installed binary. Follow the [matching public tool guide](https://github.com/jgravelle/jcodemunch-mcp/blob/6c3fe3ec968368f079335d10307df2192c425738/USER_GUIDE.md?plain=1#L694).
Keep raw replies private.

1. Generate one original `fare.EXT` per fresh Git root under this
   repository's licence. Encode UTF-8 with CRLF after every line.
   Start with `// ø` except Python (`# ø`). Append the indicated template
   twice replacing O and N with Cabin and 17, then Deck and 41. Replace
   literal `\n` with a line break. Use the same class syntax in JSX and
   TSX. This does not test embedded markup.

   | Suffix | Template |
   | --- | --- |
   | js, jsx, ts, tsx | `class O { rate() { return N; } }` |
   | py | `class O:\n    def rate(self):\n        return N` |
   | cs | `class O { public int rate() { return N; } }` |
   | rs | `struct O;\nimpl O { fn rate(&self) -> u8 { N } }` |
   | zig | `const O = struct { pub fn rate() u8 { return N; } };` |
   | java | `class O { int rate() { return N; } }` |

   Append `type Fare = number;` only in TS and
   `impl Tariff for Ticket { fn rate(&self) -> u8 { 99 } }` only in Rust.
   Go takes the standard prefix then `package fare` and
   `func rate() int { return 17 }`. Markdown contains only `ø rate 17`.
   Vue contains four lines, `<!-- ø -->`, `<script lang="ts">`,
   `function rate() { return 17; }` and `</script>`.
2. Freeze the expected spans before querying. Run each case twice in
   opposite product order. Deny network, isolate homes and caches, use
   local identity, disable AI and enable comparator refresh on read.
   Check the MCP offers (15 and six respectively). Prepare with
   Astrograph CLI or comparator folder indexing through `order`.
3. Astrograph requests the file outline, named declaration and ten
   selections for rate, then reads each handle and the whole file by
   range. Comparator requests the outline, searches symbols for rate
   with a ten-result limit, requests verified source for each matching
   identifier and reads the whole file by range. Use JSON through
   `order`. Finish TS with an additional named lookup or search for Fare.
   Count all replies, including alternative matches and refusals.
4. Limit each prepared audit to eight calls, 32 KiB and 90 seconds.
   Compare exact method bytes, allowing a leading access modifier to
   be dropped only when reported. Check full-file logical lines separately
   because comparator range reads normalize newlines. The independent
   reviewer rejected 55 substitutions including the wrong owner, shifted
   location, changed literal, clipped body and reassigned trait method.

### Receipts

Both repetitions agreed on calls and complete task reply bytes including
the JSON-RPC envelope and final LF. Each product column shows calls,
bytes and total task milliseconds in repetition order. These are directed
audits of several operations, including redundant checks. They do not
measure the fastest route, provider costs or comparative performance.

| Suffix | SHA-256 prefix | Astrograph | jCodeMunch | Comparator setup bytes |
| --- | --- | --- | --- | --- |
| js | `cb95984ecf55` | 6 · 2,523 · 20/17 | 5 · 2,990 · 898/864 | 7,117 |
| jsx | `cb95984ecf55` | 6 · 2,536 · 12/17 | 5 · 3,008 · 787/991 | 7,118 |
| ts | `c062768d3395` | 7 · 2,836 · 174/35 | 6 · 3,860 · 814/789 | 7,116/7,117 |
| tsx | `cb95984ecf55` | 6 · 2,536 · 34/33 | 5 · 2,994 · 803/864 | 7,111 |
| py | `5e45faf41936` | 6 · 2,758 · 16/17 | 5 · 3,117 · 878/767 | 7,113 |
| cs | `6bcbdb9f3786` | 6 · 2,711 · 36/52 | 5 · 3,114 · 1164/1479 | 7,113 |
| rs | `48656d48aeed` | 6 · 2,777 · 23/36 | 6 · 4,111 · 1337/1538 | 7,111 |
| zig | `9ac0460ccdf8` | 6 · 2,740 · 25/25 | 5 · 3,116 · 2179/2138 | 7,279/7,278 |
| java | `ef07ca0c136a` | 4 · 852 · 6/6 | 5 · 3,062 · 2376/2650 | 7,112/7,113 |
| go | `092e06663f04` | 4 · 810 · 7/5 | 4 · 1,628 · 2422/2447 | 7,109 |
| md | `53843c511318` | 4 · 680 · 5/10 | 0 · 0 · 0/0 | 6,027 |
| vue | `2b1c04984c4a` | 4 · 845 · 6/7 | 4 · 1,782 · 1686/1253 | 7,111 |

Setup includes initialization, actual tool list and preparation.
Astrograph used 153 + 18,183 + 112 bytes (22–61 ms total).
Comparator initialization and list used 1,183 + 4,700 bytes before the
variable index reply (884–4,845 ms total setup). Markdown's failed setup
explains the zero task calls. No retry earned primary credit.

In two supplemental mixed roots with MD, Vue, TS, Java and Go, pair a
path-filtered selection request with an explicitly included range read
for each outside case (eight calls, 2,058 bytes). For the comparator
search Vue rate then TS Fare by path and read their symbols, then try
Markdown by range (five calls, 2,114 bytes). Fare yielded the exact
19-byte alias. Vue again returned empty source.

## Contributor exercise

**One additional form, one rule, plus an ownership check.** Reuse the
[earlier private Java exercise](../../docs/declaration-support.md#adding-a-language)
at a narrower boundary. We tested the cost of recognizing an additional
form in a disposable harness. We did not register a production dialect.
The public [guide](https://github.com/jgravelle/jcodemunch-mcp/blob/6c3fe3ec968368f079335d10307df2192c425738/USER_GUIDE.md)
and [contributor instructions](https://github.com/jgravelle/jcodemunch-mcp/blob/6c3fe3ec968368f079335d10307df2192c425738/CONTRIBUTING.md)
did not establish an equivalent external rule exercise. Relative effort
is unknown. Neither grammar count nor a public contribution process
measures that effort.

1. Copy the unmodified [walker](../../src/declarations/engine.rs) into a
   disposable Rust 2024 binary as a sibling module. Its SHA-256 begins
   `1e116199947e6572`. Lock Tree-sitter 0.27.2 and
   [tree-sitter-java 0.23.5](https://crates.io/crates/tree-sitter-java/0.23.5)
   (MIT, generated C, ABI 14, no external scanner, archive SHA-256
   `0aa6cbcdc8c679b214e616fd3300da67da0e492e066df01bcf5a5921a71e90d6`).
   Run twice with Rust 1.90.0, locked offline dependencies and networking
   denied. No grammar or harness shipped.
2. Use a class container with name and body fields and a named method
   rule using name. Add only a named `constructor_declaration` rule
   using name. Reject an absent field at rule compilation. Compare the
   complete name, owner and source span before accepting each member.
3. Start with `// ø` then `class Cabin { Cabin() {} void rate() {} }`
   and its Deck equivalent on separate CRLF lines. Both methods stayed
   unchanged. The constructor count went from zero to two. With
   `void rate() {}` appended outside Cabin the parser accepted the input
   and the walker emitted an ownerless method. The harness rejected it.
   In the reserved case put Cabin inside Deck before Deck's members.
   Only Deck's direct members qualified. Nested ownership remains outside
   the exercise.
4. Challenge the guard with `class Cabin { Cabin() {} Deck() {} }`.
   The parser reported no syntax error. Both constructor candidates had
   owner Cabin. Checking just for a parent would accept the wrong name.
   Require a matching name for these ASCII cases under
   [Java SE 21 §8.8](https://docs.oracle.com/javase/specs/jls/se21/html/jls-8.html#jls-8.8).
   Both valid overloads `Cabin() {}` and `Cabin(int x) {}` survived.
   This was a syntax and source check. No Java compiler was run.

Keep eligibility and cache inputs in the [catalogue](../../src/declarations/catalogue.rs),
grammar acquisition in the [provider](../../src/declarations/provider.rs),
scope checks in the language rules and span validation in the
[projection](../../src/declarations/projection.rs). The experiment needed
no changes to traversal, storage or public adapters.

## Offline and rollback checks

- The [installed grammar record](../../specs/implementation/tree-sitter-language-expansion.md#installed-grammar-qualification)
  owns licences, ABI, scanners, patches and the prior incompatible-parser
  rebuild. We retained that evidence. On the Area 6 checkout all 18
  registration tests passed with `cargo test --locked --offline --bin astrograph declarations::registered::tests`,
  including test-only Go, invalid query, unavailable grammar and an
  unrelated lexical request.
- In two fresh offline replays add a probe declaration in each supported
  suffix alongside the four [rollback controls](../../docs/declaration-support.md#upgrade-and-rollback).
  Place inert JavaScript and Python library lookalikes at the root, a C#
  library under grammars, a highlights query under queries and a package
  manifest under node_modules/tree-sitter-typescript. Check CLI and MCP
  named lookup against disk. All eight agreed. Preparation wrote 12
  records then reused 12. This reruns installed behavior with the pinned
  binary. It does not repeat the clean build.
- In two further runs share one cache across a root and linked sibling.
  Restart MCP at each step of 2.2 → 2.4 → 2.2 → 2.4. Edit two UTF-8
  literals only in the first root on rollback. Search, named lookup and
  Rust and Zig outlines agreed with disabled cache at each step,
  including the older version's limited support. Sixteen fresh selected
  reads matched the active TS source. Final preparation reused two
  records and wrote two in the edited root, reusing all four in the sibling.
