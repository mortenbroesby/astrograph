# Recovering an over-limit handler search

With `ASTROGRAPH_CONTROL_SOURCE=1`, a scoped occurrence search requesting more than ten results still returns MCP error -32602. The message tells the caller to rerun `search_code` with `limit=10` and keep the other arguments. It includes no request content. The tool schema, returned-result cap and default error remain unchanged.

## What Codex did

Two ordinary sessions used the original plain questions on the previously studied checkouts. Both chose the over-limit handler search independently. In a separate pair, the first request was specified in the prompt to ensure exposure. Each session received the instruction and immediately retried the same call, changing only the limit. All four retries succeeded within the requested 16,000-byte budget in the retained-input replay.

| Session | Source delivered by Astrograph | Final answer |
| --- | --- | --- |
| Ordinary Bass, original | Five handler excerpts, then the active import at index.tsx:8 | Cited all five material facts. |
| Ordinary Restart, edited | Three handler excerpts, including the active hook return at use-paused-restart-flight.ts:116 | Cited three of six facts. Omitted support for the hook return, button binding and input release. |
| Directed Bass, original | Five handler excerpts, then the active import at index.tsx:8 | Cited four of five facts. Omitted the active import. |
| Directed Restart, edited | Three handler excerpts, including the active hook return at line 116 | Cited three of six facts, with the same gaps as ordinary Restart. |

In both Restart sessions, shell also delivered the return. The results establish recovery on these known cases. They leave the complete Restart citation requirement open. This study did not compare cost or isolate which tool caused a correct answer. [Authenticated per-attempt records](limit-sessions.json)

## Verification

The independent pre-dispatch review checked all four plans on roster `7108aace95665babe7ad0b262118e8c2d74478cd511bdc4501eb19638dae6050`, including questions, fixture manifests, model, tools, candidate binary and the empty session reservations. Each slot allowed one attempt. A separate reviewer graded shuffled answers against the unchanged material rubric and matching checkout before the grades were joined to the tool histories.

The [scripted replay](limit_replay.py) checks the original public rejection, the unchanged rejection with the feature disabled, and the corrected request through the same stdio connection. It verifies source bytes, active implementation and serialized budgets in JSON, compact and automatic formats. Bass returned 7,681 bytes and Restart returned 8,879 bytes. [Replay measurements](limit-replay.json) · [Public adapter regression](../../../tests/test_control_source_continuation.py)

Reproduce from the repository root with the pinned binaries and private stage directories identified in the implementation worktree’s `target/replay-review/inputs.json`.

```sh
python3 -B benchmarks/frontend-lab/control-source-continuation/limit_replay.py "$CANDIDATE" "$BASELINE" "$BASS_STAGES" "$RESTART_STAGES"
```
