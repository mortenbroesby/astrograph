## 1. Stage the first npm release

- [ ] 1.1 Stage the wrapper and native tarballs at 2.0.0 and match the CLI version. Test that the packer rejects suffixes and build metadata.
- [ ] 1.2 Verify installation with lifecycle scripts disabled on both Mac architectures and each advertised Linux target. Check live stdio retrieval and a missing package.
- [ ] 1.3 Test upgrades and rollback in a temporary registry. Document the installation and observed host coverage.

After the parity contract releases its pinned engineering backlog, link the installer result there at integration.

## 2. Deliver through the existing trusted publishing pipeline

- [ ] 2.1 Adapt ci.yml from the last published tag. Test partial publication retries and digest conflicts before enabling public writes.
- [ ] 2.2 Verify publisher bindings and owner authorization, publish the platform packages and verify each registry digest.
- [ ] 2.3 Publish the verified wrapper at 2.0.0 to latest, verify its digest and exercise a clean installation.
