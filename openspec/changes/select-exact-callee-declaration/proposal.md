## Why

A verified range can open the exact function behind a frontend handler even when another declaration in that file has the same name. The current outgoing hierarchy still needs a unique path and name. The public replay opened the nested `execute` at line 4 and then stopped at the hierarchy's ambiguity check.

## What changes

Carry enough exact current declaration evidence to reuse the existing outgoing hierarchy. Verify the selected bytes and source version before following calls. Keep the existing unique-name workflow.

## Impact

The product can follow an already verified function into its own direct calls. The change covers supported JavaScript and TypeScript callee navigation and exercises the existing Restart flow. Complete ordinary Restart citations remain an open criterion.
