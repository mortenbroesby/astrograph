## Context

The public declaration lookup starts with a known case-sensitive name. The range reader starts with known lines. The [capability inventory](../../../../engineering/backlog/458.md#capability-assessment) shows a gap between knowing the file and having either of those inputs. The [pinned jCodeMunch guide](https://github.com/jgravelle/jcodemunch-mcp/blob/dbaf2df562c866248f80ba4bd03377e89130f78f/USER_GUIDE.md) describes file-outline-assisted navigation.

## Decisions

- Provide the same file-scoped result through both public adapters. Read fresh source through the shared eligibility and path checks. Use Oxc and the existing Python Tree-sitter grammar, with one response and budget policy.
- Report supported declarations in source order. The first scope covers named top-level functions and classes and named direct class methods. Include locations and the owning class for methods. Use exact source byte and line coordinates so same-name methods remain distinguishable.
- Use the existing source range read for the next operation. Keep outline rows compact and include an explicit partial status whenever the byte or result limit omits entries. Unavailable, unsupported and invalid source have distinct status from a readable supported file with zero entries.
- Check the real two-step workflow on pinned source. Comparative measurements stay in the existing qualification queue after implementation.

## Source oracles

| Checkout and path | Independently inspected source anchors |
| --- | --- |
| [Frontend Lab `1f7ac856`](https://github.com/mortenbroesby/frontend-lab/blob/1f7ac856af8054cdc1fedd9a9d54637fb2415771/demos/lunar-lander/use-game-screen.ts), blob `c101fea07e6866e482df7ae4b8a6ed89d7db6011` | `useGameScreen` starts at line 4 and `isolateGame` starts at line 59. |
| [FastAPI `a64dfbbd`](https://github.com/fastapi/fastapi/blob/a64dfbbd21a445288ff583d58e1f646fe6baf3af/fastapi/exceptions.py), blob `d7065c52fe20220e12b7d20db4da7cbeadaf171a` | `HTTPException` starts at 17 and owns `__init__` at 45. `WebSocketException` starts at 86 and owns a different `__init__` at 128. `ValidationException` starts at 174 and owns `errors` at 190. |

The source trees stay in the existing local or hosted fixture paths. Use an original small fixture for invalid syntax, edits, tight budgets and a swapped owner as negative controls.

## Scope

This story ends at a file outline followed by an exact source read in the same checkout. Repository outlines, imports, lexical search changes, semantic references, nested local functions and additional parsers are separate capabilities.
