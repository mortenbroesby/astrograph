# How agents work on Astrograph

Every change starts with an agreed outcome. The team writes down what someone should be able to do, an example that fails today, which files may change, and what evidence will count as success. That agreement is the **contract**. It gives the person building the change and the person checking it the same definition of done. [Roadmap](https://github.com/mortenbroesby/astrograph/blob/main/specs/roadmap.md) · [Task registry](../engineering/tasks.json)

## Who does what?

- **Human owner** sets direction and decides questions involving permissions, deployment, irreversible actions, or consequential architecture.
- **Planner** turns an approved milestone into a proposed contract. It explains who benefits and what evidence would change its recommendation. An existing approved contract can go straight to implementation.
- **Main agent** owns delivery. It checks for an existing owner, coordinates the work, commits the scoped change, follows the pull request through review, and confirms the merge.
- **Controller** is a reviewed Python program. It records ownership in a shared ledger, freezes the agreed scope and acceptance criteria, and associates verification with a specific Git commit.
- **Implementer** works in the assigned checkout, starts from the failing example, and exercises the developer action after making the change.
- **Verifier** works read-only. It independently inspects the submitted commit, tests the intended action, tries a counterexample, and reports what the evidence supports.

The repo defines three specialist roles. Codex can load their role files directly. In Copilot, the coordinator follows the same engineering task skill and uses a fresh read-only verifier. [Role definitions](../.codex/agents/) · [Engineering task skill](../.agents/skills/engineering-task/SKILL.md)

## How one change reaches main

```mermaid
stateDiagram-v2
    state "Approved contract" as Approved
    state "Claimed in a worktree" as Claimed
    state "Implementing" as Implementing
    state "Candidate submitted" as Submitted
    state "Independent verification" as Verifying
    state "Exact-head candidate review" as Reviewing
    state "Blocked pending owner decision" as Blocked
    state "Merged on GitHub" as Merged
    state "Integration recorded" as Integrated
    [*] --> Approved
    Approved --> Claimed : Controller reserves eligible work
    Claimed --> Implementing
    Implementing --> Submitted : Coordinator commits candidate
    Submitted --> Verifying : Exact candidate checks pass
    Submitted --> Implementing : Checks require a revision
    Verifying --> Implementing : Revise within budget
    Verifying --> Blocked : Verification budget exhausted
    Blocked --> Verifying : Owner authorizes eligible recovery
    Verifying --> Reviewing : Verifier accepts the candidate
    Reviewing --> Implementing : Address actionable findings
    Reviewing --> Merged : Candidate review, independent verification and checks pass on the same head
    Merged --> Integrated : Controller confirms the merge
    Integrated --> [*]
```

A **worktree** is a separate checkout with its own branch. Independent contracts can run side by side when their scopes and dependencies allow it. After an interruption, the main agent checks the ledger, branch, and pull request and resumes the existing claim. [Controller guide](../engineering/controller.md#coordinate-linked-worktrees)

For example, suppose a source citation points one line too low. The implementer shows that the corrected citation lands on the intended line. The verifier also tries a deliberately shifted citation and checks that the test rejects it. The implementer in explicit review mode or a designated reviewer inspects the exact candidate for correctness, regressions and security issues. The main agent resolves actionable findings and obtains fresh evidence for a new commit. [Verification procedure](../.agents/skills/engineering-task/SKILL.md#read-only-evidence) · [Candidate review](../engineering/controller.md#review-the-exact-candidate)

To follow a change, read its **contract** for the promise, its **pull request** for the evidence and remaining gaps, and the **controller ledger** for current ownership.

## How close are we to the target architecture?

[Issue #414](https://github.com/mortenbroesby/astrograph/issues/414) describes three connected activities. The delivery path has run on real contracts. People and agents also use the planning and improvement paths today. Their repeatability with minimal human coordination remains an open measurement.

| Path in the target | What we can demonstrate | What would close the evidence gap |
| --- | --- | --- |
| Approved contract through verified integration | A fresh reviewer traced one live delivery end to end. Nine merged contracts have replayable worker histories. Native role profiles, skills and sandbox selection perform the issue’s “agent factory” function. | Follow contracts selected before their outcomes are known, retaining stalled and abandoned work. Record when a person actually had to step in. |
| Integration back to prioritization | The roadmap, priority index and eligibility checks guide the coordinator. The human owner retains strategic decisions. | Trace one integration result to the next eligible contract, including the reason for selecting it and any owner decision needed. |
| Friction through improvement and back to execution | A real corpus preparation failure led to a reviewed fix and a regression check covering 693 files. | Choose a recurring failure, freeze the comparison, and observe comparable agent tasks before and after the fix. Record failures, retries and interventions alongside successful runs. |

These observations can use the existing controller and roles. Broader permissions or deployment changes require a separate owner decision. [Architecture and ownership](../engineering/DESIGN.md#developer-agent-system) · [Delivery and recovery audit](../engineering/backlog/414.md) · [Nine-delivery comparison](../engineering/evaluation.md#repeated-delivery-on-the-frontend-trace-contracts)

## Set up delivery evaluation

The historical audit follows workers across claim recoveries. For nine merged deliveries it counted 19 implementer launches and 20 verifier launches. The prospective pilot starts earlier, when a contract receives queue approval. This lets a maintainer see a selected contract even if it never reaches a PR. Approval can precede eligibility to run because dependencies or an existing claim can still block work. [Historical audit](../engineering/evaluation.md#repeated-delivery-on-the-frontend-trace-contracts)

From a full clone, use Git and Python 3.11 or newer. From the repository root run:

```sh
git fetch origin main
python3 engineering/evidence/replay_deliveries.py
python3 engineering/evidence/prospective_deliveries.py origin/main
```

The first command after the fetch prints historical totals. The second prints JSON with the registration commit, the report revision and the enrolled contracts. Save the report revision to reproduce that snapshot later. An empty list at registration means no contract has enrolled yet.

### How to keep improving the workflow

1. **Enroll from Git history.** Registration begins with the first main commit adding the observations file. Exclude contracts approved at registration. Scan later first-parent queue revisions in order. Take the first three distinct additional IDs seen as approved, using queue order for ties. Keep each ID even if its status changes later. Three is the size of this pilot.
2. **Record evidence as work happens.** The coordinator proposes an entry keyed by the enrolled task ID in the [observations file](../engineering/evidence/delivery-observations.json). Record the observed status, its source, and any directly evidenced human decisions. A missing entry appears as `unobserved`. For example, an open task awaiting an owner decision can have this entry once a real source is available:

   ```json
   {
     "example-task": {
       "status": "open",
       "evidence": "Permalink to the open claim or PR handoff",
       "interventions": [],
       "intervention_coverage": "unknown"
     }
   }
   ```

   Use `open`, `integrated`, `stopped` or `abandoned` for status. For a witnessed intervention, append an object with `reason` and `evidence` and set coverage to `partial`. Retain earlier events when updating status. An empty list means no event was documented. A worker launch or GitHub account name alone cannot identify human involvement.
3. **Verify the change.** Commit the observation on a branch based on main and run the prospective command with `HEAD`. It reads committed files at that revision. Have a fresh reviewer check the source, claim ancestry and exact candidate. Keep private chat contents, local paths and credentials out of evidence. Merge through the normal PR checks.
4. **Decide what to change.** Review all enrolled rows, including open or abandoned contracts. Use a recurring, documented difficulty to propose one bounded improvement. Repeat the same measurement afterward. Global intervention totals and unattended completion rates remain unknown while coverage is partial or unknown.
