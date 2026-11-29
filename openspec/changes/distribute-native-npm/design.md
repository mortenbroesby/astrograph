## Decisions

Preserve the public package name and command. Publish version-matched native packages, selected by npm OS and CPU metadata. Keep installation possible with lifecycle scripts disabled. A small launcher preserves argv, stdio, signals and exit behavior. Align the shipped binary version with the package version. Stage only targets with matching execution evidence.

The previous release used GitHub Actions ci.yml, the npm environment, trusted publishing, a smoke test of the exact tarball, a tagged retry and a registry digest readback. Reuse those steps at the historical workflow identity. Replace the TypeScript build with locked native builds and assemble the platform packages first. Verify each version and digest before publishing the wrapper as the verified release. Retry a partial release by checking each already published artifact against the original digest. Stop on a mismatch. Verify trusted-publisher bindings for every package before public execution. Test upgrades under a temporary registry before the public wrapper is published to latest.

[Prior successful publication](https://github.com/mortenbroesby/astrograph/actions/runs/34284138440) · [Historical workflow](https://github.com/mortenbroesby/astrograph/blob/2da87747f1414bc04daf7c1253197310564877ca/.github/workflows/ci.yml)

## Delivery sequence

The first contract stages local native packages, tests the installation journey and uses a temporary registry. The publication contract follows independent verification. Public publication, permission changes and promotion to latest require owner authorization.
