# Control source continuation candidate

Outcome: **stopped; offline prototype only**. Base
`e0b0ab1167f3cad1f895c726c0aac38d7e26e6be`, branch
`feat/control-source-continuation`, with the scoped working changes. No commit,
remote action, independent review or provider dispatch was performed. Existing
acceptance, fixtures and tests remain intact. The controller retains claim
`7da1f434f1744614ab6bf80cd2ebebdc` and owns independent freeze review and dispatch.

The developer action is searching from visible words, then following the
component's handler into its active source. Stock results require the developer
to assemble the next arguments. With `ASTROGRAPH_CONTROL_SOURCE=1` on the MCP
server, a TSX hit delivers a concrete scoped `onClick` occurrence call in
`structuredContent.continuations`. Occurrence results can deliver concrete
`follow_import` calls with a semantically verified name and use line. A simple
local binding such as a hook result includes its exact binding and reference
source. The existing resolver verifies each import call; no new module resolver,
index or dependency was added. The default interface and CLI remain unchanged.

The bounded prototype inspects at most ten returned hits, attempts at most six
import lookups per occurrence hit, and offers at most six bindings per hit. It
retains no new state. Optional continuations are trimmed before source rows
under the existing complete-result byte ceiling. Omitted suggestions carry
`continuations_omitted`; the inventory is not exhaustive. Invalid syntax,
shadowed parameters, reassigned locals and ambiguous destinations cannot produce
an asserted binding through this path. This prototype handles direct named
imports and simple local call initializers; it does not resolve arbitrary
properties, destructuring or runtime dispatch. Source effects still need to be
read in the returned implementation.

## Observed change

[First searches](first-searches.json) were extracted from the four retained
candidate traces and invocation payloads. Their trace digests match the unchanged
qualification observations. [Public replay](replay.json) binds the two binaries,
actual call arguments, result digests and independently checked source ranges.
It contains no source excerpts. The replay verifies all four complete source
manifests before starting adapters, and checks every delivered excerpt against
the checkout's exact bytes, display lines and half-open byte offsets.

| Starting point | Stock | Prototype diagnostic |
| --- | --- | --- |
| Original Bass: `Browser Instrument`, limit 5 | Five hits, no concrete follow-up | Same five spans, three occurrence calls; following returned calls reaches `toggleStep` at index line 210, import line 8, `pattern.ts` lines 6–10 |
| Edited Bass: same query with lexical mode | Five hits, no concrete follow-up | Same five spans; returned calls reach the active `single-press-pattern.ts` lines 6–10 and import line 8 |
| Original Restart: `Restart`, include `*lunar*`, limit 10 | Zero hits | Zero hits and a concrete retry without include, with no source coordinates; returned calls then reach index hook binding line 49, import line 3, `use-flight.ts` lines 20–117 |
| Edited Restart: `Restart`, include `*lander*`, limit 8 | Zero hits | Same strict empty result and coordinate-free retry; returned calls reach `use-paused-restart-flight.ts` lines 20–117, including the returned command at line 116 |

The Bass first excerpt in the component is an irrelevant tail. Its path now
provides the occurrence action without a manually supplied path or symbol. The
Restart retry is explicit; the failed glob is never silently widened. Empty
results contain no invented source span. The deterministic walker follows all
returned choices, deduplicating calls and stopping after 24 steps. Bass consumes
four continuation calls per version; Restart consumes seventeen. Restart also
visits unrelated Birthday House handlers. This is the strongest observed
counterexample to treating the affordance as a sufficient natural journey.
These are scripted selections, not model adoption.

The separate, explicitly manual replay uses visible words and the existing TSX
filter, chooses a returned component path, searches source-derived names, and
follows its import. Every manually supplied argument is recorded. Both stock
and prototype recover all 22 unchanged frozen facts. The prototype's automatic
continuation alone is **not** claimed to recover all 22 facts or reduce work.
No shell/source attribution or improved final developer answer was measured.

