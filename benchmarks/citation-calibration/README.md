# Prospective citation calibration

Two panels graded the same 16 whole answers. Within each panel both readers agreed on every answer. Across panels four answers were accepted, nine were rejected, and three remain disputed. The three disagreements concern additional examples cited alongside required evidence.

| Reference judgments | Accepted | Rejected | Disputed | Anchor agreement | False accepts / rejected | False rejects / accepted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original pair | 7 | 9 | 0 | 13/16 | 0/9 | 3/7 |
| Plaintext repeat pair | 4 | 12 | 0 | 16/16 | 0/12 | 0/4 |
| Consensus across panels | 4 | 9 | 3 | 13/13 decidable | 0/9 | 0/4 |

The historical scorer rejected all three disputed answers. The original panel considered the extra citations corroborating evidence. A third original-session reader independently reached the same judgments. Both plaintext readers rejected those citations. The panels received differently worded instructions and used different client sessions. The cause of disagreement is unknown. The original pair's three false rejections depend on its interpretation of corroboration. The study supports reporting the three cases under both interpretations in subsequent trials. No replacement grader has been adopted. The population error rate and effect on client performance remain unknown.

The [report](report.json) preserves the original panel under `overall` and adds `plaintext_panel` and `across_panels`. Evidence-type categories overlap and have their own denominators. Each case records both panels' verdicts and the cross-panel disposition. Issue #292 and #294 retain their original grades and costs.

## Reproduction

Run these commands from the repository root with the authorized local packet:

```sh
python3 -B benchmarks/citation-calibration/verify_readers.py target/replay-review/calibration
python3 -B benchmarks/citation-calibration/replay.py target/replay-review/calibration --check
```

The first command checks the tool inputs and returned outputs for the three original readers against the retained audit. Their original dispatch messages are encrypted. Their full initial instructions remain unverifiable. The plaintext repeat addresses this limitation with two complete stdin prompts committed before execution. The verifier reconstructs every case-local answer and source view, checks exact prompt and response hashes, the reversed case order, fresh session IDs, command settings, action events and publication times. Each successful session returned one answer message and used zero tools. Two unsuccessful model invocations produced no judgments. Authorized reviewers can inspect the complete private prompts, invocation and responses in `prospective-repeat/`. The receipts establish recorded client behavior. They provide no hardware attestation or independent evidence about the provider's internals.

The second command verifies the sealed packets, independently sealed original decisions, source identities and historical scorer digest, then recomputes the per-panel and cross-panel results from the actual responses. The custodian’s expected verdicts do not decide scores. No raw reader inputs, rationales or source texts are published.

Run the public controls and GitHub commitment checks separately:

```sh
python3 -B -m unittest discover -s tests -p test_citation_calibration.py
python3 -B benchmarks/citation-calibration/provenance.py --live
```

The hosted verification job fetches all five comments directly on study changes. Local verification can check the pinned records offline by omitting `--live`. The controls cover adjacent irrelevant lines, fabricated coordinates, out-of-view evidence, altered commitments and exclusion of disputed cases from the consensus denominator. The [original protocol](protocol.md), [plaintext repeat registration](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7263274631) and [published repeat result](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7263328080) establish the study timeline.
