# Connecting the Restart handler to its active hook

Both historical Restart sessions received the hook return through shell and omitted it from their answers. The original session used shell throughout. The edited session changed the offered unfiltered retry from `Restart` to `Lunar Lander`. That search returned identical object literals from the active and inactive hooks and offered scoped handler lookups first in the entry point, then in the component. Codex used shell instead. The histories show the choices and the omissions. The reason for those choices remains uncertain. [Frozen call and citation records](observations.json)

## What the public interface delivers

With `ASTROGRAPH_CONTROL_SOURCE=1`, a scoped handler search can return the caller reference, its local binding, the resolved import and the active factory’s return statement together. The check handles directly exported synchronous named functions with a single final static object return. It abstains on ambiguous bindings, reassignments, conditional returns, spreads and computed keys. Nested callbacks have their own returns.

Two public stdio calls on each known checkout start with the visible control word and then follow a scoped lookup offered for the component. The earlier prototype supplied the local binding but omitted the hook return. An intermediate implementation found the right hook but supplied the Pause receiver at line 105. The replay now requires the exact byte position of the receiver in the Restart expression and independently checks the active import and returned bytes. Distinct references within the excerpt can share one suggested lookup.

| Checkout | Caller evidence in index.tsx | Returned object |
| --- | --- | --- |
| Original | Restart receiver at 112, hook call at 49, import at 3 | use-flight.ts at 116 |
| Edited | Restart receiver at 112, hook call at 49, retargeted import at 3 | use-paused-restart-flight.ts at 116 |

The edited checkout retains the same literal in the inactive hook. The replay checks that the evidence follows the import, rejects a shifted byte offset, and stays within the requested response budgets. Public fixtures also exercise Unicode, CRLF, edits and shadowing. [Replay results](hook-replay.json) · [Public stdio regressions](../../../tests/test_control_source_continuation.py)

Reproduce the scripted result with the binary and the retained stage root in `target/replay-review/inputs.json`.

```sh
python3 -B benchmarks/frontend-lab/control-source-continuation/hook_replay.py target/debug/astrograph "$PRIVATE_STAGES"
```

## Exploratory ordinary-use check

The first two fresh sessions tested the handler-search change at commit `7c33f971`. Each used the plain Restart question, the prior material grading criteria and the historical model configuration with shell available. Both selected Astrograph first. Neither received the new evidence through the handler-search response. Both answers identified the active behavior but omitted the hook return. The edited session issued a direct `follow_import` for `useFlight` at caller line 49. That result exposed the destination and import but omitted the explicit return. Shell also delivered the active hook in both sessions. The frozen roster was `87decb4e46a1e4924c688a896ddcdf14f494542c8932025dd0d31fed9403341a`.

The opt-in direct use-site lookup now exposes the same active return. It drops the optional evidence first when the ordinary response fits a tight byte budget. The scripted replay exercises the actual arguments Codex selected. Two further plain-question sessions tested this corrected route using the same two known fixtures, rubric, settings and one-attempt limit. The final pre-dispatch roster is `7a85b55ead8f2f64c02b9665b6197c6cb43477e68b0e70acaad16b6c0fdda1ab`. Treat each pair separately. Both sessions again chose Astrograph first. These exploratory attempts cannot establish unique attribution or comparative cost.

| Build | Original Restart | Edited Restart |
| --- | --- | --- |
| Handler-search evidence | Switched to shell after search. Two of six facts fully cited. | Followed the active import at caller line 49. Three of six facts fully cited. |
| Handler-search and direct import evidence | Switched to shell after search. One of six facts fully cited. | Tried the offered component’s handler search, increased its limit from 10 to 20 and received MCP error -32602. Searched for a declaration, then used shell. Three of six facts fully cited. |

Both pairs finished. All four explanations identified the active behavior. None cited the returned object and connected it to the caller. The authenticated requests show that none received the new structured return evidence before answering, and all four received the active return through shell. The final edited attempt adopted the offered file, query and mode, but its over-limit call failed. A previous Bass session made the same argument change. Investigate recovery at that point before expanding the resolver or advancing to fresh controls. [Per-attempt grades and capture digests](hook-sessions.json)
