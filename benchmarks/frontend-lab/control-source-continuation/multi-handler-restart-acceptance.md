# Ordinary Codex acceptance after multiple verified handler links

**Stopped.** Original Restart cited two of six required facts, retargeted Restart cited three of six, and Bass cited all five. Both Restart answers identified the active implementation. All seven uncited Restart facts were present in authenticated MCP results or shell output.

| Checkout | Facts with exact citations | Facts with authenticated source delivered | Verified handler connections received | Astrograph MCP calls | Shell calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| Restart, original | 2/6 | 6/6 | 0 | 5 | 2 |
| Restart, retargeted | 3/6 | 6/6 | 2 | 8 | 0 |
| Bass, original | 5/5 | 5/5 | 0 | 13 | 0 |

## What the agent received and cited

The edited agent read component lines 1–120. Its visible response contained two verified links, including the Restart handler at lines 111–114 and `demos/lunar-lander/use-paused-restart-flight.ts` at line 116. It cited the active import and binding in the component. It omitted the return that exposes `command` to the component. The original and edited answers also left the Restart button and release of held inputs without exact supporting citations. The original answer additionally omitted the active import and binding. Exact shell output covered all six original facts, including the import and binding.

The original agent first requested `use-flight.ts` through lines 240, 180 and 140. Each request received `line range exceeds source`. Its fourth request, ending at line 117, returned the available source. The edited agent also encountered an EOF rejection. Across the three attempts, another three ranges exceeded the excerpt limit. The edited search made one failed call and recovered.

The next small product change is to provide a valid retry range when a source request overshoots EOF. Test the actual captured requests against the 117-line hook and verify the suggestion refers to the current checkout. The edited result establishes a separate citation gap after successful delivery. Treat a more explicit citation format for delivered handler links as a separate hypothesis and retain the complete Restart citation requirement.

## Verification and usage

The approved freeze used the existing ordinary questions, source manifests, installed Codex model settings and one attempt per source. A read-only review verified the exact roster and isolated source policies before dispatch. A separate grader reviewed randomized answers without tool histories or tool calls. The exact citation replay accepted the active edited hook and rejected the same return bytes in the inactive hook at line 116. Transport review matched native receipts to the tool outputs visible to the model. The local range replay confirmed two handler links in the earlier broad original read and one in the earlier broad edited read. The live edited session selected a different range and received two links.

All three attempts completed with 26 Astrograph calls and two shell calls in 148.6 seconds combined. They used 342,470 input tokens, including 253,568 cached tokens, and 3,703 output tokens. Bass was the only grounded success. The usage per grounded success therefore equals all three attempts' combined usage. Monetary cost was unavailable.

The [machine-readable record](multi-handler-restart-acceptance.json) retains all attempts, exact citation and delivery findings, usage and receipt digests. Source and answer captures remain private. [Earlier accepted result](https://github.com/mortenbroesby/astrograph/pull/501) · [Shipped multi-handler connection](https://github.com/mortenbroesby/astrograph/pull/503) · [Approved follow-up](https://github.com/mortenbroesby/astrograph/pull/513)

## Scoped replay and limits

The existing work already contained the independently frozen, completed three-slot trial. This replay preserved every attempt and grade and added no provider dispatches. The runtime binary is SHA-256 `bc34d6a36e8014814bbee1bf707cca790043262ed62bf047e6c418d268ba1cb3`, built for merged product `65a3b067bbf186de93b87e04899915636076f021`. Its Rust source, Cargo files and launcher are unchanged at approved base `f44f10b58b51293e3fb04deae6f016dd342e8bc1`.

The following commands passed from the repository root. `$BINARY` and `$GRADE` come from the private preparation referenced by `target/replay-review/freeze.json`. `$DECODER_PYTHON` is the pinned interpreter for `$DECODER`, the retained checkout at `42935709115e8b74b0b5f33164360785912c79e4`.

```sh
python3 -B target/replay-review/replay-ordinary-range-rejections.py
python3 -B target/replay-review/astro-restart-ordinary-grade-join.py "$GRADE"
"$DECODER_PYTHON" -B target/replay-review/ordinary-transport.py "$DECODER"
python3 -B target/replay-review/ordinary-delivery-diagnostics.py
python3 -B target/replay-review/multi-handler-public.py
python3 -B -m unittest discover -s benchmarks/frontend-lab/control-source-continuation -p test_transport.py -v
python3 -X utf8 rust/tests/worktrees.py "$BINARY" -v -k test_serialized_result_budget
python3 -B benchmarks/selected_stdio.py "$BINARY"
```

The first command reproduced all seven captured failures through CLI and MCP. Grade, transport, diagnostics and public projection outputs matched their retained JSON. The five transport tests, one serialized-budget boundary test selected from [the Rust verification guide](../../../docs/rust-verification.md), and live scan/persistent freshness scenarios passed. Additional read-only assertions checked all 34 labeled byte intervals, the frozen runtime and source pins, and the active/inactive line-116 citation control. The broad-range replay rejected a shifted return byte on both variants.

The first review picked up an older helper outside the checkout. The corrected review accepted the pinned helper before dispatch. The blind grader emitted a bare array, so the controller added the expected `grades` envelope. Replay confirmed the normalized records equal the raw records exactly and that the grader made no tool calls. The client version probe printed a PATH-alias permission warning and succeeded. Targeted inspection used known paths and native searches.

This single attempt per checkout measures citation and delivery outcomes for the three retained cases. Causal effect, evidence use, monetary cost, and comparative savings remain unmeasured. Capture replay requires the retained private inputs.
