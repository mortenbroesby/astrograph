## Decisions

Keep the existing unscoped npm package and command, `astrograph`. One npm tarball exposes a universal Mach-O executable directly through `bin/astrograph`. Assemble the Intel and Apple Silicon release builds with Apple's `lipo -create`. macOS selects the native slice at launch. npm's `os` and `cpu` fields advertise the supported hosts. The package needs one registry identity, one numeric version and no install script.

## Distribution precedents

GitHub Copilot CLI 1.0.117 declares eight separately named native optional dependencies. Codex CLI 0.172.0 aliases its platform dependencies to suffixed versions of the same package name. Both approaches select smaller downloads for a wider OS matrix. The Codex approach would add multiple public version variants to this numeric-only Mac release. [Copilot manifest](https://registry.npmjs.org/@github%2fcopilot/1.0.117) · [Codex manifest](https://registry.npmjs.org/@openai%2fcodex/0.172.0)

PhotoCraft builds both Mac targets, joins them with `lipo`, and releases its standalone CLI as a universal archive with checksums. We adopt its universal executable layout for both npm and GitHub Releases. Its Developer ID signing and notarization are separate release capabilities. On Intel macOS an npm 11.6.2 feasibility test packed a universal executable, installed it offline in a clean global prefix with scripts disabled, verified byte identity, and exercised a Unicode argument and a nonzero exit. The actual Astrograph release requires native execution on both hosts. Revisit Codex-style version aliases if additional operating systems or measured download costs justify splitting the artifacts. [PhotoCraft release engineering](https://github.com/storytold/photocraft/blob/cf0753ad7b42547215205de67cf6f2aae30ec52e/docs/releasing.md)

Both Mac hosts install identical tarball bytes and exercise native stdio retrieval. The release owner manually dispatches the historical `ci.yml` workflow from the reviewed version tag with the staging run ID and the tarball SHA-256. Each job verifies the same source tree and fingerprint. After registry digest readback and clean default installs on both Macs, the workflow publishes a GitHub Release with the exact npm tarball, one checksummed universal archive containing the same executable, and SHA256SUMS. A retry can reuse an existing version or asset only when its bytes match.

[Prior successful publication](https://github.com/mortenbroesby/astrograph/actions/runs/34284138440) · [Historical workflow](https://github.com/mortenbroesby/astrograph/blob/2da87747f1414bc04daf7c1253197310564877ca/.github/workflows/ci.yml)

## Delivery sequence

The first contract stages the single native npm package, tests the installation journey and uses a temporary registry. The publication contract follows independent verification. Public publication, permission changes and promotion to latest require owner authorization.
