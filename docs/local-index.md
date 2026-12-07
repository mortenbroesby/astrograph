# Local indexing and cache settings

Start the Astrograph MCP server with `serve --root ABSOLUTE_WORKTREE`. Codex and Copilot automatically share a lazy SQLite cache across sessions. Each process discovers its own live files and verifies excerpts before returning them. No target repository configuration file or indexing command is required once the client is connected.

| Platform | Default directory |
|---|---|
| macOS | `~/Library/Caches/astrograph` |
| Linux | `$XDG_CACHE_HOME/astrograph`, falling back to `~/.cache/astrograph` |

Astrograph creates the cache directory when it has delivered a result and has records to persist. Use an absolute `ASTROGRAPH_CACHE_DIR` to choose a different location outside the checkout. If storage is unavailable, searches use live source. On Unix, this fallback also applies when the default directory belongs to another user or grants access to group or other users. Set `ASTROGRAPH_NO_CACHE=1` in the server environment for scan-only operation, including when a cache directory is configured. Restart the client session to apply environment changes.

A cold declaration lookup parses live supported files to establish syntax coverage. The bounded worker can reuse spans already extracted for that answer and fills other missing records after delivery. TypeScript and Python declaration records are content- and parser-identity keyed, so fresh CLI and MCP sessions can reuse unchanged evidence. Each server accepts up to 8 MiB or 4,096 files per batch. A normal shutdown waits for accepted work. Later sessions can use committed rows after interruption. Set `ASTROGRAPH_INDEX_STATS=1` for foreground parse, scan and reuse counts on stderr. To reset, close the clients and remove the database files in the dedicated cache directory.

[Codex-to-Copilot handoff measurements](../benchmarks/local-index/client-journey/README.md)
