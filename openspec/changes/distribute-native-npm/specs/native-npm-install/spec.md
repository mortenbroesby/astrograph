## ADDED Requirements

### Requirement: Numeric release versions

Public Rust CLI versions SHALL use three numeric SemVer components, starting at 2.0.0. The wrapper, platform packages and executable SHALL report the same version.

#### Scenario: Reject a suffixed release version

- **WHEN** a pack or publish input includes a prerelease suffix or build metadata
- **THEN** staging fails before any registry write

### Requirement: Install a version-matched native CLI

The npm package SHALL install the native CLI for an advertised host without a Rust compiler or package lifecycle scripts.

#### Scenario: Retrieve exact source after installation

- **WHEN** a developer installs an exact Rust release version on an advertised target
- **THEN** the installed CLI reports that version and passes the native stdio retrieval scenario including exact bytes, response budget and shutdown

#### Scenario: Platform binary unavailable

- **WHEN** the platform package is unavailable
- **THEN** invoking the CLI fails with an actionable diagnostic and a nonzero exit status

### Requirement: Verify every published artifact

Public releases SHALL smoke test immutable tarballs, publish the matching platform packages first and verify their registry bytes before promoting the wrapper.

#### Scenario: Interrupted publication

- **WHEN** a tagged release is retried with some versions already present
- **THEN** matching digests can be reused and a mismatched digest stops the release before promotion
