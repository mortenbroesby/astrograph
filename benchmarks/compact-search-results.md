# Compact search stdio fixture

Run from the repository root after building the debug binary, with Python 3,
`tiktoken==0.14.0` (including the cached `cl100k_base` encoding), and the
JCodeMunch source at commit `42935709115e8b74b0b5f33164360785912c79e4`:

```sh
python tests/compact_stdio.py target/debug/astrograph /path/to/jcodemunch-mcp/src
```

The script creates eight identical TypeScript files containing a Unicode fruit,
quotes and a blank line, plus an oversized file to trigger partial coverage. It
checks decoded rows against JSON over public stdio and verifies source ranges.
Wire bytes count the serialized tool result, including notices and escaped text;
tokens count the first tool text item with `cl100k_base`. The selection trial
compares coordinates and checks the compact handles in their own session (handles
are generated independently for each call).

| Query | Rows | JSON bytes | MUNCH bytes | JSON tokens | MUNCH tokens |
|---|---:|---:|---:|---:|---:|
| lexical, limit 1 | 1 | 381 | 429 | 58 | 77 |
| lexical, limit 2 | 2 | 571 | 534 | 114 | 113 |
| lexical, limit 8 | 8 | 1711 | 1164 | 450 | 329 |
| declarations, limit 8 | 8 | 1631 | 1092 | 434 | 313 |

The compact representation regresses for one row. Auto uses result bytes, not
tokens, so it keeps JSON for the first two lexical cases. The serialized search
tool definition costs 284 tokens with the format property versus 266 without it
under the same tokenizer; this is a schema comparison, not a measured session
cost. Whole-session cost requires paired correctly cited answers.

## Search results with structured evidence

The fixture also verifies responses carrying the same source rows in MCP text
and structured content. JSON exposes `structuredContent.hits`. Compact
responses expose `structuredContent.packed_hits`, with the MUNCH/1 header.
The fixture checks the structured value against the text of the same call,
then compares the decoded rows and coverage metadata across both encodings.
The fixture reads each selection handle returned by each encoding and
compares the stable source fields independently of the generated handles.
It also compares the remaining content items so that coverage notices must
agree between the JSON and compact calls.

| Query | Rows | JSON bytes | MUNCH bytes | JSON first-text tokens | MUNCH first-text tokens |
|---|---:|---:|---:|---:|---:|
| lexical, limit 1 | 1 | 555 | 685 | 58 | 77 |
| lexical, limit 2 | 2 | 910 | 895 | 114 | 113 |
| lexical, limit 8 | 8 | 3040 | 2155 | 450 | 329 |
| declarations, limit 8 | 8 | 2888 | 2011 | 434 | 313 |

The measurements use the retained Rust 1.90.0 dev build from
`e1e0acece486b8a356254026b19ca59e0d0cc322`
(SHA-256 `f299b6bed1ae6a5103266352d6110aea2988690c32e9e247292fd4eb748b72aa`).
The released executable at
`45936b492ce596a2943ac2bce5c9c24505d93548d6d755d51c3d662668350281`
reproduced the historical result bytes and first-text counts above. Both
current runs use the same pinned decoder and tokenizer. The SDK's
serialized tool schema measured 319 tokens with the format property and
301 without on both builds. These counts describe the tool surface and
wire format. The later paired sessions measure actual client cost.

The compact response gains its first retained row between 775 and 776
wire bytes with structured evidence. The released boundary is 519 to 520.
The fixture enforces the full output cap, including both representations.

### Contract replay on Darwin x86-64

Retrieve the retained builds and pinned decoder from the original controller
clone's Git common directory. Check both executable digests against the ones
above, the decoder commit against the pin, and tiktoken version 0.14.0.

```sh
E="$(git rev-parse --path-format=absolute --git-common-dir)/astrograph-evidence/compact-structured-acceptance"
P="$(uv tool dir)/jcodemunch-mcp/bin/python"
shasum -a 256 "$E/released" "$E/delivery"
git -C "$E/jcodemunch" rev-parse HEAD
"$P" -B tests/compact_stdio.py "$E/released" "$E/jcodemunch/src"
"$P" -B tests/compact_stdio.py "$E/delivery" "$E/jcodemunch/src"
```

The original fixture passed on release and rejected the corrected build at
structured metadata equality. The revised fixture reproduced both tables and
rejected three targeted mutations: a structured JSON excerpt, the packed
structured string, and a compact notice altered without changing its size.

## Read-only review replay

After the controller commits the candidate and obtains the exact-head CI run,
prepare a clean checkout, pinned JCodeMunch checkout, and Python environment
with `tiktoken==0.14.0` and the cached `cl100k_base` encoding. Use absolute
paths if any components are elsewhere. From this repository root, the
controller can prepare the ignored fixture and capture build output:

```sh
mkdir -p target/compact-review
set -o pipefail
cargo build --locked 2>&1 | tee target/compact-review/build.log
CI_HEAD=$(git rev-parse HEAD)
# Set CI_RUN to the actual CI run URL or identifier for that exact head.
target/compact-review/python tests/compact_stdio.py --prepare \
  target/compact-review target/debug/astrograph target/compact-review/jcodemunch \
  "$CI_RUN" "$CI_HEAD" target/compact-review/build.log
```

The reviewer can then run, without writing the fixture or checkout:

```sh
PYTHONDONTWRITEBYTECODE=1 target/compact-review/python tests/compact_stdio.py \
  --verify target/compact-review
```

The manifest prints the supplied CI identifier and head, binary SHA-256, build
log SHA-256, interpreter and pinned decoder revision. Replay checks these files,
the clean tracked checkout, the pinned tokenizer version and exact fixture
bytes, then exercises live stdio and asserts the published byte/token counts.
The CI identifier and build log are controller-supplied evidence: the script
does not query CI or prove that the binary was built from that revision. Check
those claims independently against the CI run and build record. The preparation
stage records a stale-handle response after an edit and restores the original
file; the read-only replay checks the retained record and digest but cannot
independently reproduce the mutation. A clean, committed head and a real CI run
are required for final evidence; local rehearsals do not establish either.
