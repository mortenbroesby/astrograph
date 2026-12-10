## Why

The CLI source reader returns an exact declaration ID for the handler member behind Restart. On the original and retargeted fixtures, MCP can use that ID to discover the held-input helper. The CLI has no direct callee discovery operation. Its forward path command requires a destination ID in advance.

## What changes

Expose the existing verified direct callee lookup through the CLI. Accept the exact declaration ID returned by source reading, reuse the current lookup and source identity checks, and return exact destination and call-site evidence with the existing bounds.

## Capabilities

- Modified capability `direct-cli-retrieval`.
