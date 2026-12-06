## Context

The successful reads in the ordinary Restart sessions covered lines 96–150 on original and 105–155 after the edit. The current reader returned both exact ranges without a connection. Within them the original source has two independently verified connections, and the edited source has one. Building a response from the existing verified links projected 3,812 and 2,990 MCP bytes, including the original excerpts. [Ordinary replay and projection](https://github.com/mortenbroesby/astrograph/pull/501)

## Decisions

- Select fully contained click attributes in source order. Bound candidate analysis to six attributes, using the existing occurrence limit. Verify each separately and retain only supported links. An unsupported neighbor does not change the verified destination of another handler. Recheck source freshness before attachment.
- Use a single optional collection of connections across CLI and MCP, including the single-handler case. The parent range identifies the local path. Each connection carries distinct handler coordinates and exact binding, import and return evidence.
- Keep the plain result ahead of optional connections. Preserve a deterministic source-ordered prefix of complete verified entries that fits the byte budget. At a budget that fits only the original range, return the original result. Report dropped optional connections only when that marker fits.
- Keep ordinary final-answer qualification separate. First prove that the two actual broader reads deliver the correctly attached connections using the installed Codex app-server path and public CLI and MCP.

## Risks

Adjacent controls can share names or return byte-identical source from different paths. Check the owning handler and destination identity independently of return text. Recheck after a same-server retarget and across two divergent linked worktrees.
