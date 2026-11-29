## 1. Install an npm preview

- [ ] 1.1 Stage the wrapper and native tarballs at 2.0.0-alpha.0 and match the CLI version.
- [ ] 1.2 Verify installation with lifecycle scripts disabled on both Mac architectures and each advertised Linux target. Check live stdio retrieval and a missing package.
- [ ] 1.3 Test upgrades and rollback in a temporary registry. Document the preview install and observed host coverage.

After the parity contract releases its pinned engineering backlog, link the installer result there at integration.

## 2. Deliver through the existing trusted publishing pipeline

- [ ] 2.1 Adapt ci.yml from the last published tag. Test partial publication retries and digest conflicts before enabling public writes.
- [ ] 2.2 Verify publisher bindings and owner authorization, publish the preview, read back every digest and exercise a clean registry installation.
- [ ] 2.3 Promote 2.0.0 to latest after stable migration review.
