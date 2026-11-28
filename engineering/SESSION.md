# Bootstrap handoff

Task #167. Starting revision 951e53c. The owner moved the default branch from reimplementation to main at the same commit during bootstrap. The original TypeScript snapshot is available at 2da8774. No migration of product priorities was needed.

The first review increment contains developer infrastructure and an approved Stage 0 task contract. The second is the implementation of citation-replay. Find both draft PRs through issue #167. Use their current heads for verification. Human decisions pending are bootstrap trust, review of gate changes and merging. Branch protections and deployments require separate authorization.

Native roles share instructions. Separate Codex executions enforce read-only or workspace-write at launch. The runner records attempts before execution, serializes work across linked local worktrees and binds acceptance to a candidate. The controller runs checks and opens the PR. Use the runner status and remote PR to distinguish submitted work, a passing check and an accepted merge.

The owner can run the candidate gate on a clean checkout using Python 3.11+, Git and Node. Product replay additionally needs ripgrep and sed. Reproduce the runner controls with python3 -B -m unittest discover -s engineering -p runner_test.py. Local hook smoke exercises Stop, Interrupt and recursive-stop inputs. Actual lifecycle delivery depends on the native client's configured trust in repository hooks.
