## Why

A verified Restart handler currently leads to the active hook return. The range response ends at the object's `command` member, with no verified location for its implementation. Using a separately supplied declaration identity, the existing hierarchy operation verifies that `command` calls `release` on both the original and retargeted checkout. This extra lookup depends on the caller reconstructing a binding Astrograph can inspect.

## What changes

Add the exact declaration location of a directly called returned member when the existing handler and relative import checks resolve it to one local function declaration. Use the existing range reader and call hierarchy for follow-up. Supply the verified location without repeating its body. Withhold the member location when its identity is ambiguous, unsupported or stale.

## Impact

Keep the existing handler, binding, import and return evidence. Omit the added member location first when the response budget requires it. This verifies a missing hop in the existing Restart investigation. Final-answer citation completeness still needs ordinary agent acceptance.
