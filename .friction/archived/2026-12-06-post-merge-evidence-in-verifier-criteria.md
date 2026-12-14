# A verifier criterion required evidence from after merge

The independent review of the submitted citation rendering confirmed the exact labels, source boundaries, fallback, and prior response bytes. It left the final criterion unverified because the frozen wording required merged-tree evidence. That evidence only becomes available after the independent review and merge. The green candidate and the rejected receipt remain under the original claim. [Preserved candidate](https://github.com/mortenbroesby/astrograph/pull/529)

- Task `render-verified-handler-citations`
- Candidate `8391c3a72a43c8d03e36d6b8e7202b8d49a42ddb`
- Claim `75b47f1428114d3a8e3fdc4b5d947e55`
- Impact One 154-second independent attempt ended without actionable product changes. The contract, candidate, and review need a successor handoff.

Keep checks the independent reviewer can prove on the submitted candidate in the acceptance criteria. Put the mandatory merged-tree replay in its own OpenSpec task. Validate the successor through the same independent review and exact-head CI before integration, then link the merged replay. Use the existing successor path and retain the original review.

The successor passed exact-head independent review and CI before merge. The merged product replay then passed on both pinned checkouts. [Accepted successor](https://github.com/mortenbroesby/astrograph/pull/531)

The same wording recurred in `ship-python-symbol-search`. The independent reviewer passed source behavior and freshness and found the exact installed proof and CI. The review still stopped at the pre-merge requirement to record post-merge evidence. That attempt took 138.814 seconds. The reviewed successor separates the two stages in the Python OpenSpec checklist. Keep this recurrence in the delivery audit and check any new contract for post-merge wording before claiming it. [Preserved Python candidate](https://github.com/mortenbroesby/astrograph/pull/537)

Static control citations repeated the circular condition on [#595](https://github.com/mortenbroesby/astrograph/pull/595). The verifier passed the exact source and byte-budget checks and left the merged-tree replay unverified. The successor preserves the product patch and separates submitted-candidate acceptance from the mandatory post-merge replay. A queue preflight should catch merge-dependent verbs in acceptance rows before a claim starts.

The same condition exhausted three controller verifier attempts on [#660](https://github.com/mortenbroesby/astrograph/pull/660). The revised exact candidate passed hosted CI and installed replay, and GitHub's test merge built the same binary. A reviewer still required the installed actual squash before permitting it. Keep the existing product patch and require the actual merged replay as its own OpenSpec delivery task.

## Resolution evidence

- Component `engineering/runner.py`
- Regression `engineering/runner_test.py:CandidateEvidenceAdmissionTest.test_candidate_evidence_admission_rejects_historical_circular_plans`
- Later delivery `02408bc374c5823f70acbb4f3d83ac207c5c6cca`
- Merged replay `d56aa8d0e168dbacb936a25cea63abbaf9359912:openspec/changes/deliver-outcome-driven-harness/tasks.md#watchdog-classification-replay`

[#690](https://github.com/mortenbroesby/astrograph/pull/690) integrated at `855ea159b44430f196c342e2066cfaaf4402ab04`. The admission regression models the future squash as `actual-squash` and checks rejection before reservation. The positive control keeps executable candidate proof selectable. Run both with `PYTHONPATH=engineering python3 -B -m unittest -v engineering.runner_test.CandidateEvidenceAdmissionTest.test_candidate_evidence_admission_rejects_historical_circular_plans engineering.runner_test.CandidateEvidenceAdmissionTest.test_candidate_evidence_admission_preserves_candidate_and_legacy_plans`.

The later watchdog delivery used candidate proof for every frozen acceptance row and bound a separate merged replay. Candidate `576d6fea80834c84f9715d1206f11f4cdeb7775a` passed the exact-head Linux gate and independent verification. On the squash, the coordinator compared 19 modeled observations with the candidate and repeated six real watchdog tests. The merged observations and both diagnoses are recorded in the [pinned OpenSpec replay](https://github.com/mortenbroesby/astrograph/blob/d56aa8d0e168dbacb936a25cea63abbaf9359912/openspec/changes/deliver-outcome-driven-harness/tasks.md#watchdog-classification-replay). The retained receipt and replay logs are under `astrograph-evidence/distinguish-watchdog-timeout-race/02408bc374c5823f70acbb4f3d83ac207c5c6cca` in the common Git directory.

This closes the recurrence of explicitly declaring proof from the future squash as a prerequisite for candidate acceptance. A declaration mislabeled as candidate still needs independent inspection. [#723](https://github.com/mortenbroesby/astrograph/pull/723) merged after #690, but its release preparation provides no evidence that the controller admitted and completed the two proof stages.
