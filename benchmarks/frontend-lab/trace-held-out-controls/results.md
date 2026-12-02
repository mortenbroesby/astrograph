# Held-out frontend qualification

The trial covers Bass step 2 in Browser Instrument and Restart in Lunar Lander. Each pair gets the same ordinary question in the same source checkout. One session has shell tools and the other also has Astrograph. The live qualification stopped after all eight sessions completed.

## What distinguishes the source versions

Bass step 2 starts off. Clicking it twice returns it to off on the original checkout and leaves it pressed on the edited checkout. Restart returns held-input flight to the flying state on the original checkout and to paused on the edit. The original implementation remains in each edited checkout. Browser observations establish the visible results. The active source shows where Restart clears both held-input references. [Browser evidence](browser-witness.json) · [Material facts](source-labels.json)

## Preparation evidence

The fixture builder reproduced all four checkout manifests. The scorer accepted four complete answers with split source links and two valid alternatives for the visible flight state. It rejected 22 answers missing the relevant source lines, 22 uncited claims, and two answers citing the obsolete implementation. Each expected result binds the exact answer bytes. [Citation controls](citation-controls.json)

The eight launch plans bind the question, source, executable, adapter and tool settings. Reconstructing the plans rejected changes to the staged command, source export, private roster, public freeze and tool inventory, as well as an already-used reservation. [Preparation checks](preparation-checks.json) · [Prospective freeze](prospective-freeze.json)

On 16 archived first requests the stock shell functions had identical definitions in both arms. With Astrograph available, Codex also offered three standard MCP resource helpers. None was selected in those archived sessions. The qualification checks each complete tool offer and records every actual tool selection. [Tool offers](tool-offers.json)

## Live result

**Qualification stopped.** All eight sessions completed and all eight first requests matched their registered questions and full tool offers. The blind reviewer judged all eight answers factually correct and grounded in the active implementation. One shell answer gave the complete chain of supporting citations. None of the four Astrograph-available answers did. Every available session chose `search_code` first and subsequently used shell. [All attempts, grades and attributed source spans](observations.json) · [Independent review and archive receipts](receipts.json)

| Control and version | Shell | Astrograph available |
| --- | --- | --- |
| Bass step 2, original | Missed the component’s active helper import | Missed the same import |
| Bass step 2, edited | Complete, including the active import | Correctly explained the repeated true assignment, missed the active import |
| Restart, original | Missed the connection between the component, hook and returned command | Missed the same connection |
| Restart, edited | Missed the returned command and part of the component wiring | Cited the active hook and paused state, missed the returned command |

The exact citation check could not resolve the edited Bass available answer’s abbreviated file paths from the checkout root. The independent reviewer also found its active import missing. For seven other answers the exact scorer could check the supplied claim ranges. The adjudicated answers and exact source evidence determine the outcome. The qualification supplies no comparative cost estimate.

Five successful Astrograph search calls delivered 18 verified source spans. Two searches returned no spans. No delivered span covered a frozen fact cited by an independently supporting claim under the exact scorer. The shell may also have supplied source that Astrograph returned. Full tool selections, span digests, blind judgments and missing facts are retained for every session.

Both Restart sessions initially supplied a filename glob containing a fragment of the demo directory name. The original source query used `*lunar*` and returned zero hits. On the edit, `*lander*` also returned zero. The edited session then searched for `lunar` without a filter. In a separate replay on the same binary and source, using a checkout-relative glob that matches directories yielded two original hits and three edited hits. Removing the glob returned eight in each case. This locates one search failure. The Bass answers also omitted the active import after receiving search hits. [Manual query replay](restart-search-replay.json)

## Supported correction after review of 36732f8b

The qualification remains **stopped** and effectiveness remains unmeasured. This
correction changes offline verification and future unused preparation only. No
provider session was started or redispatched. The nine original JSON artifacts,
all frozen source/control digests, receipts and archived captures remain exact.
Four original helper files are preserved byte for byte in `historical/`, checked
against the unchanged prospective freeze. The new checks do not retroactively
claim to have run before the original dispatch.

The initial negative case delivered one exact source span, then malformed JSON.
The original per-call replay raised `JSONDecodeError`, losing the earlier result;
the permission case also exposed the missing executable check. The corrected
replay retains the earlier authenticated call while recording the later failure
with no source credit. The mixed replay additionally uses real recorded slot 8
plus synthetic later events in memory. All six controls preserve its eight exact
spans, 908 shell-delivered lines, first request, usage and three selected calls.
Failed tools remain distinct from invalid evidence. An unobserved, invalid,
undecodable, broken-continuation or wrong-source result blocks protocol
eligibility; requests beyond a broken continuation supply no credited source.
Historical captures are never edited by these controls.

The separate manual Restart replay now checks the measured adapter SHA, both
full source manifests, every original query summary, exact canonical output
digests, actual hit order and authenticated source-span identities. The six hit
counts reproduce `0, 2, 8, 0, 3, 8`. Both directory-glob searches report partial
coverage, which is now retained. The new pins authenticate a current local
replay; they do not establish identities for missing historical raw outputs.

