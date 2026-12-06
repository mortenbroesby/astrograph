# Ordinary Codex acceptance after source citation labels

**Stopped.** All three investigations completed and Astrograph delivered source for all 17 required facts. Original Restart cited three of six facts, and Bass cited four of five. The edited Restart answer passed the blind semantic grade. The exact citation check rejected a bare filename that did not resolve from the checkout root, so its fact-level citation coverage remains unverified.

| Checkout | Facts with verified citations | Facts with source delivered | Citation labels received | Astrograph MCP calls | Shell calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| Restart, original | 3/6 | 6/6 | 10 | 9 | 0 |
| Restart, retargeted | Unverified | 6/6 | 10 | 10 | 0 |
| Bass, original | 4/5 | 5/5 | 0 | 8 | 0 |

## What reached the agent

Original Restart cited the hook return that exposes the command, the phase transition and the code that renders the phase. It lacked exact support for the Restart button, the active hook import and binding, and release of held input. The verified connection supplied both the import and binding labels. Its handler label covered lines 111–114 of the component, while the button fact also required line 116. Its member-target label covered lines 32–39 of the hook, while the held-input fact also required lines 28–30. The broad source reads supplied the remaining lines.

The edited session received the verified connection to the retargeted active hook and cited that path for the returned command. Several other citations used only the basename, such as `index.tsx:112`. That location does not resolve at the root of the current checkout. The frozen check rejected the claim projection. The dataset preserves the positive blind grade and unresolved exact destinations without guessing paths or counting the six facts as individual omissions.

Bass received source for the active grid rule through both search and source read. The final answer omitted an exact citation supporting that rule. The session did not receive any verified handler labels.

All three sessions retried a component read after exceeding the excerpt limit. Both Restart sessions requested the engine past EOF and successfully retried with a valid range. None of these errors prevented the required source from reaching the agent.

## Product follow-up

The next product hypothesis is to make the experiment's existing source-backed relationships easier to cite as complete facts. Use the original Restart button and held-input release as concrete regression cases. A bounded fixture should verify that the displayed citation spans cover both source sites required for each supported relationship and still point to the active hook after an edit. Preserve repository-relative paths and the current response limits. The edited answer's basename references make full-path preservation a separate check. All required source was already retrieved in these trials.

## Verification and usage

The read-only freeze review bound the installed Codex 0.162.1 client, `gpt-6.1-sol` with low effort, merged product and runtime binary, existing questions and source manifests, source rubric and tool offer before dispatch. One ordinary attempt ran per checkout. A separate grader saw shuffled answers and the source rubric with zero tool calls. The grader envelope was renamed from `reviews` to `grades` without changing grade records. Exact-path validation used the retained source and the original answer bytes. The local negative control rejected the byte-identical inactive hook and checked that absent labels were never inferred. The authenticated transport replay separately identified the tool evidence visible to the model.

