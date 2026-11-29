## ADDED Requirements

### Requirement: Numeric release versions

The astrograph npm package and its universal native executable SHALL use matching plain major.minor.patch versions, starting at 2.0.0.

#### Scenario: Reject a suffixed release version

- **WHEN** a pack or publish input includes a prerelease suffix or build metadata
- **THEN** validation fails before packing or writing to a registry

### Requirement: Install both native Mac targets from one package

Staging SHALL pack the existing astrograph package once with its npm bin pointing directly to one universal Mach-O at package/bin/astrograph in the tgz. Staging SHALL verify that its x86_64 and arm64 slices correspond to the exact reviewed Rust builds and check both with `lipo -verify_arch x86_64 arm64`. Both native jobs SHALL install the same archive with lifecycle scripts disabled.

#### Scenario: Inspect the native artifacts and npm archive

- **WHEN** either native job submits an artifact for release verification
- **THEN** the artifact SHALL contain exactly one tgz. Its manifest SHALL map the astrograph command to bin/astrograph, list only darwin for os and list exactly arm64 and x64 for cpu.
- **AND** the archive SHALL contain package/bin/astrograph as its sole executable and may contain normal package metadata, README and license files.
- **AND** verification SHALL reject absent or extra tgzs, a missing executable, JS/bootstrap launchers, extra native binaries, platform packages and package dependencies.

#### Scenario: Retrieve exact source after installation

- **WHEN** a developer installs the staged release on Apple Silicon or Intel macOS from a disposable registry in a clean prefix
- **THEN** the installed executable matches the staged universal binary byte for byte, preserves native argv and exit status, reports the package version and passes the native stdio retrieval checks for source bytes, coverage, response budget and shutdown

#### Scenario: Reject an unusable release

- **WHEN** staging encounters a malformed executable or missing architecture slice
- **THEN** it rejects the archive before upload
- **WHEN** a developer attempts an installation on an unsupported platform
- **THEN** npm rejects the installation and identifies the unsupported platform

#### Scenario: Upgrade and roll back

- **WHEN** a developer upgrades to the staged version and rolls back in a disposable registry
- **THEN** the installed command invokes the expected version after each transition

### Requirement: Verify the published archive

The two native jobs SHALL upload their tested archive as native-npm-darwin-arm64 and native-npm-darwin-x64 respectively. Both copies SHALL match the original packed bytes. Public promotion requires separate owner authorization.

#### Scenario: Interrupted publication

- **WHEN** a tagged release is retried and the version is present
- **THEN** a matching digest can be reused and a mismatched digest stops the release before promotion
