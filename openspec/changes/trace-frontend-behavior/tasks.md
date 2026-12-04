The [discovery diagnosis](../archive/2026-11-29-diagnose-behavior-discovery/tasks.md) records the verified replay and labels for 1.1–1.2. The [local import slice](../verify-local-import-step/tasks.md) supplies the first relationship fixture for section 2 when diagnosis warrants it. Record shared evidence here as those slices land.

## 1. Reproduce and label

- [x] 1.1 Freeze a second, independently labeled frontend behavior, acceptable citations and unresolved cases before tuning.
- [x] 1.2 Replay Canvas TV over stdio and classify both missing hops from candidates, ranks, spans and budget. Preserve Orbit's four existing hits.

- [ ] 1.3 On the frozen tasks compare excerpt-first results with compact candidate metadata followed by verified syntax-aligned reads. Hold candidate order and response limits fixed. Record the first correct selection, source omitted at syntax boundaries, actual response bytes, follow-up calls and fallback reads.

## 2. Deliver the narrowest retrieval improvement

- [x] 2.1 Add a failing public-boundary fixture for the observed cause, implement the correction and verify exact source bytes under the existing budget.
- [x] 2.2 Exercise a confirmed cross-file step, duplicate names, unsupported targets and budget truncation. Check for false links and explicit omissions. Reject a trace that cites the right file and the wrong sibling export. Require source evidence for the connection as well as both endpoints.
- [x] 2.3 Under `birthday-house-behavior-trace`, trace the full journey before and after an import retarget and destination edit, across a restart and two divergent linked worktrees.

  Baseline at Astrograph `88b9898f71438e3c96ecfb2b5b0917108ffa458b`:
  `python3 -B benchmarks/frontend-lab/scoped_comparison.py target/replay-review/astrograph-local target/replay-review/frontend-lab`
  passed its existing checks. The Birthday House probe made six calls, returned
  19 rows and 11,812 serialized result bytes; lexical discovery did not cover
  the release span, while a file-scoped occurrence follow-up did. That baseline measures release discovery only.

  Run the full diagnostic with
  `python3 -B benchmarks/frontend-lab/behavior-trace/replay.py BINARY FRONTEND_LAB_CLONE`.
  Add `--prepare DIRECTORY` to retain linked worktrees after the writable run.
  `--prepared DIRECTORY` repeats source grading in existing worktrees without editing them.
  The writable preparation phase independently selects and reversibly edits each
  worktree: old handles report stale, fresh handles current, and those fresh handles
  stale after restoration. It verifies the pinned blobs after restoration and replaces
  the rendered feedback with constant text to challenge the visible-feedback claim.
  JSON lines record each negative control, observed rejection and smallest missing
  operation; the constant-text and handle checks require writable preparation.

  The policy starts with phrases from the behavior question, expands returned call
  names and component props, and follows local imports over public stdio. The five
  expansion rounds, 8 KiB per call and 1 MiB total are diagnostic ceilings. The
  original fixture was used to develop the policy. Both trees use the same policy.
  Grading checks the expected facts against twelve pre-labeled source spans and
  both resolved imports. The output includes current byte intervals, omissions,
  and the distance target extracted from the returned declaration.

  The original trace recovered the horizontal 1, vertical 2 target in 672 calls
  and 1,040,437 serialized result bytes. The edited trace recovered 2, 2 in
  643 calls and 1,040,879 bytes. Both repeated after a server restart. Under a
  16 KiB ceiling the original returned 8,302 bytes in two calls and reported
  missing evidence. Full-budget runs also reported partial source coverage and
  omitted occurrences. These results establish source coverage for the pinned
  facts. Real client adoption, browser execution, and savings per grounded
  answer still require separate measurements.

  The writable replay rejected the wrong sibling, stale citations, missing UI
  evidence, constant status and constrained-budget trace. The latter omitted all
  twelve labeled spans and both verified imports; further retrieval is needed.
  The original baseline needed a file-scoped occurrence follow-up for release;
  this deterministic policy includes such follow-ups and is not a client trial.
  The initial handle check assumed `ok`; public stdio returned `current`, and the
  corrected replay passed. Runtime behavior remains inferred from source.

