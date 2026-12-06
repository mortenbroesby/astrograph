## 1. Follow direct calls out of a selected function

- [x] 1.1 Pin a named function, local declaration, alias, import, shadowed binding, nested call and unsupported member call with exact expected source coordinates.
- [x] 1.2 Reuse the existing call hierarchy and Oxc analysis to return current outgoing evidence with explicit uncertainty. Verify current incoming behavior remains intact.
- [x] 1.3 Retarget the import in one linked checkout and verify both outcomes. Build a disposable candidate that supplies the wrong destination and require the source oracle to reject it.
- [x] 1.4 Expose declaration lookup in the installed Codex launcher. Verify a known declaration followed by its outgoing evidence in that client, then independently verify and integrate the exact candidate.

[Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/493) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47585719828)