Commands run from the assigned repository root at `36732f8b` plus these scoped
working changes (variables denote paths from `target/replay-review/inputs.json`):

| Check command | Result |
| --- | --- |
| `python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-held-out-controls -p 'test_corrections.py' -v` | Three pass; initial two-case run failed before correction |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/replay_review.py --historical` | Exit 0; exact parsed equality with original stopped observation |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/replay_review.py` | Exit 0; stopped, eight first requests, 18 authenticated spans |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/score_qualification.py score "$PRIVATE" --decoder "$DECODER"` | Exit 0; corrected normal entry point matches the supported replay |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/exercise_mixed.py` | Exit 0; six mixed-success negative controls |
| `python3 -B benchmarks/frontend-lab/trace-held-out-controls/replay_restart.py` | Exit 0; all six full-output identities and source spans match |
| `python3 -X utf8 rust/tests/worktrees.py "$BINARY" -v -k test_byte_offsets_select_the_exact_excerpt` | Exit 0; selected source-byte/Unicode boundary from `docs/rust-verification.md` |
| `python3 -B benchmarks/selected_stdio.py "$BINARY"` | Exit 0; scan and persistent freshness scenarios pass |
| `cargo test --locked generated_bindings_recover_the_exact_live_bytes` | Exit 127; Cargo unavailable |
| `git diff --check` | Pass |

Both historical and corrected replay entry points were also run from an exported
candidate tree with no `.git` directory or Astrograph ancestor objects, using
`--inputs` to name the retained local inputs. Historical output equals the
original observation; corrected output equals the normal score. This exercises
the checkout case after squashing without creating a commit.

Limits and friction: the pinned decoder environment and private evidence remain
local prerequisites. Rust source was unchanged; Cargo build/test gates could not
run on this laptop. The stock client warns that sandbox restrictions prevent
PATH aliases, but its version and preparation checks succeed. One exploratory
preparation check rejected its receipt after a helper changed during verification;
that stale roster was not dispatched. Commits, remote operations, independent
review and any future dispatch remain with the controller.

Fresh unused preparation also passed the normal `prepare_roster.py prepare`
entry point and `check_preparation.py PRIVATE SOURCE BINARY CATALOG`. All nine
mutations were rejected, including loss of execute permissions on the copied
wrapper and the adapter/client targets. Disposable target copies protected the
measured adapter and installed client. Restoration passed and all eight slots
still had zero launch, terminal or process receipts. Permission checks establish
readiness at verification time; the controller must verify again immediately
before a future dispatch.

[Correction evidence](review-corrections.json) records the current code hashes,
original-artifact preservation, unused roster/receipt digests, exact replay output
hashes and mixed-success results. Confidence is high in this bounded offline
correction. The strongest counterexample remains the actual stopped result:
18 delivered spans yielded zero independently credited Astrograph spans, and no
available answer supplied every required citation. This correction does not
supply evidence that a fresh developer answer would improve.

## Remaining late-fault evidence loss at c9f10a7d

The normal scorer now authenticates the trace one event at a time instead of
requiring whole-run `inspect` booleans and eagerly decoding every request first.
It reuses the native audit's launch/source, scope, invocation and payload
predicates and the unchanged first-request validator. Initial launch, immutable
source, question, tool offer and wrapper failures still block source proof.
Every subsequent request checks model, effort, offer and response continuity;
every call checks namespace/function and shell scope. An invalid continuation
cannot deliver source, including through a later valid request. Known call
terminal state remains visible when its output was not verifiably delivered.
Malformed trace bytes stop further scanning, retaining evidence already proved.

The first disposable-copy regression failed before this correction on clean-copy
score equality. That exposed the need to keep physical receipt I/O separate from
the frozen logical source/permission identity. The review's semantic failure is
exercised by changing the real last request's model or effort and refreshing its
reference digest; no audit or request function is mocked. Nine negative controls
run **both public packet preparation and scoring**, retaining all eight earlier
spans, terminal/answer identities, usage and authenticated tool selections. Seven
faults before the last request's delivery retain exactly 331 earlier shell lines;
they exclude 577 lines only carried by the invalid/unproven continuation. The two
malformed-tail controls retain all 908 lines already delivered. Every case stops.
The original six mixed-call controls now also use real disposable capture files,
replacing the clean-aggregate mocks that hid the remaining loss.

Checks from the assigned repository root at
`c9f10a7d163bfb46dfc97ac983de360f6111bfba` plus scoped working changes:

