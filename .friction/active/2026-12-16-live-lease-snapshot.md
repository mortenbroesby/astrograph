# Live worker changes the diagnosis snapshot

## Observation and evidence

[Verification on #815](https://github.com/mortenbroesby/astrograph/actions/runs/49738686002/job/153221887605)
failed in `test_independent_worktree_runs_while_worker_holds_lease`.
The snapshots around the first diagnosis differed by a worker process
group field. The assertion expects the entire temporary tree to stay
unchanged during a read-only diagnosis.

## Impact

The gate stopped after 4m43s. One hosted retry took 5m23s.

## Context

- Date: 2026-12-16
- Scope: Controller concurrency tests
- Task: [#815](https://github.com/mortenbroesby/astrograph/pull/815)
- Revision: 08e405eaca77dcb3a75ed2a37d9a7f0e612d9e30
- Paths: `engineering/runner_test.py`, `engineering/runner.py`
- Category: Test synchronization
- Severity: medium

## Hypothesis

The child can signal readiness before the parent saves its process group.
The diff is consistent with that ordering. The failing log cannot identify
the writer conclusively.

## Improvement and validation

Have the test wait within its existing deadline for both the child signal
and the recorded process group before taking the first snapshot. Exercise
delayed parent publication and verify that a deliberate write during
diagnosis still fails the unchanged assertion.

## Resolution

Open. The focused local test passed and the [unchanged retry](https://github.com/mortenbroesby/astrograph/actions/runs/49738686002/attempts/2)
passed. No controller behavior or assertion changed in this delivery.
