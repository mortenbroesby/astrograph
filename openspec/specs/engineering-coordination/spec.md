# engineering-coordination Specification

## Purpose

Allow independent engineering contracts to run concurrently in linked worktrees while preserving shared task ownership, dependency receipts and review evidence.

## Requirements

### Requirement: Concurrent local contract ownership

The controller SHALL give each linked worktree at most one active claim and atomically reserve eligible, independent contracts across the local clone. A surviving attempt or an unresolved claim SHALL retain ownership across controller restarts.

#### Scenario: Independent worker makes progress

- **WHEN** one worktree has a running worker and a second worktree requests an approved independent contract with completed dependencies
- **THEN** the second worktree can claim and run that contract while the first worker continues

#### Scenario: Competing claims

- **WHEN** two worktrees race for the same contract or overlapping write scope
- **THEN** at most one conflicting claim is admitted and both owners can inspect the outcome

### Requirement: Durable integration history

The controller SHALL preserve exact-candidate review, dependency and integration evidence across concurrent activity and upgrades.

#### Scenario: Migration during a legacy claim

- **WHEN** a repository still has a live legacy claim
- **THEN** its owner can finish using the installed controller and new claims cannot bypass its ownership

#### Scenario: Completed dependencies

- **WHEN** independent worktrees finish contracts and integrate their reviewed candidates
- **THEN** both receipts survive and dependent contracts become eligible only after all required integrations

### Requirement: Verified conditional outcomes

The controller SHALL record a contract's explicitly permitted outcome only when the independent verifier accepts its required evidence on the exact candidate and ordinary integration checks pass. An outcome-gated dependency SHALL require the reviewed qualifying outcome.

#### Scenario: Qualification reaches its approved stop

- **WHEN** a frozen qualification rule requires stopping and the exact candidate records verifiable results and the required stop
- **THEN** the qualification can integrate as stopped and the dependent measured comparison remains ineligible

#### Scenario: Qualification permits measurement

- **WHEN** every required arm meets the frozen qualification rule and the qualifying outcome is independently verified and integrated
- **THEN** the comparison can become eligible subject to its remaining dependencies and ownership checks

#### Scenario: Unsupported comparison claim

- **WHEN** a candidate asserts measured savings without the comparison evidence or presents an outcome receipt for a different candidate
- **THEN** the claimed outcome is rejected and cannot unlock the measured comparison

### Requirement: Worker launch readiness

The controller SHALL check declared mechanical prerequisites for the selected role in its actual sandbox before charging the role's attempt. It SHALL keep a bounded diagnostic record of failed preflights. A launched review retains its independent acceptance and retry requirements.

#### Scenario: Missing or inaccessible prerequisite

- **WHEN** a required executable or verifiable input is inaccessible to the selected role
- **THEN** the controller identifies the missing prerequisite and records a preflight failure without launching or charging the role

### Requirement: Precise scope and acceptance pins

Claim conflicts and candidate submission SHALL use consistent exact-file and directory-subtree semantics. Refreshed submission SHALL preserve the frozen contract and its acceptance inputs.

#### Scenario: Similar file names and shared directories

- **WHEN** two otherwise independent contracts name distinct files with a common prefix
- **THEN** their names alone do not conflict, while a directory claim containing either file continues to conflict

#### Scenario: Unrelated change to scheduling

- **WHEN** main advances through a scheduling-only edit outside the pinned acceptance inputs
- **THEN** refreshed submission can pass if the candidate is in scope and all other checks hold, while a change to pinned acceptance still blocks it

### Requirement: Read-only controller guidance

The controller SHALL explain selection and resumption blockers with the available owner, revision and next authorized action. Explaining a blocker SHALL leave claims, attempts and PRs untouched.

#### Scenario: Interrupted or already integrated work

- **WHEN** an operator requests guidance for a live attempt, exhausted claim, or matching merged PR
- **THEN** the controller distinguishes these states, reports the evidence or missing input, and identifies who can advance it

### Requirement: Evidence for progressive autonomy

A proposal to expand engineering autonomy SHALL identify the approved outcome, the responsible owner, the existing contract and trust boundary, the demonstrated transitions, and the next unresolved decision. Reviewers SHALL distinguish controller fixtures, live delivery records and comparative agent-behavior evidence.

#### Scenario: An approved contract reaches integration

- **WHEN** a maintainer audits a completed delivery
- **THEN** the record links the approved contract, implementation, independent verdict, exact candidate checks and confirmed merge, and identifies any human intervention

#### Scenario: Delivery stops or a competing worker appears

- **WHEN** verification fails, the budget is exhausted or another worker requests an overlapping claim
- **THEN** the reviewer checks evidence that the controller preserved ownership, recorded the failure and exposed a bounded next action or owner decision before accepting the demonstration

#### Scenario: A friction fix passes a regression test

