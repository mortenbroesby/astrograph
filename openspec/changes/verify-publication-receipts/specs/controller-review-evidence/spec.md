## ADDED Requirements

### Requirement: Authenticate a publication for ordinary offline review

The trusted controller SHALL match a bounded optional local issue-comment receipt to GitHub and to the submitted contract's explicitly allowed publication issue before starting an ordinary verifier attempt. It SHALL provide the verified resource identity and digest so an offline reviewer can inspect the local evidence independently.

#### Scenario: Publication on the contracted issue
- **WHEN** the local receipt matches the live comment on the frozen issue and exact-head CI passes
- **THEN** the first verifier can read and assess the authenticated publication without an owner recovery action

#### Scenario: Wrong issue or changed content
- **WHEN** a supplied comment belongs elsewhere, has changed bytes or digest, or is presented through a symlink or outside the accepted bounds
- **THEN** the runner rejects the input before launching the worker or consuming an attempt

#### Scenario: Optional evidence absent
- **WHEN** no ordinary publication receipt was prepared
- **THEN** the existing verifier, exact-head CI binding, attempt budget and recovery routes retain their prior behavior
