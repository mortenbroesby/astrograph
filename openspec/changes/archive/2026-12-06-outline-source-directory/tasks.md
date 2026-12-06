## 1. Find the right declaration when I only know the directory

- [x] 1.1 Reproduce the gap on merged main with the mixed-language directory and a same-named declaration outside it. Both individual file outlines work. Both adapters report the directory as unsupported.
- [x] 1.2 Return a deterministic directory outline through CLI and MCP using existing file-outline extraction and source eligibility. Support both a selected directory and the checkout root.
- [x] 1.3 Open each selected declaration by its exact coordinates. Verify bounds, unavailable and ignored paths, an edited linked checkout, and a negative control that chooses the wrong file.
- [x] 1.4 Pass independent review, exact-head CI and installed Codex discovery. Replay the merged product path and record the coverage in the capability inventory.

The merged tree at `fbef8876c7d42c14b6b0eba0856f5f4566e5f048` matched the independently reviewed candidate. Public CLI and MCP replay matched seven labelled rows across the scoped, root and edited-checkout views. Each selected row opened exact current source. The merged limit controls verified partial coverage at the source and traversal caps and recovery after narrowing. Installed Codex discovered the distinct directory operation and opened the exact source for both same-named methods. [Merged implementation](https://github.com/mortenbroesby/astrograph/pull/518) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47616746530)

The separate pinned FastAPI outline returned 52 rows. The independent reviewer confirmed exact coordinates and source for two selected `__call__` methods. The local gate skipped the existing macOS byte-filename case. Hosted Linux passed 368 product, 63 runner and 12 gate tests with zero skips. Ordinary agent adoption and task effectiveness remain open.
