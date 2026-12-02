## ADDED Requirements

### Requirement: Chat-approved review recovery

The controller SHALL accept an explicit approval from the supervising chat for a submitted claim with a rejected review or exhausted verification budget, bound to the exact claim, previous and proposed revisions, and recovery evidence digest. It SHALL retain the owner, reservation, original attempts and scope and SHALL allow one fresh independent review using the ordinary exact-head integration checks.

#### Scenario: An owner approves a bounded review recovery

- **WHEN** the supervising agent records the owner's explicit chat approval and the clean owning workspace presents the approved candidate and evidence
- **THEN** the controller archives the original attempts, retains the workspace reservation and admits one fresh exact-head review

#### Scenario: Approval or candidate changes

- **WHEN** the receipt, thread, claim, submitted scope, candidate or evidence differs, a previous attempt is still running, the proposed change is empty, or a usable accepted review already covers the proposed revision
- **THEN** the controller rejects recovery before replacing the active claim