The trials made 27 MCP calls in 126.9 seconds combined and used 353,130 input tokens, including 261,504 cached tokens, and 3,059 output tokens. Zero answers met the frozen qualification, so usage and cost per grounded success are undefined. Monetary cost, comparative savings and the causal effect of the labels remain unknown. [Previous three trials](multi-handler-restart-acceptance.md) · [Product change](https://github.com/mortenbroesby/astrograph/pull/531) · [Approved acceptance](https://github.com/mortenbroesby/astrograph/pull/532)

The [machine-readable record](source-label-restart-acceptance.json) contains the citation, delivery and usage receipts. Raw source, answers and provider captures are retained privately. Read-only replay reused the frozen grade and dispatch receipts without rerunning the agents.

## Scoped replay and limits

The existing work had already consumed all three ordinary slots. This continuation preserved the questions, source, answers, grades, routing and acceptance threshold, with zero new provider dispatches. HEAD was approved base `d7d67cabdb56b38b369237d83b39b70dcc81efeb`; the retained owning claim matched this contract. The two report files were the only working-tree changes. No commits or remote actions were performed; controller review and delivery remain pending.

The first failure check replayed the exact blind citation join and reproduced the stopped result, including `exact-citation-destination-unresolved` for edited Restart. Subsequent independent source checks validated the physical rubric on all three retained checkouts. A synthetic complete edited answer passed all six facts; replacing its active-hook citation with the byte-identical inactive hook at line 116 failed only `hook-exposes-command`. The positive blind grade is the strongest counterexample to treating edited Restart as six omissions: the physical destination check leaves its coverage unknown.

These commands passed from the repository root using the retained private preparation. `$BINARY` is its frozen runtime executable, `$GRADE` its normalized blind grade, and `$REPLAY_PYTHONPATH` the absolute `target/replay-review` and `benchmarks` directories joined by the platform path separator. Outputs were captured in memory and compared with retained JSON; no raw source or answers were published.

```sh
python3 -B target/replay-review/astro-restart-ordinary-grade-join.py "$GRADE"
python3 -B target/replay-review/source-label-acceptance-public.py
python3 -B target/replay-review/ordinary-delivery-diagnostics.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$REPLAY_PYTHONPATH" python3 -B target/replay-review/attest-visible-citations.py "$BINARY"
python3 -B -X utf8 rust/tests/worktrees.py "$BINARY" -v -k test_serialized_result_budget
python3 -B benchmarks/selected_stdio.py "$BINARY"
python3 -B -m unittest discover -s benchmarks/frontend-lab/control-source-continuation -p test_transport.py
```

All exited 0. The first three matched the retained grade, public projection and delivery diagnostics. The live label replay matched both retained variants and passed inactive-label and absent-label controls. The serialized-budget boundary selected from [the Rust verification guide](../../../docs/rust-verification.md) passed one test; transport passed five; live selected-source freshness passed in scan and persistent modes. Separate in-memory assertions verified preparation, binary, installed-client and catalogue digests, the merged product tree, and equality of Rust source, Cargo files and launcher between product merge and approved base. An authenticated-output walk independently checked all 20 delivered labels against retained endpoint bytes, paths and lines; four wrong-label substitutions were rejected and absent labels stayed absent.

The failed developer action was also exercised through ordinary MCP `read_source` on the frozen binary. The following replay reproduced all five captured rejections (three excerpt limits and two EOF ranges) and all 14 successful reads, including the recovery ranges:

```python
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path('benchmarks').resolve()))
from selected_stdio import Stdio
review = Path('target/replay-review')
freeze = json.loads((review / 'freeze.json').read_bytes())
prep = json.loads(Path(freeze['preparation']).read_bytes())
diagnostics = json.loads((review / 'ordinary-delivery-diagnostics.json').read_bytes())
failed = recovered = 0
for plan, row in zip(prep['plans'], diagnostics, strict=True):
    with Stdio(prep['binary'], Path(plan['stage']) / 'corpus',
               os.environ | {'ASTROGRAPH_NO_CACHE': '1'}) as server:
        for call in row['read_source_attempts']:
            args = {k: v for k, v in call.items() if k in
                    ('path', 'start_line', 'end_line', 'max_result_bytes')}
            value = server.call('read_source', args)
            if call['response'] == ['current']:
                assert value['status'] == 'current'
                recovered += 1
            else:
                assert value.get('reason') in call['response']
                failed += 1
assert (failed, recovered) == (5, 14)
```

The exact grade-join helper was recovered by reversing the added diagnostic annotation and verifying its SHA-256 against the pre-dispatch freeze. The original helper reproduced the stopped verdict and all three grade rows. The reporting helper adds only the specific destination-failure boundary. The grade-envelope normalization is recorded separately. An initial supplemental output walk failed with `JSONDecodeError` when it tried to parse a non-source output as source JSON; restricting that walk to authenticated `read_source` output digests passed. This was an offline checker failure and consumed no ordinary slot.

The observed capability is delivery of copyable active-source labels on both Restart checkouts, including the retargeted hook. Citation completeness remains stopped. This continuation did not rerun the full authenticated transport decoder or the pre-dispatch independent review; those remain retained evidence. No Rust code or tests changed, so full Rust build, format, Clippy and test gates were not rerun. Replay requires the private inputs. Causal improvement, comparative effectiveness and monetary cost remain unknown. The controller owns review and any subsequent product contract; proposed citation-span changes above were not implemented here.
