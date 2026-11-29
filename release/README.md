# Publish the native npm release

The existing npm package is `astrograph`. Version 2.0.0 is the first native release. This workflow uses the GitHub `npm` environment and the historical trusted-publisher filename `ci.yml`.

1. On main, dispatch `gh workflow run ci.yml --ref main -f operation=check-bindings`. It requests a package-specific OIDC exchange for the existing unscoped package `astrograph`. A successful exchange establishes the workflow identity. npm enforces direct publish permission when the workflow submits a package.
2. Record the successful engineering.yml staging run. Each `native-npm-darwin-{arm64,x64}` artifact must contain one copy of the identical, host-tested `astrograph-2.0.0.tgz` containing the universal executable at `bin/astrograph`. The publishing workflow checks the staging run’s repository, workflow, result and Git tree against the release tag.
3. Download the reviewed staging artifacts with `gh run download RUN_ID --pattern 'native-npm-*' --dir STAGED`. Record `python3 -B release/npm_publish.py inspect STAGED` in the release receipt. Every job checks the SHA-256 of that tarball, including retries.
4. The release owner authorizes the tagged dispatch. The current npm environment has no separate reviewer gate. Tag the reviewed and staged main revision `v2.0.0`. Dispatch `gh workflow run ci.yml --ref v2.0.0 -f operation=publish -f staging_run=RUN_ID -f fingerprint=FINGERPRINT`. Keep the original run ID for retries.
5. On both Mac architectures the workflow installs the same staged package with scripts disabled, checks the version and exercises stdio retrieval. It then publishes only `astrograph@2.0.0` to latest, verifies the registry bytes and installs latest on both hosts.
6. After both unqualified registry installs pass, the same dispatch creates the GitHub Release for the existing tag. It uploads one npm tarball, one universal Mac executable archive and SHA256SUMS to a draft, checks server-reported sizes and SHA-256 digests, then publishes it. A retry reuses identical assets and refuses conflicting bytes.
7. On an interrupted run, retry the same tag and staging run. Matching package versions are reused only when their bytes match. A digest conflict or unexpected latest version requires investigation.

[Staging design](../openspec/changes/distribute-native-npm/design.md) · [Trusted publishing](https://docs.npmjs.com/trusted-publishers/)
