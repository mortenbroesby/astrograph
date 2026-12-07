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
