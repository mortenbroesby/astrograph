## 1. Follow a named function through one explicit re-export

- [x] 1.1 Reproduce direct resolution and the unresolved intermediate route on original and edited source. [Baseline](baseline.json)
- [x] 1.2 Follow one verified explicit relative named re-export in the existing import and call routes.
- [x] 1.3 Verify the complete source chain, partial coverage, shadowing, ambiguity, and checkout isolation after an intermediate retarget.
- [x] 1.4 Pass the exact native and installed CLI and MCP replays, including the direct import and unchanged checkout controls. Repeat after integration.

## Delivery evidence

[#589](https://github.com/mortenbroesby/astrograph/pull/589) added verified explicit named re-export navigation. The locked install from merged main at `81e852bd8e165155be1178dcc249b1ca6884c1ac` passed the original and retargeted TypeScript fixture, direct controls, exact intermediate and destination evidence, and unresolved ambiguity cases. The installed candidate also verified that a same-size, same-mtime edit retargets only the edited checkout across two open MCP sessions. The native run retained 31 frozen observations.
