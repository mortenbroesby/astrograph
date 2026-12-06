## 1. Follow direct calls between selected declarations

- [x] 1.1 Freeze the existing pilot path and independently label original, retargeted and cycle edges in the linked-worktree fixture.
- [x] 1.2 Implement one bounded call-path query through CLI and MCP using existing direct call analysis and exact declaration identities.
- [x] 1.3 Reproduce the two-call route with a single path request. Test the one-hop limit, equal-length routes, a cycle, shifted positions, and a retargeted import with a byte-identical peer declaration.
- [x] 1.4 Verify exact call and declaration evidence, incomplete coverage and serialized bounds. Preserve direct calls and references, and pass frozen stdio discovery and installed client follow-up.
- [x] 1.5 Pass exact-head CI and independent source verification. Replay the merged product path and record coverage in the capability inventory.

The merged CLI and MCP replay returned the exact two-hop routes on the original, edited and shifted pilot. The linked checkout retarget preserved declaration identity even with byte-identical peers. The installed Codex launcher discovered the tool and opened current call-site evidence before and after the retarget. [Merged implementation](https://github.com/mortenbroesby/astrograph/pull/510) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47607275588) · [External review](https://github.com/mortenbroesby/astrograph/pull/510#issuecomment-7451345161)

Independent review reproduced the one-byte coordinate failure and rejected the wrong peer. The depth regression caught analysis of a file beyond the requested depth and passed after the traversal stopped at the bound. Hosted Linux passed all 354 product tests with zero skips. The local macOS gate skipped one existing test that requires a non-UTF-8 pathname.
