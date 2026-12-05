# Removing Canvas TV phone pairing with Astrograph

A developer removed one paired-device feature in a checkout with three QR-code workflows. Canvas TV's phone controller and its WebRTC session were in scope. The presentation's presenter remote, Reaction Room invitations and the TV's local direction pad still had users. [Frontend Lab change and full diff](https://github.com/mortenbroesby/frontend-lab/commit/e1b867c479b7de5ff570d431f1d50286ffe8a316)

## Finding the removal boundary

Using public stdio, lexical search for `synced QR code` returned the presenter remote first, Reaction Room second and Canvas TV third. All three were plausible. A scope question identified Canvas TV. Searching for `PhoneRemote` then returned the exact component in `demos/canvas-tv/phone-remote.tsx` first and its entry-point file second. The caller's returned passage contained the render branch. Lexical excerpts were checked against their paths and half-open byte ranges.

A repository-wide text search and direct file reads traced the pairing-only hook, message protocol, tests, styles, workspace dependencies, lockfile entry and instructions in the gallery and presentation. The local pad and the embedded presentation bridge could be retained. The lexical search also returned nearby presenter code, so treating the ranked list as a deletion list would have crossed the feature boundary.

## Checking freshness

The starting Frontend Lab checkout was `1f7ac856af80`. The Astrograph release binary used product source identical to `bb2922f4`. Index diagnostics were enabled on Intel macOS with a private cache outside the checkout. The operator ran the lookups directly.

| Public operation | Observation |
| --- | --- |
| Before deletion, `search_code` in selections mode for `PhoneRemote`, then `read_selected` | Returned the Canvas TV declaration and a current handle. The declaration search parsed 321 files. |
| Same running server, after removing the feature | Reading the old handle returned `stale`. The same selection query returned no declarations. One file was parsed and 316 were reused. |
| Fresh server, retained cache | The deleted declaration was still absent. A selection query for `RemotePad` returned the surviving local control. Both searches reused all 317 files. |
| Fresh lexical search for `PhoneRemote` after deletion | Returned other phone and remote passages. Exact declaration lookup gave a clearer removal check. |

To repeat, use a disposable checkout of the parent of the linked change. Keep one stdio server open, obtain the selection handle, apply the change from the link, then read the handle and repeat the query. Restart against the same checkout and cache to distinguish in-process freshness from persisted reuse.

## Outcome and next experiment

The Frontend Lab root check passed, including 38 typecheck/build tasks. Fallow found no newly introduced issues. Browser checks exercised keyboard browsing and playback in standalone and embedded modes and with a former phone-pairing URL. Each loaded the TV and its six local pad buttons. Clicking the on-screen right button changed the selection in all three modes. No outside HTTP request was observed in those standalone-preview checks.

Astrograph helped locate the implementation and validate deletion. The operator still had to establish the feature boundary and search for non-code consumers. The next refactor trial should measure whether an agent can discover the docs, styles and manifest edits unaided and distinguish neighboring features before proposing deletions. This run measured neither autonomous tool selection nor end-to-end time savings.
