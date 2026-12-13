## ADDED Requirements

### Requirement: Frozen criterion identity

The controller SHALL accept opt-in candidate criteria by stable ID bound to the exact candidate and frozen contract digest. It SHALL preserve the legacy string protocol and require unique, complete, passing, evidenced rows in both protocols.

#### Scenario: Report omits long prose

- **WHEN** a reviewer sees each full frozen criterion and returns its ID with passing evidence under the matching pins
- **THEN** the controller resolves every row without asking the reviewer to copy the prose

#### Scenario: Evidence belongs elsewhere

- **WHEN** IDs are duplicated, missing, unknown or mixed with legacy rows, or either pin differs
- **THEN** the controller refuses acceptance and preserves the original claim

### Requirement: Evidence available at the designated stage

New delivery plans SHALL distinguish proof on the candidate from replay on the actual merge. Admission SHALL require a testable developer action and counterexample. Completion SHALL require all applicable stages.

#### Scenario: Future artifact

- **WHEN** candidate acceptance requires installing the future squash
- **THEN** admission identifies the circular dependency before charging an attempt and requires a separately tracked merged replay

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

The coordinator SHALL resume the same delivery for in-scope corrections and reviewed compatible amendments. The controller SHALL preserve prior evidence and enforce ownership, budget, scope, independent review and exact-head checks.

#### Scenario: Additional renderer required

- **WHEN** a bounded search fix loses a fitting hit and requires a file outside the claim
- **THEN** block the extra write pending reviewed scope and conflict checks, then verify the corrected head against both old and new cases

#### Scenario: Concurrent change

- **WHEN** another session changes the head, owner or reservation during amendment
- **THEN** refuse the stale operation without replacing the claim or opening another PR

### Requirement: Recoverable journey and durable learning

A fresh session SHALL receive a read-only reconciliation of intent, eligibility, owner, PR, evidence gaps and next action. Guidance SHALL direct each role to the responsible record. Recurring friction SHALL require a regression and a later delivery demonstrating the remedy.

#### Scenario: Missing workspace

- **WHEN** an approved task has an active claim with a missing path
- **THEN** identify the owner and reconciliation step without releasing the reservation or inferring completion

#### Scenario: Guidance alone

- **WHEN** instructions describe a remedy but the historical failure still reproduces
- **THEN** keep the friction unresolved and withhold epic completion
