## ADDED Requirements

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