### 2.5 Evaluate bounded evidence composition

- [ ] Compare individual calls with a composed response under `bounded-traversal-trial`. Use the same pinned binary, checkout, seeds and evidence requirements in both arms. Start at the two projector import sites and verify both independent bindings against the original and edited labels. List the labeled spans outside this slice. An aggregate response over two independent bindings does not establish a multi-hop chain.
- [ ] Freeze depth, operation and cumulative byte caps before running. Deduplicate identical evidence by source identity and span. Stop at cycles, unresolved or ambiguous destinations and budget limits. Check retargeting, same-name distractors, stale evidence and verify that a tight budget reports missing evidence.
- [ ] Report source coverage, caller round trips, underlying retrieval operations, total serialized result bytes inspected and delivered, and any fallback. Record the decision on whether to test composition with a real client. Formal adoption and grounded-answer cost remain with `grounded-trace-pairs`.

Implementation evidence, awaiting controller verification: run
`python3 -B benchmarks/bounded-traversal-trial/trial.py BINARY PREPARED_PROJECTOR_PARENT`.
The [diagnostic report](../../../benchmarks/bounded-traversal-trial/README.md)
and saved JSON lines pin both seeds, binary, labels and caps. Each arm verifies
two bindings/four exact endpoints in two operations per tree. Individual vs
composed delivered bytes are 1,423 vs 1,870 original and 1,463 vs 1,900 edited;
inspected bytes are equal. The byte gate fails; only modeled caller trips fall
2 → 1. Defer a client trial without separate client-cost evidence. Tight caps
omit both bindings with explicit truncation; stale and same-name sibling
evidence are rejected. Live module-cycle and unresolved controls passed;
the shipped resolver does not separately classify non-unique destinations.
Scripted checks preserve ambiguous/partial distinctions without claiming a
production capability. The report lists eight behavior spans outside the
slice, source-coordinate limits, actual friction and fallback. Confidence is
90% in this diagnostic result. These acceptance checkboxes remain unchanged
for the controller's independent assessment.

## 3. Decide daily-use readiness

- [x] 3.1 After 2.3, use `grounded-trace-pairs` to run order-balanced fresh Codex sessions on both features with native tools and with Astrograph available. Score every required hop and retain failures, fallback reads and zero tool use.
- [x] 3.2 Report adoption, citation passes, tokens among passing answers, elapsed time, cold and warm latency, edit visibility and peak memory. Record unknown counters and recommend readiness thresholds from the paired baseline.

The [matched trial result](../../../benchmarks/frontend-lab/grounded-trace-pairs/results.md)
records all 36 attempts, the zero-use available arm, observed provider costs and
undefined cost per grounded answer. All reference controls passed. Warm query
latency, in-session edit visibility and peak memory remain unmeasured.

### 3.3 Complete the developer journey in ordinary Codex

As a developer in an unfamiliar React checkout, I can ask what happens when I
use a control and verify the answer in the current source, including after I
retarget the implementation.

