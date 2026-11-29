# Bootstrap handoff

Task #167. Starting revision 951e53c. The owner moved the default branch from reimplementation to main at the same commit during bootstrap. The original TypeScript snapshot is available at 2da8774. No migration of product priorities was needed.

The first review increment contains developer infrastructure and an approved Stage 0 task contract. The second is the implementation of citation-replay. Find both draft PRs through issue #167. Use their current heads for verification. Human decisions pending are bootstrap trust, review of gate changes and merging. Branch protections and deployments require separate authorization.

Native roles share instructions. Separate Codex executions enforce read-only or workspace-write at launch. The runner records attempts before execution, serializes work across linked local worktrees and binds acceptance to a candidate. The controller runs checks and opens the PR. Use the runner status and remote PR to distinguish submitted work, a passing check and an accepted merge.

The owner can run the candidate gate on a clean checkout using Python 3.11+, Git and Node. Product replay additionally needs grep and sed. Reproduce the runner controls with python3 -B -m unittest discover -s engineering -p runner_test.py. Local hook smoke exercises Stop, Interrupt and recursive-stop inputs. Actual lifecycle delivery depends on the native client's configured trust in repository hooks.

## Independent verification and operating limits

A fresh reviewer of a500533 identified a permanent claim after retry exhaustion, a controller loaded from worker-mutable source, missing PR identity in CI verification, and an orphan worker when its watchdog dies. The follow-up introduces a retained child lease, explicit owner-authorized archival, a trusted Git-object entry point, exact PR provenance and an affirmative structured verifier receipt. Re-run the negative controls on the final SHA. A reminder hook or an agent's successful exit alone cannot mark a task accepted.

Historical bootstrap policy (superseded by the autonomous merge policy in AGENTS.md): for protected changes, GitHub disallows self-approval on a PR opened with the owner's account. The controller must remain blocked unless a qualifying independent approval exists. Use a separately authorized delivery identity for later tasks requiring owner review. This session authorizes no account or branch rules changes.

## Session observations

The baseline commit passed hosted CI but the overlapping-attempt test failed locally. The hardened test holds a latch and exercises timeout independently. The stacked product commit initially passed direct unit discovery while hosted CI caught a module resolution error in the exact-head gate. Preserve failed runs when reporting the final candidate. Human approval and a second accepted task remain necessary to qualify autonomous task selection.

Stage 0 pilot results and client evidence live with the product increment. These are engineering observations from one bootstrap session. A before/after claim about autonomous delivery requires comparable future task runs, including failures and interventions.

The supervisor-loss regression was independently raised during review. A native process-group guard now monitors both a completion pipe and a monotonic deadline. A real supervisor-kill fixture first failed on the prior implementation, then passed with the guard, alongside the ordinary timeout fixture. The guarantee covers processes in the native group. A deliberately detached process needs stronger OS containment. See [harness evaluation](evaluation.md) for the failure controls and the first live correction.

## Post-CLI reconciliation at 144b5f2a

PRs #168, #169 and #170 have merged into main. The shared local ledger still
holds citation-replay at af072aa3. GitHub records #169's merged PR head as
90788055 and its squash commit as 19b5861b. The verifier receipt belongs to
the earlier head. Preserve that claim and its evidence. Next governance task:
design and review reconciliation for externally merged revisions with fresh
independent evidence. Native-baselines remains planned. The two-question pilot
does not qualify Stage 1 or autonomous task selection.

The Rust workflow introduced by #170 made a second CI job part of acceptance.
At 144b5f2a the controller accepted four fixtures with missing, skipped,
failed or stale Rust job evidence. The updated controller rejects all four.
The protected-path fixture also exposed omitted Rust verification inputs
and benchmark replay inputs. Keep both regression controls with the gates.

## Disposable controller recovery rehearsal

On 2026-11-29, starting from main at `18e66b14`, the focused rehearsal passed in 24.474 seconds. Reproduce it from the repository root with:

```sh
(cd engineering && python3 -B -m unittest -v runner_test.RunnerTest.test_squash_merge_recovery_after_restart)
```

The test terminated the controller front end while the native fixture held its lease. A fresh process rejected a second claim and recovered the original claim identifier. The supervisor finished exactly one implementation attempt. A separate verifier fixture supplied the candidate receipt. Fresh controller processes checked PR readiness and reconciled a real local squash commit against simulated GitHub responses. Substituted head, substituted run, superseding failure and skipped job were each rejected. The eligible response recorded one integration, and a repeated integration left that record unchanged.

The real ledger was inspected read-only. Its claim `422dad40d35d8d36aeba9c33d0c9b157` still records `af072aa3`. [PR #169](https://github.com/mortenbroesby/astrograph/pull/169) merged `90788055` as `19b5861b`. Applying the rehearsal’s exact-head check leaves the live claim pending. The owner can separately authorize archival of that claim without granting completion credit. Acceptance of the later revision requires independent evidence for its actual head.
