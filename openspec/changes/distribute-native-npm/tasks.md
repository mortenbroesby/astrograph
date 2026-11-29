## 1. Stage the first npm release

- [x] 1.1 Combine the reviewed x86_64 and arm64 Rust builds into one universal Mach-O. Verify each slice against its input and run `lipo -verify_arch x86_64 arm64`. Pack astrograph@2.0.0 once with the npm bin pointing directly to the executable at package/bin/astrograph in the tgz. Check that package and binary versions match. Reject malformed executables, missing slices, version suffixes and build metadata.
- [x] 1.2 On native Apple Silicon and Intel, install the same tgz with lifecycle scripts disabled in a clean prefix from a disposable registry. Verify its digest, installed universal executable bytes, native argv and exit status, version and live stdio retrieval through EOF. Verify npm rejects installation on unsupported hosts.
- [x] 1.3 Upload the exact tested tgz from each job as native-npm-darwin-arm64 and native-npm-darwin-x64 respectively. Compare both with the original packed bytes. Verify upgrade and rollback in the disposable registry. Document coverage.

The engineering workflow packs once, installs on both native macOS runners, and tests Linux platform rejection. Its two Mac artifacts are the inputs to manual promotion.

See the [verified staging and public release receipts](../../../engineering/backlog/304.md#verified-delivery).

## 2. Deliver through the existing trusted publishing pipeline

- [x] 2.1 Adapt ci.yml from the last published tag. Verify that both receipts contain the same immutable tested archive. Test retry and digest conflict handling before public writes.
- [x] 2.2 Verify the existing astrograph publisher binding and obtain owner authorization for public promotion.
- [x] 2.3 Publish the verified astrograph@2.0.0 archive, check its registry digest and exercise a clean installation.
