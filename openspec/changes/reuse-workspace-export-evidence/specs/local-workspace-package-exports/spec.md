## ADDED Requirements

### Requirement: Preserve exact manifest evidence across repeated uses

Direct callee and live reference responses SHALL include the full verified manifest excerpt on the first row for a workspace binding. Repeated rows for that binding SHALL include its exact top-level exports object when uniquely locatable, otherwise the full excerpt. All emitted spans SHALL count toward the existing limits.

#### Scenario: An unrelated description dominates the manifest

- **WHEN** repeated uses of the same workspace binding fit with its full first proof and repeated exports maps
- **THEN** each use carries exact checkout-relative coordinates and current source within the existing budget

#### Scenario: A nested object resembles the active map

- **WHEN** unrelated metadata contains a copy of the active exports object
- **THEN** repeated evidence identifies the top-level object or conservatively retains the full manifest

#### Scenario: The binding changes or the remaining proof cannot fit

- **WHEN** a checkout retargets the package or the evidence exceeds a limit
- **THEN** no stale destination is reported and the existing partial coverage or error remains explicit
