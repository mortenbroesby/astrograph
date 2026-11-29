## 1. Stage the first npm release

- [ ] 1.1 Pack astrograph@2.0.0 once with both reviewed binaries under bin/darwin-{arm64,x64}/astrograph. Check that package and binary versions match. Reject malformed bundles, missing architecture binaries, version suffixes and build metadata.
- [ ] 1.2 On native Apple Silicon and Intel, install the same tgz with lifecycle scripts disabled in a clean prefix from a disposable registry. Verify its digest, the selected executable bytes, version and live stdio retrieval through EOF. Exercise unsupported-host and missing-executable diagnostics.
- [ ] 1.3 Upload the exact tested tgz from each job as native-npm-darwin-arm64 and native-npm-darwin-x64 respectively. Compare both with the original packed bytes. Verify upgrade and rollback in the disposable registry. Document coverage.

Record staging evidence in backlog #304 after the verified parity prerequisite integrates.

## 2. Deliver through the existing trusted publishing pipeline

- [ ] 2.1 Adapt ci.yml from the last published tag. Verify that both receipts contain the same immutable tested archive. Test retry and digest conflict handling before public writes.
- [ ] 2.2 Verify the existing astrograph publisher binding and obtain owner authorization for public promotion.
- [ ] 2.3 Publish the verified astrograph@2.0.0 archive, check its registry digest and exercise a clean installation.
