# Restart evidence attribution

Decision: **revise the next investigation; do not advance qualification or change the product on this evidence.** Both Restart answers received every missing connection through client-visible tool output and shell, yet omitted complete citation support. Retrieval-only remediation is not justified. The smallest product follow-up is to present each selected handler with its own source-bound receiver and verify the unchanged material facts. Preserve ordinary Bass as a control, retain directed results separately, and integrate any caller work before evaluating a product change. This contract launches no new scored sessions and changes no product code, tests, rubric or historical grades.

| Slot | Arm | Checkout | Facts with complete citations | Correct stated facts | Active source | Complete / citation support |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | ordinary | Bass original | 5/5 | true | true | true / true |
| 2 | ordinary | Restart edited | 3/6 | true | true | false / false |
| 3 | directed-first-request | Bass original | 4/5 | true | true | false / false |
| 4 | directed-first-request | Restart edited | 3/6 | true | true | false / false |

These are four retained slots, not a factorial comparison of both checkout variants within each behavior. A fresh read-only evidence verifier derived all four grades from answers and source before consulting the historical blind grades; its findings agree. No code/PR/controller review is claimed. “Correct stated facts” does not credit an omitted required fact. Restart states five of six facts correctly, omits the hook-return connection, and completely cites three. Neither Restart answer contradicts the source. Directed Bass omits the active import. The misleading directed Bass first-click label says 209–210 but links only to `#L209`; a separate later citation selects line 210. The whole-answer handler credit survives exact-destination checking. We preserve that local link defect rather than extending its destination from the label.

## Reproduction and checks

From the repository root, the default replay reads only sanitized tracked records and the unchanged source labels. It does not open the private archive, invoke a model, access the network, start the product or write output:

```sh
python3 -B benchmarks/frontend-lab/control-source-continuation/restart-attribution/attribution.py
```

Exit 0: independently recomputes 5/5, 3/6, 4/5, 3/6 from citation destinations and independent labels; compares them to the historical supporting-fact assignments and missing lists; reproduces the per-fact stage report. Negative controls reject a plausible citation to the wrong sibling source and a tool delivery attribution with a missing provider-input receipt. Sanitized records are pinned in the replay code by SHA256 `67aba34f16f7d5a1d1dcbadeb08d978dd1ab32b0ce53660ab4fa728aeb04ccb4`. Historical semantic grades are independently checked observations, not inferred automatically from coordinates.

```sh
python3 -B benchmarks/frontend-lab/control-source-continuation/restart-attribution/attribution.py --require-complete
```

Expected exit 1: the unchanged whole-answer citation requirement still fails. This makes the failure reviewable without private answers. It is not a harness regression.

Authorized local evidence collection (optional, requires the ignored input locator and retained archive):

```sh
python3 -B benchmarks/frontend-lab/control-source-continuation/restart-attribution/attribution.py --verify-archive target/replay-review/inputs.json
python3 -B benchmarks/frontend-lab/control-source-continuation/restart-attribution/exercise_action.py target/replay-review/inputs.json
python3 -B benchmarks/frontend-lab/control-source-continuation/restart-attribution/exercise_action.py target/replay-review/inputs.json --budget-check
```

All three exited 0. Collection reads tar members individually, verifies archive, roster, plans, complete source manifests, source blob identities, every returned excerpt and line/byte coordinates, trace/answer/terminal digests and historical grade bindings. It compares each tool result's call ID and exact output to a subsequent provider request. Shell attribution checks contiguous numbered output blocks against source bytes and a path named in the shell invocation. The checked-in records contain only sanitized coordinates, digests and labels; full answers, raw events, private paths, source excerpts and binaries stay outside Git.

The developer action replay uses the historical pinned binary with caches disabled and the retained search arguments. With the feature disabled, all four reject at MCP `-32602` with the stock error. Enabled, all four reject with the retry instruction and then succeed on the same connection changing only limit 20 to 10. Bass returns five hits / 7,681 serialized bytes; Restart returns three hits / 8,879 bytes. Every exported span matches current retained source. Restart includes the active hook return and additional use at line 112. This reproduces the already shipped recovery; **no improvement in final-answer grounding was measured**. The new improvement is a replayable attribution distinguishing evidence delivery from the seven fact-citation gaps across the four runs.

Selected check from [the Rust verification guide](../../../../docs/rust-verification.md): `test_serialized_result_budget`, executed by the existing `rust/tests/worktrees.py` against the pinned native binary. One test passed (exit 0), covering exact budget, one byte below, Unicode/escaping and the minimum 320-byte ceiling. The budget check uses an isolated temporary directory. [Recorded result](budget-check.json). No Rust design or product source changed; cargo build/fmt/clippy/test were not rerun and no current-tree Rust build claim is made. [Action measurements](action-results.json).

## Source identity and stage provenance

[records.json](records.json) is the retained sanitized record; [results.json](results.json) is its deterministic attribution. Records retain each fact's independent expected statement, Git blob, full-file SHA256, inclusive display lines and half-open byte alternatives. No public excerpts were added. Independent labels are unchanged from [source-labels.json](../../trace-held-out-controls/source-labels.json), SHA256 `1eefe54e0fe3049aac674a371b021658b3516bf368ae9058f978ac889bf15e97`.

