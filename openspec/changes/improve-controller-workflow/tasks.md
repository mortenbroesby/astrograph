## 1. P1 — Qualification stop

- [x] Freeze a disposable #372 replay with the qualifying, stopped, and unsupported savings cases. Reproduce the current contradiction.
- [x] Establish the smallest reviewed contract and receipt change. Verify that a stopped qualification integrates, the comparison stays ineligible, and a verified qualifying outcome admits it. Reject a stale receipt and unsupported cost claim.
- [x] Obtain independent review and record the disposable result without applying it to the live #372 claim.

### Disposable qualification replay

The source observation is pinned to candidate
`89a0bb87e608f3f50e1d9b50664ddba403a1f72f`, frozen at
`2333cb12761cd30bda326fcf6471d852d0ac4d36`. Under
`benchmarks/native-cli-trial/`, the SHA-256s are:

| File | SHA-256 |
| --- | --- |
| `stop-record.json` | `60b412ff584e13b036e425959a51a408f19c651c3c11c00d98fefb5b89d4de7e` |
| `results.json` | `70e42baf8392bf5f204ed6d3bf97041558bce1887b32e6937d33a177131bfc9c` |
| `freeze.json` | `94cd3d7aeb1783361da2984e8f470fd1dfbb264ecf417ba9e393e7bef1fdff70` |

Local Git object inspection reproduced six supporting answers, 0/6 strict
coverage and `STOP`, with no activated follow-up stages. Answers cited handler
lines 307–314, omitting frozen lines 305–306. These are source observations,
not a new independent grading or a repeated provider trial. The approved
contract at `7b6f3cc54b8bfc96eaa5ceb87c42c96cee737ed7` couples that required stop
to the mandatory comparison criterion. No live #372 worktree or claim is
modified by this replay.

From the repository root, run:

```sh
python3 -B -m unittest discover -s engineering -p runner_test.py -k qualification -v
python3 -B -m unittest discover -s engineering -p runner_test.py -v
```

The baseline test uses the original three criteria and a truthful stopped
receipt: the third criterion remains unverified, the verifier attempt is
rejected with `Incomplete acceptance evidence.`, and integration fails. The
after test uses a reviewed disposable split, preserving those original criteria
across the qualification and comparison. It runs start, implementer attempt,
submit, verifier attempt, ready, integrate and next through the existing runner.
It also tests duplicate integration, receipt alteration, failed CI, legacy
dependency receipts and overlapping claims. The pinned selector from
`f3dbf74def7aa8f3da895abb923f7e9e257fc9a4` reproduces the unsafe
plain-dependency baseline, then skips the encoded comparison for stopped,
qualified and legacy receipts and continues to ordinary work. The updated
selector admits only the qualified case. Different-read and post-authentication
report-swap controls exercise the receipt binding without filesystem timing.
The qualifying control changes
strict coverage to 6/6 in a separate disposable fixture; it is counterfactual
and does not reinterpret #372.

| Same stopped observation | Coupled acceptance | Reviewed split and outcome gate |
| --- | --- | --- |
| Verifier launches | 1 | 1 |
| Accepted qualification integrations | 0 | 1 |
| Comparison eligible | No | No |
| Further operator intervention needed to deliver qualification | At least one policy reconciliation | None after reviewed split |

Count launches from the disposable ledger's verifier attempts; a failed launch
is retained. The interventions row counts required manual policy decisions
after the first verdict, excluding ordinary commands, test setup and the
upfront review of the new split. It is a lower bound from the demonstrated
blocker, not a measured human-time saving. No verifier rerun was scheduled in
either fixture, so no rerun reduction or throughput gain is established.
Codex and GitHub responses are deterministic stubs; the unrelated dependency
is seeded as an ordinary integrated fixture. The focused replay cannot establish
source-grading quality, provider cost savings, warm-cache behavior or
unprompted adoption.

[PR #376](https://github.com/mortenbroesby/astrograph/pull/376) integrated
candidate `a09c335c894497d52a852781cf988fbb5fb86692` after two independent
reviews, the clean gate with 331 tests, and all seven hosted checks. The
read-only verifier used authenticated CI evidence for the disposable worktree
tests. The shared ledger still records the original trial as stopped, and a
read-only replay confirmed that this receipt leaves a qualified-only comparison
ineligible. The merged controller uses the general outcome rule.

## 2. P2 — Worker preflight

- [ ] Replay one missing tool case and one missing or unreadable verifier input case.
- [ ] Check the declared prerequisites in the actual role sandbox before charging an attempt. Verify the bounded diagnostic and retry behavior and confirm that real review failures still consume budget.

## 3. P2 — Write scopes and acceptance pins

- [ ] Apply consistent file and directory semantics to reservation and submission. Cover both independent sibling paths and overlapping directory claims with linked worktrees.
- [ ] Demonstrate that a scheduling-only change permits refreshed submission and that a change to acceptance still blocks it. Document where future contracts should pin acceptance.

## 4. P2 — Eligibility and resume diagnostics

- [ ] Expose the blocking condition, owner, revision and next action for selection, active work, exhaustion and post-merge reconciliation.
- [ ] Test that the reported action matches the trusted controller's decision and that reading the diagnosis changes no claim or remote state.

## 5. Delivery evidence

- [ ] Compare the before-and-after fixtures for verifier reruns, launches and operator interventions. Reconcile results with the guardrails and archive after the accepted slices integrate.