- **WHEN** a deterministic regression passes after an observed failure
- **THEN** the evidence supports the repaired mechanism and any claim about agent success, time, cost or interventions requires comparable agent runs including failures

### Requirement: Frozen criterion identity

The controller SHALL accept opt-in candidate criteria by stable ID bound to the exact candidate and frozen contract digest. It SHALL preserve legacy string receipt checks and require exactly one passing, evidenced row per unique opt-in ID.

#### Scenario: Report omits long prose

- **WHEN** a reviewer sees each full frozen criterion and returns its ID with passing evidence under the matching pins
- **THEN** the controller resolves every row without asking the reviewer to copy the prose

#### Scenario: Evidence belongs elsewhere

- **WHEN** IDs are duplicated, missing, unknown or mixed with legacy rows, or either pin differs
- **THEN** the controller refuses acceptance and preserves the original claim

### Requirement: Evidence available at the designated stage

New staged delivery plans SHALL distinguish candidate proof from replay on the actual merge. For plans that opt into `candidate_evidence`, the controller SHALL require a proof source for each stable criterion and a testable action and counterexample. Independent review SHALL check the actual commands and artifacts, including mislabeled declarations and legacy prose. Completion SHALL require all applicable stages.

#### Scenario: Future artifact

- **WHEN** an opt-in plan declares `actual-squash` as a candidate proof source
- **THEN** admission rejects the declaration before reservation or attempt and directs the planner to track the obligation as a separate merged replay

#### Scenario: Command needs a future artifact

- **WHEN** a command labeled `candidate` or described in a legacy plan requires the actual future squash
- **THEN** independent review identifies the unavailable proof and requires contract correction through the applicable reviewed process

#### Scenario: Merge succeeds and replay fails

- **WHEN** the installed merged revision fails the developer action
- **THEN** retain the integration receipt and keep the journey open with evidence, an owner and a next action

### Requirement: Independent outcome classification

Reviewers SHALL distinguish observed product behavior, evidence availability and experiment disposition. A stopped result SHALL satisfy only dependencies allowing that outcome.

#### Scenario: Expected refusal

- **WHEN** the installed client rejects selection of the replaced checkout as required
- **THEN** evidence of that refusal satisfies the negative check while an unexecuted check receives no credit

#### Scenario: Stop is reproducible

- **WHEN** authenticated observations prove the frozen stop rule and all required evidence is present
- **THEN** record stopped, preserve consumed attempts and withhold qualification and savings claims

### Requirement: Continuous delivery across corrections

The coordinator SHALL resume the same delivery for in-scope corrections. A live claim that needs changed scope or acceptance SHALL use reviewed contract reconciliation through the existing successor process. The isolated amendment experiment grants no live amendment authority. The controller SHALL preserve prior evidence and enforce ownership, budget, scope, independent review and exact-head checks.

#### Scenario: Additional renderer required

- **WHEN** a bounded search fix loses a fitting hit and requires a file outside the claim
- **THEN** block the extra write, use a reviewed successor that accounts for scope and conflicts, and verify the corrected head against both old and new cases

#### Scenario: Concurrent change

- **WHEN** another session changes the head, owner or reservation during reconciliation
- **THEN** re-establish the current delivery state before making a change and preserve the original claim and PR history

### Requirement: Recoverable journey and durable learning

A fresh session SHALL receive a read-only reconciliation of intent, eligibility, owner, PR, evidence gaps and next action. Guidance SHALL direct each role to the responsible record. Recurring friction SHALL require a regression and a later delivery demonstrating the remedy.

#### Scenario: Missing workspace

- **WHEN** an approved task has an active claim with a missing path
- **THEN** identify the owner and reconciliation step without releasing the reservation or inferring completion

#### Scenario: Guidance alone

- **WHEN** instructions describe a remedy but the historical failure still reproduces
- **THEN** keep the friction unresolved and withhold epic completion

### Requirement: Retire historical contracts without granting delivery credit

The controller SHALL consider only active queue entries for new work. Retired IDs SHALL remain discoverable by explicit diagnosis. The repository SHALL reject duplicate IDs within or across the queue and archive. Retirement SHALL preserve original contracts, existing receipts, current ownership, pending replay obligations and the order of retained work.

#### Scenario: An archived approval has no completion receipt

- **GIVEN** a historical approved contract and an active task that depends on it
- **WHEN** a caller requests the historical ID or asks for the next task
- **THEN** the historical task cannot be selected and diagnosis distinguishes it from an unknown ID
- **AND** the dependency stays blocked until a matching integration receipt with any required outcome is present

#### Scenario: A frozen consumer reads a historical input

- **GIVEN** a frozen benchmark that authenticates its own reader and reads a contract from the original path
- **WHEN** a maintainer retires historical work
- **THEN** the benchmark can still read the identical contract and the controller cannot schedule it again
