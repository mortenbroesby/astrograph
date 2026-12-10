## Why

Before editing a verified workspace export, a developer needs to know which functions can call it directly or through one upstream caller. The pinned fixture's forward call tracer already verifies both routes, but reverse impact lookup omits them on the original and retargeted exports.

## What changes

Include workspace calls in the existing bounded reverse impact traversal. Return exact call, declaration and workspace manifest evidence. Preserve the current depth, ordering, response and uncertainty rules.

## Capabilities

- Modified capability `verified-call-impact`.