## Commands and results

Run from the assigned worktree. `STOCK` denotes
`/private/tmp/astro-direct-integrated-binary.IfOYkO/astrograph`; `SOURCE` denotes
`/private/tmp/astro-held-out-source-rebuild.qDBXKS/fixtures`. Their input identities
are checked by the existing labels and retained replay pins. Rust checks used
the installed Rust 1.90.0 toolchain and local Cargo cache, without network.

| Command | Result |
| --- | --- |
| `CONTROL_SOURCE_BINARY="$STOCK" python3 -B -m unittest discover -s tests -p test_control_source_continuation.py -v` | Expected exit 1: three missing-continuation errors and one failed continuation assertion; the initial two-test red also failed on absent continuations before implementation |
| `cargo build --locked --offline` | Exit 0 |
| `python3 -B -m unittest discover -s tests -p test_control_source_continuation.py -v` | Exit 0: four public stdio tests; original/retargeted active and inactive siblings, shifted Unicode/CRLF coordinates, shadowed handler parameter, reassignment, ambiguous destination, default off, JSON/compact/auto and 320/512/1024/4096-byte budgets including long-query empty retries |
| `python3 -B benchmarks/frontend-lab/control-source-continuation/replay.py "$STOCK" target/debug/astrograph "$SOURCE"` | Exit 0: all four retained first searches replayed in both arms, returned continuations exercised, all 22 facts recovered including labeled manual calls |
| `python3 -B benchmarks/frontend-lab/trace-held-out-controls/verify_citation_controls.py "$SOURCE" benchmarks/frontend-lab/trace-held-out-controls/source-labels.json` | Exit 0; parsed output exactly equals unchanged `citation-controls.json`: four complete answers, 22 omissions, 22 uncited claims, two inactive answers and two alternatives |
| `cargo fmt --all -- --check` | Exit 0 |
| `cargo clippy --locked --offline --all-targets -- -D warnings` | Exit 0 |
| `cargo test --locked --offline` | Exit 0: 17 unit, four cache and eight CLI tests |
| `python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v` | Exit 0: 15 passed, one filesystem-dependent byte-filename skip |
| `python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v -k test_byte_offsets_select_the_exact_excerpt` | Exit 0; selected source-byte/Unicode boundary from `docs/rust-verification.md` |
| `python3 -B benchmarks/selected_stdio.py target/debug/astrograph` | Exit 0: selected-source freshness in scan and persistent modes |
| `git diff --check` | Exit 0 |

Friction: the first local test invocation pointed at an unbuilt binary; the
existing binary supplied the substantive failing case. A new small-hook fixture
then exposed duplicate-call deduplication dropping the supporting local binding;
the candidate now retains that binding. A tight empty-result retry also required
trimming optional metadata. Cargo was available through the existing temporary
toolchain, unlike the predecessor's recorded environment. No tool installation
or remote access was needed. JCodeMunch tools were unavailable, so exploration
used bounded native searches. The ledger showed this assigned active owner and
one unrelated active contract, with no overlapping write scope.

## Controller handoff

[candidate-pins.json](candidate-pins.json) identifies the concrete source,
prototype binary, tests, replay, unchanged questions, grading and source labels.
It is a **candidate pin set, not an independent freeze or dispatch receipt**.
The contract requires independent freezing before live testing, and the user
explicitly leaves review to the controller. No fresh session was launched and
no historical roster was reused. The next owner is the controller: independently
review/freeze the candidate and exact four-session launch plans with shell
available, authenticate their provider requests and delivered continuations,
then grade the unchanged material criteria. Qualify only if all four answers
meet every required citation and continuation-delivery condition. Retain all
fallbacks and shared source; unique attribution stays unknown. Any miss remains
stopped, and the prototype stays opt-in. Fresh held-out qualification and any
subsequent effectiveness comparison remain separate work.

Confidence is high in the exercised offline source connections and bounds,
with no evidence yet for natural adoption, complete live answers or savings.