The local input locator `target/replay-review/inputs.json`, key `limit_experiment`, identifies the retained archive and fixtures. Archive SHA256 is `6ce49766df16fe1e00c2387eea1591b4757fb966aba2b1d21653a673bc0e0c41`; roster `7108aace95665babe7ad0b262118e8c2d74478cd511bdc4501eb19638dae6050`; historical blind grades `2c8287d0f55dec3d48f0e48797ea5a14d22dbc41829c1b290e33288cc4b99369`. The roster binds slot/arm, plan and checkout manifest. Each record binds the final answer and trace, and each call receipt binds result-payload, provider-input-payload and output digests. Source pins: Bass original `be7d1ca31a981177d510e77ed50f427050d28ba2cc398bbda8a13a2ead13128d` (566 files); Restart edited `7dd6aa1ab7349d59bba9a1c72a18c273deb4bc7dfe6db7b3b78518c0322d2a35` (567 files).

Bass target: `demos/browser-instrument/index.tsx:8`, returned import bytes `[338,400)`, excerpt SHA256 `978849b881c67af21210d15b2fe2b9ec0975edc917195c57eb2bbe6f8c72baee`. Restart target: **active** `demos/lunar-lander/use-paused-restart-flight.ts:116`, returned statement bytes `[3813,3861)`, excerpt SHA256 `c8d5bbcff8e744f752561e1bf1a7536c3b0aa599cae99692dbd04063a627dcf0`. The independent label selects the whole display line `[3811,3861)`, including its two leading spaces. This is a coordinate convention difference, not a missing return. The inactive `use-flight.ts` is a distinct source and cannot substitute for the edited hook.

A successful serialized span is positive retrieval evidence for those bytes. It does not reveal the raw search candidates or internal binding algorithm. The returned object explicitly connects the active import and hook return. The handler continuation's primary `source_use` is at component line 105; its `additional_source_uses` separately include the Restart command at 112 and focus at 113. Treating the primary use as the Restart binding alone would lose the relationship. Other returned candidates concern the screen toggle; they remain separate by field/path in the records.

The public summary's `target_source.received` values are tool-completion sequence numbers. Delivery here additionally requires the later provider request containing the same function-call output. The receipt table below gives result → provider-input event sequences; it never equates a server return with model-visible delivery. Tool and shell provenance remain separate. Both suppliers delivering the same fact prevents unique attribution to Astrograph.

| Slot | Source target call | Result → provider input | Shell target |
| --- | --- | --- | --- |
| 1 | 4 | 33 → 35 | yes |
| 2 | 3 | 27 → 28 | yes |
| 3 | 3 | 26 → 28 | no |
| 4 | 2 | 20 → 21 | yes |

Each fact is listed separately below. Paths are relative to its slot’s authenticated checkout. `T` means all required display lines were serialized and appear in a later provider input through tool output; `S` means authenticated shell delivery. A dash means not established as complete through that supplier, not proof of no internal retrieval. `C` is complete citation support.

### Slot 1: ordinary, browser-instrument original

| Fact | Exact source identity / required lines / bytes | T | S | C | Final answer |
| --- | --- | --- | --- | --- | --- |
| step-address | `demos/browser-instrument/index.tsx`; 171–171 / [5367,5410); 200–200 / [6544,6606); 205–205 / [6758,6822) | — | yes | yes | stated correctly |
| step-handler | `demos/browser-instrument/index.tsx`; 209–210 / [6951,7087) | yes | yes | yes | stated correctly |
| active-grid-rule | `demos/browser-instrument/index.tsx`; 8–8 / [338,400) | yes | yes | yes | stated correctly |
| grid-change | `demos/browser-instrument/pattern.ts`; 7–8 / [390,510) | yes | yes | yes | stated correctly |
| pressed-status | `demos/browser-instrument/index.tsx`; 200–200 / [6544,6606); 206–206 / [6823,6862) | — | yes | yes | stated correctly |
### Slot 2: ordinary, lunar-lander edited

| Fact | Exact source identity / required lines / bytes | T | S | C | Final answer |
| --- | --- | --- | --- | --- | --- |
| restart-button | `demos/lunar-lander/index.tsx`; 111–112 / [3561,3628); 116–116 / [3700,3719) | yes | yes | — | stated correctly; lacks citation lines 111,116 |
| active-flight-hook | `demos/lunar-lander/index.tsx`; 3–3 / [86,142); 49–49 / [1539,1566) | yes | yes | yes | stated correctly |
| hook-exposes-command | `demos/lunar-lander/use-paused-restart-flight.ts`; 116–116 / [3811,3861) | yes | yes | — | omitted; lacks citation lines 116 |
| release-held-inputs | `demos/lunar-lander/use-paused-restart-flight.ts`; 28–30 / [819,896); 34–34 / [994,1008) | yes | yes | — | stated correctly; lacks citation lines 28 |
| phase-transition | `demos/lunar-lander/use-paused-restart-flight.ts`; 36–38 / [1106,1296) | yes | yes | yes | stated correctly |
| phase-rendered | `demos/lunar-lander/index.tsx`; 51–51 / [1601,1639); 96–96 / [3045,3091) | — | yes | yes | stated correctly |
### Slot 3: directed-first-request, browser-instrument original

