## 1. Reproduce the gap

- [x] Reproduce the relative import retarget through installed Astrograph CLI and MCP and record the independently labelled paths and the focused jCodeMunch reference. [Baseline](baseline.json)

## 2. Compare the direct binding

- [ ] Extend the existing comparison to verify one direct imported destination on both the pinned commit and active checkout. Attach exact caller and destination evidence for each version.
- [ ] Check original and retargeted JavaScript and TypeScript, including same-name decoys, line-only edits, the untouched linked checkout, old and live destination contents that differ, and a resolution input present only in one snapshot.
- [ ] Check unavailable or ambiguous destinations and bounded output in both adapters. Preserve the existing same-file behavior.

## 3. Deliver

- [ ] Pass independent exact-head checks, merge and replay a locked install. Record this scope and the remaining cross-file gaps in the existing parity inventory.
