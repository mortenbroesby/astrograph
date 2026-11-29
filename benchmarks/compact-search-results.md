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
