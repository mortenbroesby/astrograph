# Search evidence in Codex

The released server sends search hits in MCP text and coverage in structured
content. When Codex used the structured result, it saw only coverage and
lost the source that the server had retrieved. The response now provides
the same rows in both views. JSON exposes `structuredContent.hits`.
Compact mode exposes `structuredContent.packed_hits`, with the existing
MUNCH/1 format header. Metadata and both representations count against
the same result budget.

## Directed client replay

The same pinned Codex client and two previously evaluated Dependency Map
checkouts were used for the released and candidate builds. The standard
launcher made tools directly visible using the Codex deferred-surface
omission. Each session requested one known search under a 12,000-byte
limit. A transparent local recorder retained the wire call and response,
and authenticated provider requests retained the client-visible output.
The caller used no shell fallback in these directed sessions.

| Build | Source version | MCP text hits | Hits in Codex |
| --- | --- | ---: | ---: |
| Released | Original | 8 | 0 |
| Released | Retargeted | 8 | 0 |
| Candidate | Original | 8 | 8 |
| Candidate | Retargeted | 8 | 8 |

Every wire excerpt matched its file bytes, path and coordinates. Codex
received the complete structured hits in both candidate sessions. The
result stayed inside the requested budget. A standard Rust 1.90.0
`cargo build --locked` from the correction reproduced the recorded
candidate executable digest. A second directed pair using that immutable
build returned the same eight exact excerpts on each source version.
The [immutable repeat receipt](observations.json) uses the recorded
executable. The [first capture](initial-observations.json) records the
older scratch path, whose target later changed.

Replay the release and immutable candidate captures from the repository
root. The verifier checks the recorder and executable in each staged
launcher against the reported digest.

    python3 -B benchmarks/frontend-lab/trace-search-evidence-delivery/verify.py RELEASE_RECEIPTS CANDIDATE_RECEIPTS

The receipt directories contain the original and retargeted stage exports,
wire capture and authenticated Codex traces. Raw source and traces stay
private. To repeat the measurement, capture one identical directed search
on each version with each build and compare the raw MCP result and the exact
provider tool output. The public stdio tests cover both result encodings,
handle reads, byte limits and the JSON fallback for a tight compact budget.

This check demonstrates delivery. The subsequent held-out qualification
tests whether ordinary Codex chooses Astrograph and cites the whole chain.
