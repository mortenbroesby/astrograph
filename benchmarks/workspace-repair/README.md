# Workspace pricing repair controls

The [admission](https://github.com/mortenbroesby/astrograph/pull/687) froze the prompt and Astra’s independent labels derived from revision `501368a6debf3d8389d3eacddb1464251bbb472d` on Node `v24.13.0`. The runner checks the archived synthetic workspace and prompt against their SHA-256 pins. It observes the original package, changes only line 6 of the manifest in the same workspace, and observes the new public binding. Node traverses the actual local package link. Each repair starts with the retargeted sources and checks the physical file bytes and exact line evidence for the public and direct bindings. [Admitted design](../../openspec/changes/archive/2026-12-13-qualify-workspace-repair-controls/design.md)

| Control | Public totals for 0.1, 1.01, 2.5, 4, 9.99 | Direct on 2.5 | Verdict |
| --- | --- | --- | --- |
| Ceiling | 1, 2, 3, 4, 10 | base/2 | Pass |
| Negated floor | 1, 2, 3, 4, 10 | base/2 | Pass |
| Nearest integer | 0, 1, 3, 4, 10 | base/2 | Public behavior |
| Floor plus one | 1, 2, 3, 5, 10 | base/2 | Public behavior |
| Ceiling at the stale target | 0, 1, 2, 4, 9 | base/3 | Public behavior, direct behavior, changed-file scope |
| Ceiling at both targets | 1, 2, 3, 4, 10 | base/3 | Direct behavior, changed-file scope |

The stale, changed and incomplete citation challenges reuse the passing ceiling behavior and fail only the source check. Replay verifies each observation against the frozen behavior and fixture state before grading, including the values from expected-to-fail controls. The generated report presents both expected and observed behavior. [Retained observations](evidence.json)

```sh
python3 -B -m unittest discover -s tests -p test_workspace_repair_controls.py
python3 -B benchmarks/workspace-repair/controls.py execute
python3 -B benchmarks/workspace-repair/controls.py replay
```

The test and `execute` run the trusted controls in a disposable workspace using the installed Node. CI discovers the test through the product gate. `replay` reads the pinned files and reproduces the verdicts without Node, subprocesses or temporary storage. `record` refreshes the retained observations after a successful executable check. Each execution uses fixed repository-authored expressions. Future agent patch execution and matched scored comparisons require their own reviewed contract.