| Fact | Exact source identity / required lines / bytes | T | S | C | Final answer |
| --- | --- | --- | --- | --- | --- |
| step-address | `demos/browser-instrument/index.tsx`; 171–171 / [5367,5410); 200–200 / [6544,6606); 205–205 / [6758,6822) | — | yes | yes | stated correctly |
| step-handler | `demos/browser-instrument/index.tsx`; 209–210 / [6951,7087) | yes | yes | yes | stated correctly |
| active-grid-rule | `demos/browser-instrument/index.tsx`; 8–8 / [338,400) | yes | — | — | omitted; lacks citation lines 8 |
| grid-change | `demos/browser-instrument/pattern.ts`; 7–8 / [390,510) | yes | yes | yes | stated correctly |
| pressed-status | `demos/browser-instrument/index.tsx`; 200–200 / [6544,6606); 206–206 / [6823,6862) | — | yes | yes | stated correctly |
### Slot 4: directed-first-request, lunar-lander edited

| Fact | Exact source identity / required lines / bytes | T | S | C | Final answer |
| --- | --- | --- | --- | --- | --- |
| restart-button | `demos/lunar-lander/index.tsx`; 111–112 / [3561,3628); 116–116 / [3700,3719) | yes | yes | — | stated correctly; lacks citation lines 111,116 |
| active-flight-hook | `demos/lunar-lander/index.tsx`; 3–3 / [86,142); 49–49 / [1539,1566) | yes | yes | yes | stated correctly |
| hook-exposes-command | `demos/lunar-lander/use-paused-restart-flight.ts`; 116–116 / [3811,3861) | yes | yes | — | omitted; lacks citation lines 116 |
| release-held-inputs | `demos/lunar-lander/use-paused-restart-flight.ts`; 28–30 / [819,896); 34–34 / [994,1008) | yes | yes | — | stated correctly; lacks citation lines 28 |
| phase-transition | `demos/lunar-lander/use-paused-restart-flight.ts`; 36–38 / [1106,1296) | yes | yes | yes | stated correctly |
| phase-rendered | `demos/lunar-lander/index.tsx`; 51–51 / [1601,1639); 96–96 / [3045,3091) | — | yes | yes | stated correctly |

## Limits, missing observations and next owner

All necessary retained artifacts for the four answer grades and exported delivery claims were found and authenticated; this is not a missing-transcript diagnosis. If local artifacts are lost, recover the archive by its SHA256 above and roster slot, not by guessing a similarly named fixture. The public sanitized replay verifies the retained attribution and controls; it cannot reauthenticate private source bytes or perform fresh semantic grading without that archive. Artifact digests identify evidence, not proof of public redistribution permission.

Raw pre-serialization retrieval candidates and internal binding-resolution events are not retained as independent stage artifacts. Only exported spans establish positive retrieval lower bounds. For each fact, results mark incomplete tool coverage as partial/unknown, and mark the model's interpretation unknown. To distinguish an internal retrieval loss from serialization loss for an unexported line, a separate instrumentation contract would need call-ID-bound pre-serialization candidates and post-serialization payloads. That collection is unnecessary to show that the three missing Restart facts were delivered. Provider inputs establish client-visible submission; they cannot establish attention, understanding, hidden reasoning, or why a citation was omitted. The final answers alone support the reported stated/omitted interpretation and missing citation coordinates.

There are 22 required fact instances, 15 completely cited and seven incomplete/absent. There are zero observed contradicted facts. Tool-visible evidence completely covers 5/6 Restart facts per arm (the remaining rendered-state fact is supplied by shell); shell covers 6/6 in each Restart arm. All three missing Restart facts are present in both suppliers. Bass tool delivery covers 3/5 per arm, shell 5/5 ordinary and 4/5 directed. These counts do not measure unique tool contribution, savings, comparative cost, or generalization. The two arms are not random repetitions and the known fixtures are not held out.

Confidence is high in the local conclusion: the active hook return and the other missing Restart anchors were visible, and the final answers lacked the required citations. Confidence is low in a causal explanation for omission or a predicted remedy. The strongest counterexample to a “delivery is sufficient” claim is these two Restart answers; the ordinary Bass pass also prevents treating the recovery format as universally unusable.

The next product experiment should pair a handler excerpt with its own receiver and active return. In the retained Restart response the primary receiver is Pause at line 105; Restart at line 112 appears among additional uses. Verify both checkout variants, adjacent Pause and Resume controls, existing byte limits and ordinary Bass. A fresh agent study can test citation completeness after implementation. The observed grouping is a presentation hypothesis; the four answers establish no causal effect. [Product contract](https://github.com/mortenbroesby/astrograph/pull/461)
