## Why

The published JavaScript CLI ends at astrograph@1.0.4-alpha.255. A developer should be able to install the Rust CLI with npm and use it across worktrees without building Rust. [Distribution issue](https://github.com/mortenbroesby/astrograph/issues/304)

## What Changes

Introduce the Rust implementation on the 2.0.0 release line. Stage 2.0.0-alpha.0 for the first preview. Reuse the verified npm deployment workflow for public delivery after native package selection and installed retrieval pass.

## Capabilities

### New Capabilities

- `native-npm-install` covers package selection, installed behavior and release integrity.

## Impact

Package staging and tests use Cargo release artifacts and npm. Public promotion affects existing JavaScript CLI users.
