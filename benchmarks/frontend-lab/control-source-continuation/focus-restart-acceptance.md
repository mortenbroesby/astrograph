# Ordinary Restart acceptance after exact handler focus

**Stopped.** All three ordinary attempts completed. Astrograph delivered current source for all 17 required facts. No answer passed the exact citation gate.

| Checkout | Facts with exact citations | Facts with source delivered | Astrograph MCP calls | Shell calls |
| --- | ---: | ---: | ---: | ---: |
| Restart, original | 3/6 | 6/6 | 6 | 0 |
| Restart, retargeted | 4/6 | 6/6 | 7 | 0 |
| Bass, original | 4/5 | 5/5 | 10 | 0 |

Original Restart missed exact citations for the Restart control, the active hook import and binding, and the release of held input. The edited answer received a positive blind semantic grade and cited the retargeted hook, but its final citations did not cover all required lines for the control or held-input release. Bass missed an exact citation for the active grid rule. The edited citation projection resolved its paths. A separate negative control accepted the active hook at line 116 and rejected the same source line in the inactive hook.

Both Restart sessions received two verified handler connections in authenticated model-visible source responses. The cited-source gaps remained after the underlying source reached the model. This supports investigating how the existing responses group the exact lines needed for a fact, using the Restart control and held-input release as regression cases. A product change should demonstrate a concrete missing or split citation span before another ordinary run.

## Reproduction and limits

One attempt ran per retained checkout using the frozen questions, source manifests, merged Astrograph binary and stock Codex 0.162.1 with `gpt-6.1-sol` at low effort. An independent, tool-free grader checked shuffled answers before the exact citation and delivery joins. The grade normalization renamed the outer `reviews` field and preserved the grade records. [Approved acceptance](https://github.com/mortenbroesby/astrograph/pull/615) · [Merged product change](https://github.com/mortenbroesby/astrograph/pull/613)

The preflight recorded 14 server tools. The pinned Codex launcher exposed 11, and the provider captures verified that exact list and schemas across the three attempts. The model-visible wrapper also listed four Astrograph workspace skills and included workspace revision metadata. Those fields differed from the earlier wrapper. Offline replay classified the difference and authenticated the observed captures with the observed wrapper digest and launcher allowlist. It did not reuse the earlier wrapper as an equivalence claim. Raw answers, provider captures and source manifests remain private.

All 23 MCP calls and all attempt usage are retained, including the original Restart search failure and successful retry. The three attempts took 121.5 seconds combined and used 302,848 input tokens, including 233,088 cached tokens, and 3,369 output tokens. Usage and cost per grounded success are undefined with zero qualified answers. Monetary cost, causal effects of the product change and comparative savings remain unmeasured.

The [machine-readable record](focus-restart-acceptance.json) binds the observed transport, blind grade, exact citation verdict and negative control. The local transport tests passed all five cases. No ordinary slot was repeated.

## Offline replay

The retained blind-grade join and authenticated transport replay reproduced the published verdict and all three delivery records. The installed binary passed selected-source freshness in scan and persistent modes and the serialized-budget boundary. A direct MCP replay with the captured original Restart search reproduced the limit rejection at 20 and found the component on the retry at 10. The model-visible offer omitted the numeric schema constraint. The trial does not establish why the model chose that limit.

On both Restart checkouts, the verified handler citation ends at line 114 and the literal label is on line 116. The source uses a locally imported `Button`. The shipped static-control citation applies to intrinsic `button` elements. The member-target citation starts at line 32 and includes the call at line 34, while the helper that clears the held inputs is on lines 28–30. Those are two distinct product shapes to investigate. The latter already has a verified explicit callee route.
