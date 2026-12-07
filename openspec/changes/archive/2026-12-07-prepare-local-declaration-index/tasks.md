## 1. Prepare one local declaration index before searching

- [x] 1.1 Freeze the current cold and warm lookup behavior and confirm no explicit preparation command exists. [Baseline](baseline.json)
- [x] 1.2 Implement bounded CLI preparation using existing supported declaration discovery and private cache storage.
- [x] 1.3 Verify that fresh CLI and MCP search reuse prepared records, match exact live source and isolate a linked-checkout edit.
- [x] 1.4 Verify disabled and unavailable storage, ignored files and partial batches. Repeat installed verification after integration.

## Delivery evidence

[PR #593](https://github.com/mortenbroesby/astrograph/pull/593) added explicit local declaration preparation. The locked install from merged main at `8d730e431064cc10274f347bacb2c571eb2a3205` committed both pinned records before lookup. Fresh CLI and MCP search reused them with exact scan-only source parity. A same-size edit with restored mtime prepared one new record in the edited checkout. The replay also checked SQLite contention and retry, cached incomplete syntax, disabled and checkout-local storage, and the file and byte bounds. The installed native replay retained 31 frozen observations.