| Command | Result |
| --- | --- |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/exercise_capture.py` | Exit 0; nine byte-mutation controls; eight packets prepared per control; clean-copy score restored exactly |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/exercise_mixed.py` | Exit 0; all six earlier mixed-call assertions retained; eight spans and 908 shell lines each |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/replay_review.py` | Exit 0; parsed result equals the normal scorer at c9f10a7d on all eight authentic sessions: 18 spans, eight verified protocols, stopped |
| `"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/replay_review.py --historical` | Exit 0; frozen observation reproduced exactly as parsed JSON |
| `python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-held-out-controls -p 'test_corrections.py' -v` | Four pass, including the three preserved earlier tests and malformed-tail prefix recovery |
| `python3 -B benchmarks/frontend-lab/trace-held-out-controls/replay_restart.py` | Exit 0; six pinned query/source identities pass |
| `python3 -X utf8 rust/tests/worktrees.py "$BINARY" -v -k test_byte_offsets_select_the_exact_excerpt` | Exit 0; selected source-byte/Unicode check from `docs/rust-verification.md` |
| `python3 -B benchmarks/selected_stdio.py "$BINARY"` | Exit 0; scan and persistent freshness scenarios pass |
| `cargo test --locked generated_bindings_recover_the_exact_live_bytes` | Exit 127; Cargo unavailable; no Rust source changed |
| `git diff --check` | Pass |

Limits: this is offline evidence retention, with zero provider dispatches and no
improved developer answer or effectiveness claim. The authentic eight-session
result, prospective freeze, earlier acceptance tests and historical helpers are
unchanged. The native historical raw payload format has no content digests on
its references: it authenticates kind, ID and path, while exact source spans and
terminal/provider output equality are checked independently. The regression
references add checked `sha256` values, refreshing them for semantic changes and
leaving one stale for the integrity fault. Those synthetic local hashes are not
an independently trusted provenance envelope for the historical capture. The
private evidence, decoder environment and installed client remain prerequisites.
The `--capture-copy` route is for offline replay and does not authorize dispatch.
Commits, remote actions and independent review remain with the controller.

### Shell output decoding

A separate review changed the last linked shell output in a disposable copy
of slot 8 to a Boolean. Decoding shell lines after validating the entire
request sequence erased the earlier evidence. The corrected scorer reads each
shell response as its request is validated. It retains the accumulated lines
when a later response fails.

The public capture replay now runs twelve controls. A Boolean output, a
non-string text field and a non-string shell command each retained the first
request, usage, eight earlier tool spans and 331 earlier shell lines. Each
excluded the final 577 lines. The healthy replay reproduced the previous
output digest. [Correction receipts](review-corrections.json)

### Provider request ordering

All eight retained traces began without a tool result. Each of the 33 later
requests referenced the preceding completed response. The normal scorer now
checks both conditions before crediting delivery. Four additional disposable
controls exercised an early call, initial tool output, and a missing or null
continuation reference with an explicit tool offer. All sixteen controls passed.
The clean eight-session replay remained byte-identical.

A reviewer also replaced a completion with one from an older inference and
pointed the next request at that stale response. The scorer now pairs each
completion with its pending inference ID and requires unique response IDs.
This seventeenth control kept the eight earlier spans and 331 verified shell
lines. It excluded the final 577 lines. The healthy replay stayed byte-identical.

### Shell terminal receipts

Shell line counts now require a matching runtime call, a completed terminal receipt and identical output in the subsequent provider request. The source verifier still checks the delivered lines against the pinned checkout. The top-level `code_sha256` map covers the current local Python helpers and frozen historical copies. Digest maps nested in earlier correction records describe those historical corrections.

The healthy eight-session replay remained byte-identical (SHA-256 `1260ffcb48bf04bebeb7314a4b5b868c18e63b4c53eef80d698baa23d0923965`). Its outcome remains stopped. The two additional disposable controls remove a shell terminal receipt or change its content while retaining the provider-visible output. Both require rejection and preservation of the previously verified prefix. [Capture controls](exercise_capture.py) · [Current helper digests](review-corrections.json)

### Which calls count as selected

The scorer checks each trace row's schema, rollout and sequence against the capture. A runtime tool start also needs a matching function call in the provider response, including the call ID, namespace, name and arguments. In the retained traces, 25 of the 33 calls started before the corresponding inference completed, so the scorer holds those events until it can match the response. Shell output supplied as parts must contain text parts throughout.

The clean replay reproduced the eight-session digest above. The capture controls change the rollout, sequence, schema, issued call, arguments or shell part type in disposable copies. The mixed-result controls include provider-issued calls so they continue to exercise result handling. [Capture controls](exercise_capture.py) · [Mixed-result controls](exercise_mixed.py)

### Retained evidence and late faults

The published replay verifies the blind grades and shuffled packets against their recorded digests. It verifies the archive digest and checks the retained scoring files against the archive before grading. The historical and corrected eight-session outputs still match their recorded digests, including the stopped result.

A terminal receipt now requires a matching native start. After a later protocol fault, subsequent valid native starts and terminals remain visible in the inventory while source credit stays closed. An unused slot must contain exactly the four entries created during preparation. A stale output or dangling link therefore fails before launch. These checks use existing captures and disposable local fixtures. They add no provider sessions.

Disposable capture copies report `capture_copy: true` and always return `stopped`. Their per-session observations can be compared with the archived sessions to test how the scorer handles a change. Only the original stages can qualify.

The first-request comparison uses the eight archived predecessor requests from before this trial. All eight produced the same normalized wrapper digest as the held-out requests. This comparison was added during review. It checks the developer and environment text, the plain question, and provider settings. Each subsequent input must contain the output of a recorded call with a matching terminal receipt. The eight sessions contained 33 such continuations.
