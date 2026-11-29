## Why

The owner wants connected clients to reuse prior source analysis without setting a cache variable. Preserve response-first delivery and live worktree membership.

## What Changes

- Enable lexical and declaration cache reuse by default on startup of a repository-scoped server.
- Resolve a user-private platform cache and support an explicit scan-only switch.
- Reuse declaration records already extracted while answering a cold query.
