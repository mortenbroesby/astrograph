# local-workspace-package-exports Specification

## Purpose

Resolve a supported literal export of an installed local workspace package to a current declared function, with exact checkout-local evidence from the package manifest and call.

## Requirements

### Requirement: Follow a named call through a verified local workspace export

Astrograph SHALL resolve a verified named call through one exact literal export subpath of an installed local workspace package when the package link, manifest and final declaration can be verified in the active checkout.

#### Scenario: An installed workspace exposes a directly exported function

- **WHEN** a caller uses a named import through a supported package subpath
- **THEN** the existing call operations identify the exact final declaration and report evidence from the call and export manifest

#### Scenario: A linked checkout changes only the package export

- **WHEN** a workspace manifest redirects the package subpath to another same-named implementation
- **THEN** each checkout's call follows its own verified implementation and reports its own manifest evidence

#### Scenario: The package route cannot be verified

- **WHEN** an installed package link or export target is missing, external, ambiguous, conditional or unsupported
- **THEN** the operation discloses uncertainty and avoids claiming a final declaration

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
