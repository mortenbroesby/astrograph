# Publish the native npm release

The existing npm package is `astrograph`. The release version comes from Cargo.toml. Before preparing a release, verify npm latest and update the expected predecessor in npm_publish.py; include versioned release notes. This workflow uses the GitHub `npm` environment and the historical trusted-publisher filename `ci.yml`.

## Stage and publish in one run

After the release PR merges, the release owner checks the intended main commit and the npm binding (step 1 below). To authorize publication, run `gh workflow run release.yml --ref main -f version=X.Y.Z` with the exact Cargo version. This authorizes GitHub to tag and publish the matching host-tested package without a second approval. For inspection before authorization, use the manual sequence below instead.

GitHub waits for the specific staging run it started, checks its commit against the dispatch commit, compares the two Mac packages, and records the SHA-256 in the publish job log. It creates a new tag and waits for the tagged publisher through GitHub Release creation. A later main commit staged by mistake fails the handoff. Running `release-staging.yml` alone still only stages.

If interrupted, check the child run IDs in the logs first. Cancelling the parent does not cancel a dispatched child. Do not rerun the parent. If only staging completed, resume at step 3. If the correct tag exists, skip tag creation and check for a publish run before dispatching. Retry a failed publisher with its original inputs. Never move a conflicting tag.

## Manual release and recovery

1. On main, dispatch `gh workflow run ci.yml --ref main -f operation=check-bindings`. It requests a package-specific OIDC exchange for the existing unscoped package `astrograph`. A successful exchange establishes the workflow identity. npm enforces direct publish permission when the workflow submits a package.
2. After the release changes merge, dispatch `gh workflow run release-staging.yml --ref main` at the intended release revision. Record the successful run and its revision. Each `native-npm-darwin-{arm64,x64}` artifact must contain one copy of the identical, host-tested `astrograph-VERSION.tgz` containing the universal executable at `bin/astrograph`. The publishing workflow checks the staging run’s repository, workflow, result and Git tree against the release tag.
3. Download the reviewed staging artifacts with `gh run download RUN_ID --pattern 'native-npm-*' --dir STAGED`. Record `python3 -B release/npm_publish.py inspect STAGED` in the release receipt. Every job checks the SHA-256 of that tarball, including retries.
4. The release owner authorizes the tagged dispatch. The current npm environment has no separate reviewer gate. Tag the reviewed and staged main revision `vVERSION`. Dispatch `gh workflow run ci.yml --ref vVERSION -f operation=publish -f staging_run=RUN_ID -f fingerprint=FINGERPRINT`. Keep the original run ID for retries.
5. On both Mac architectures the workflow installs the same staged package with scripts disabled, checks the version and exercises stdio and all three direct retrieval commands. It then publishes only `astrograph@VERSION` to latest, verifies the registry bytes and installs latest on both hosts.
6. After both unqualified registry installs pass, the same dispatch creates the GitHub Release for the existing tag. It uploads one npm tarball, one universal Mac executable archive and SHA256SUMS to a draft, checks server-reported sizes and SHA-256 digests, then publishes it. A retry reuses identical assets and refuses conflicting bytes.
7. On an interrupted run, retry the same tag and staging run. Matching package versions are reused only when their bytes match. A digest conflict or unexpected latest version requires investigation.

[Staging design](../openspec/changes/distribute-native-npm/design.md) · [Trusted publishing](https://docs.npmjs.com/trusted-publishers/)
