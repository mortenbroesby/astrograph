# How agents work on Astrograph

Every change starts with an agreed outcome. The team writes down what someone should be able to do, an example that fails today, which files may change, and what evidence will count as success. That agreement is the **contract**. It gives the person building the change and the person checking it the same definition of done. [Roadmap](https://github.com/mortenbroesby/astrograph/blob/main/specs/roadmap.md) · [Task registry](../engineering/tasks.json)

## Who does what?

```mermaid
flowchart LR
    Owner["Human owner"] -->|Approves direction| Main["Main agent"]
    Planner["Planner"] -->|Proposes a contract| Main
    Main -->|Coordinates through| Controller["Controller script"]
    Controller -->|Assigns scoped work| Builder["Implementer"]
    Controller -->|Requests independent review| Reviewer["Verifier"]
```

- **Human owner** sets direction and decides questions involving permissions, deployment, irreversible actions, or consequential architecture.
- **Planner** turns an approved milestone into a proposed contract. It explains who benefits and what evidence would change its recommendation. An existing approved contract can go straight to implementation.
- **Main agent** owns delivery. It checks for an existing owner, coordinates the work, commits the scoped change, follows the pull request through review, and confirms the merge.
- **Controller** is a reviewed Python program. It records ownership in a shared ledger, freezes the agreed scope and acceptance criteria, and associates verification with a specific Git commit.
- **Implementer** works in the assigned checkout, starts from the failing example, and exercises the developer action after making the change.
- **Verifier** works read-only. It independently inspects the submitted commit, tests the intended action, tries a counterexample, and reports what the evidence supports.

The repo defines three specialist roles. Codex can load their role files directly. In Copilot, the coordinator follows the same engineering task skill and uses a fresh read-only verifier. [Role definitions](../.codex/agents/) · [Engineering task skill](../.agents/skills/engineering-task/SKILL.md)

## How one change reaches main

```mermaid
flowchart TD
    Claim["Reserve one contract in its own worktree"] --> Build["Make the change and commit it"]
    Build --> Submit["Submit the commit and open a draft PR"]
    Submit --> Check["Run checks and obtain independent review"]
    Check -->|Revision needed| Build
    Check -->|Accepted| Ready["Mark PR ready and read external reviews"]
    Ready -->|Finding requires a fix| Build
    Ready -->|Reviews complete and checks pass| Merge["Squash merge the reviewed commit"]
    Merge --> Record["Confirm merge and record completion"]
```

A **worktree** is a separate checkout with its own branch. Independent contracts can run side by side when their scopes and dependencies allow it. After an interruption, the main agent checks the ledger, branch, and pull request and resumes the existing claim. [Controller guide](../engineering/controller.md#coordinate-linked-worktrees)

For example, suppose a source citation points one line too low. The implementer shows that the corrected citation lands on the intended line. The verifier also tries a deliberately shifted citation and checks that the test rejects it. A new commit needs fresh evidence. Before merging, the main agent reads the enabled external code and security reviews for that exact commit and resolves actionable findings. [Verification procedure](../.agents/skills/engineering-task/SKILL.md#read-only-evidence) · [External review requirements](../engineering/controller.md#check-external-pr-reviews)

To follow a change, read its **contract** for the promise, its **pull request** for the evidence and remaining gaps, and the **controller ledger** for current ownership.
