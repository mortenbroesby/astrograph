## 1. Bound exact source before optional relationship analysis

- [x] Record the unnecessary caller and destination parses and adapter-specific retry ranges on both retained Restart checkouts.
- [x] Move the exact serialized range check ahead of optional enrichment while reusing the checked source snapshot.
- [x] Verify a reduction from one caller and two destination parses to zero at 320 bytes for each adapter and checkout. Keep the exact rejection and retry, and check current bytes on retry.
- [x] Verify fitting and unrestricted ranges, intermediate-budget omission, scoped text, and non-UI control behavior.
- [x] Pass independent exact-head checks, merge and replay an installed build from main.


## Installed verification

[PR #632](https://github.com/mortenbroesby/astrograph/pull/632) merged as
`ffebb754b25203950b2713f14deb00f3270d02ec`. The isolated diagnostic install of its verified candidate
emitted zero caller or destination parse events on all four 320-byte
rejections, down from three each. Positive controls retained three
parse events and both relationships. The installed main replay matched
the predecessor's exact serialized results at rejection, omission,
one-relationship and full budgets. In the retained fixtures, CLI offers
lines 45–51 and MCP offers 45–49. Each adapter reopened exact live bytes
after a linked edit while the original checkout stayed distinct.

At 12,000 bytes, CLI and MCP search for Restart, open the exact returned
lines 109–120, and verify the current destination at `use-flight.ts`
or `use-paused-restart-flight.ts` in the respective checkout. The
non-UI TypeScript journey discovers `navigationLabel`, opens its
current declaration range, and follows the selected module import at
4,000 bytes. It observes the retargeted destination, reports the missing
import as unresolved and rejects a shadowed use through the MCP use-site
argument. Ordinary range bytes are usable without relationship metadata.

The shared path leaves a separate gap behind [draft #618](https://github.com/mortenbroesby/astrograph/pull/618).
In its authored named JSX fixture, the installed product verifies the
handler and retargeted import but omits the named control label. The
detached draft composition provides the label at `panel.tsx:5–9`.
Preserve the draft as held evidence for that capability.
