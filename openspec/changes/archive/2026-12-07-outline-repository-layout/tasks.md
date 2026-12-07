## 1. Orient in an unfamiliar checkout

- [x] 1.1 Run the installed CLI and MCP directory outlines on a labelled mixed-language checkout. Record which root files and subtrees have no row. [Baseline](baseline.json)
- [x] 1.2 Add the shared layout view to the directory outline and expose it in the existing CLI and MCP operations.
- [x] 1.3 Verify the exact root and nested layout, ignore and containment behavior, stable limits, partial coverage and a linked-checkout rename.
- [x] 1.4 Pass the exact native schema and installed replay. Repeat the focused replay after integration.

## Delivery evidence

[#581](https://github.com/mortenbroesby/astrograph/pull/581) added the directory layout view. A locked install from merged main at `cad2374f6770dfb94f3ea1269f50fb6a7ed0c2f7` passed the frozen root and nested paths, counts, ignore and symlink controls, a rename in one linked checkout, complete-row limits and the incomplete-walk response. The default declaration view preserved exact evidence and all 31 frozen native observations matched.
