## Why

The offline verifier for #276 reproduced the scaling trial and its controls but could not inspect the published #238 issue comment. The controller already authenticates selected GitHub resources for recovery. Ordinary verification should be able to inspect a required publication on its first attempt. [Issue #279](https://github.com/mortenbroesby/astrograph/issues/279)

## What Changes

- Allow one optional issue-comment receipt for a publication issue explicitly pinned by a frozen task.
- Authenticate the receipt before consuming an ordinary verifier attempt, and make the matched local bytes inspectable in the read-only verifier.
- Demonstrate the first-attempt journey on an existing #238 publication.

## Capabilities

### New Capabilities

- `controller-review-evidence` supplies authenticated publication evidence during ordinary independent verification.

## Impact

The trusted controller, its isolated tests and the engineering-task example change. Review verdicts, queue ownership, attempt limits and exact-candidate CI retain their existing roles.
