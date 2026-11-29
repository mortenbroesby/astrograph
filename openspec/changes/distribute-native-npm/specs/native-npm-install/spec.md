## ADDED Requirements

### Requirement: Numeric release versions

The astrograph npm package and its two native executables SHALL use matching plain major.minor.patch versions, starting at 2.0.0.

#### Scenario: Reject a suffixed release version

- **WHEN** a pack or publish input includes a prerelease suffix or build metadata
- **THEN** validation fails before packing or writing to a registry

### Requirement: Install both native Mac targets from one package

Staging SHALL pack the existing astrograph package once with the reviewed executables at bin/darwin-arm64/astrograph and bin/darwin-x64/astrograph. Both native jobs SHALL install the same archive with lifecycle scripts disabled.

#### Scenario: Retrieve exact source after installation

- **WHEN** a developer installs the staged release on Apple Silicon or Intel macOS from a disposable registry in a clean prefix
- **THEN** the selected executable matches the corresponding reviewed binary byte for byte, reports the package version and passes the native stdio retrieval checks for source bytes, coverage, response budget and shutdown

#### Scenario: Reject an unusable release

- **WHEN** staging encounters a malformed or incomplete bundle
- **THEN** it rejects the archive before upload
- **WHEN** the CLI runs on an unsupported host or its selected executable is missing
- **THEN** invocation exits nonzero with an actionable diagnostic

#### Scenario: Upgrade and roll back

- **WHEN** a developer upgrades to the staged version and rolls back in a disposable registry
- **THEN** the installed command invokes the expected version after each transition

### Requirement: Verify the published archive

The two native jobs SHALL upload their tested archive as native-npm-darwin-arm64 and native-npm-darwin-x64 respectively. Both copies SHALL match the original packed bytes. Public promotion requires separate owner authorization.

#### Scenario: Interrupted publication

- **WHEN** a tagged release is retried and the version is present
- **THEN** a matching digest can be reused and a mismatched digest stops the release before promotion