- [x] Run the initial qualification on original and retargeted checkouts.
  Freeze behavior-bearing source, acceptable citation alternatives and
  wrong-target controls before launch. Both shell and directed Astrograph
  stopped at zero complete answers. [Qualification result](https://github.com/mortenbroesby/astrograph/pull/389)
- [x] Run a held-out qualification with shell, released Astrograph, and one
  prototype before and after retargeting. Both prototype sessions used
  Astrograph and cited matching binding evidence. Shell supplied the same
  cited lines. All six missed the full chain.
  [Held-out result](https://github.com/mortenbroesby/astrograph/pull/391)
- [x] Compare two orders of the same complete evidence. Causal order covered
  five of ten required facts on both versions. Source order covered two and
  three. All four missed the complete chain.
  [Answer-order result](https://github.com/mortenbroesby/astrograph/pull/393)
- [x] Run the ordinary completion qualification. One original shell answer
  had complete citations. The other three omitted the completion declaration.
  Both prototype sessions used Astrograph, and shell supplied the same cited
  binding. The qualification stopped. [Trial result](https://github.com/mortenbroesby/astrograph/pull/395)
- [x] Test generic guidance to cite the source connecting calls and bindings.
  All eight sessions found the visible outcome and active implementation.
  None gave complete citations, and none of the four prototypes opened tool
  discovery. [Trial result](https://github.com/mortenbroesby/astrograph/pull/397)
- [x] Verify that search results reaching Codex include retrieved source
  and coordinates when the client consumes structured output. Preserve the
  existing text result and response budget. Exercise the original failure
  and the corrected client path at the public boundary.
  [Search delivery result](https://github.com/mortenbroesby/astrograph/pull/399)
- [ ] On two fresh controls, verify complete cited traces before and after
  retargeting with Astrograph's corrected search delivery and directly visible
  public functions in Codex.
  Verify the initial inventory in each scored session and give both arms
  the same plain question. Require the exact current source for each
  material connection and at least one cited span from naturally selected
  Astrograph retrieval in each available session.
  The first held-out qualification stopped. All eight answers used the active
  implementation, and none cited every material supporting line. Two of four
  available sessions selected Astrograph first and received exact source.
  [Held-out result](https://github.com/mortenbroesby/astrograph/pull/406)
- [x] Test whether asking for exact supporting lines closes the citation gap.
  All eight sessions chose Astrograph first. Two revised answers met the blind
  reviewer’s citation standard. Neither wording passed the full frozen check.
  [Wording result](../../../benchmarks/frontend-lab/trace-exact-lines-diagnostic/results.md)
- [x] Run the Browser Instrument and Lunar Lander qualification. It stopped.
  All eight answers described the behavior correctly. The available answers
  missed evidence linking the component to the active implementation.
  [Measured result](../../../benchmarks/frontend-lab/trace-held-out-controls/results.md)
- [x] Implement the opt-in continuation prototype and exercise all four known control/version cases in ordinary Codex. [Trial result](https://github.com/mortenbroesby/astrograph/blob/f3c426b91c9b559b7d3c37c29931d5bb740ac345/benchmarks/frontend-lab/control-source-continuation/README.md)
- [ ] Find the component from the visible control, then follow its handler symbol
  from use site to binding and definition through the public MCP interface.
  Cite the state change in the active implementation. Verify retargeted imports
  and source coordinates, then test natural use in ordinary Codex.
- [x] Show the component binding and the object returned by its active imported
  function together in the opt-in MCP result. Verify both Restart versions,
  including the identical return in the inactive sibling. [Verified replay](https://github.com/mortenbroesby/astrograph/pull/432)
- [x] Recover the handler search after an over-limit request. Both ordinary
  sessions and both directed sessions retried with the supported limit and
  received verified source. [Observed calls and grades](../../../benchmarks/frontend-lab/control-source-continuation/limit-recovery.md)
- [ ] Verify ordinary Codex cites the active Restart return, button binding
  and input release after receiving evidence from the recovered search.
- [ ] After the prototype qualifies on the known controls, freeze fresh held-out
  controls and verify complete, cited explanations before and after retargeting.
- [ ] Run matched, fresh shell-only and Astrograph-available sessions with
  identical plain-language questions and equivalent source, model and budget
  settings. Give neither arm a tool, file or symbol hint. Verify that Codex
  naturally uses Astrograph and that availability improves grounded success or
  lowers cost per grounded answer at comparable quality. Include every attempt
  in the totals and retain zero use, fallbacks and failed or stale citations.

The [previous preflight](../../../benchmarks/native-cli-trial/README.md)
had six answers that cited source supporting their claims. None covered the
full frozen range. Keep that verdict, and use only the lines that support each
claim in the next prospective rubric. The earlier
[matched baseline](../../../benchmarks/frontend-lab/grounded-trace-pairs/results.md)
observed no natural selection in nine available sessions. A valid wrong-target
citation format still fails if its source belongs to an inactive implementation.
The [full trace qualification](https://github.com/mortenbroesby/astrograph/pull/389)
integrated as `stopped`. Both directed sessions received the current import
lines and omitted them from their answers. Neither discovery response offered
the binding tool. The [held-out qualification](https://github.com/mortenbroesby/astrograph/pull/391)
also integrated as `stopped`. Both prototypes found the binding, but neither
explained the hook-to-component connection. The [answer-order diagnostic](https://github.com/mortenbroesby/astrograph/pull/393)
confirmed that the complete evidence reached Codex and that all answers still
omitted the ownership and forwarding links. In the ordinary completion
qualification, all four sessions saw the declaration that links the handler
to the completion callback. All four cited the callback. Only one cited that
declaration. The successor checks whether ordinary Codex closes that gap on
different interactions before and after retargeting.

A paired source-free probe on Codex CLI 0.162.1 used the same released launcher,
model and prompt. The default first request carried tool discovery and no
Astrograph function definitions. Omitting the deferred surface placed
`search_code`, `read_selected` and `follow_import` in the first request.
Both probes made one request and zero tool calls. The qualification tests
whether direct visibility leads to ordinary use and complete answers on
held-out behavior. [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

On the original and retargeted Dependency Map checkouts, both exploratory
direct sessions called Astrograph search first. Both default sessions chose
shell. The direct calls returned only coverage metadata to Codex, while
replaying the same arguments on the released server returned source hits in
the MCP text field. Both direct sessions fell back to shell.

A prototype that also placed hits in the structured result delivered
14 exact source excerpts across two searches on the edited checkout. The
original prototype session chose shell. These observations use previously
evaluated source and establish neither grounded success nor comparative cost.
Verify the response correction before the new held-out qualification.

The control-to-source prototype stopped on the known cases. Both Bass answers
passed blind grading, both Restart answers missed the hook return, and none
qualified through a suggested call. A positive prototype requires a fresh held-out qualification
before registering the matched effectiveness comparison.
Record which cited source Astrograph and shell each delivered during
qualification. If both supplied the same evidence, unique attribution remains
unknown. The later comparison isolates Astrograph availability with equivalent
session settings and measures grounded success and cost across every attempt.

## 4. Verify the boundaries identified in the comparator review

- [ ] 4.1 Include a named re-export with two destinations, a local alias, an earlier quoted specifier and a computed import in the fixtures for 2.2. Verify each reported relationship kind, range and unresolved site.
- [ ] 4.2 Measure false relationship attribution for the pinned JCodeMunch comparator under the same source rubric.


The nine JCodeMunch attempts used the same pinned source and rubric with an
isolated index. Setup cost and exact indexed-file scope were verified.
A dedicated live false-link comparison remains open.

For 2.1 the first product contract is `scoped-occurrence-evidence` in [the queue](../../../engineering/tasks.json). Its measured failure and counterexamples are recorded in [the backlog](../../../engineering/BACKLOG.md#current-product-contracts). The named-import contract follows an independently labeled caller-to-declaration case. The two Canvas TV misses alone do not establish a need for a resolver.

Scoped occurrence replay: the scripted, label-guided follow-up recovered the two Canvas TV spans and preserved Orbit 4/4; see [the measurements](../../../benchmarks/frontend-lab/README.md#scoped-occurrence-replay). Birthday House already exposed the use in baseline discovery. Import binding and unprompted client evaluation remain with their separate contracts.
