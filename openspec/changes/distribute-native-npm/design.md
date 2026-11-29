## Decisions

Keep the existing unscoped npm package and command, `astrograph`. One npm tarball contains the launcher and the two locked Rust builds under `bin/darwin-arm64/astrograph` and `bin/darwin-x64/astrograph`. The launcher selects the executable for the current host. This increases download size and lets the owner use one package identity and one existing trusted publisher. Installation works with lifecycle scripts disabled.

Both Mac hosts install identical tarball bytes and exercise native stdio retrieval. The release owner manually dispatches the historical `ci.yml` workflow from the reviewed version tag with the staging run ID and the tarball SHA-256. Each job verifies the same source tree and fingerprint. After registry digest readback and clean default installs on both Macs, the workflow publishes a GitHub Release with the exact npm tarball, two checksummed archives made from its native executable bytes, and SHA256SUMS. A retry can reuse an existing version or asset only when its bytes match.

[Prior successful publication](https://github.com/mortenbroesby/astrograph/actions/runs/34284138440) · [Historical workflow](https://github.com/mortenbroesby/astrograph/blob/2da87747f1414bc04daf7c1253197310564877ca/.github/workflows/ci.yml)

## Delivery sequence

The first contract stages the single native npm package, tests the installation journey and uses a temporary registry. The publication contract follows independent verification. Public publication, permission changes and promotion to latest require owner authorization.
