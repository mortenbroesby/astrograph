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

Two fresh ordinary Codex sessions, one on each known Restart checkout, will use the plain question and material grading criteria from the prior trial with shell and the opt-in Astrograph interface available. The primary observation is whether the final answer cites the active hook’s returned object and connects it to the caller. Report separately whether a provider request received the new evidence before the answer. Full grounding requires the prior material rubric. The two cases cannot establish comparative cost or unique attribution.

The pre-dispatch roster digest is `87decb4e46a1e4924c688a896ddcdf14f494542c8932025dd0d31fed9403341a`. It binds both plans, prompts, source manifests, client, binary and model catalog. Each slot permits one attempt.
