# Birthday House projector trace labels

Use the original [question and five facts](../../../benchmarks/frontend-lab/birthday-house-oracle.json) at Frontend Lab commit `1f7ac856af8054cdc1fedd9a9d54637fb2415771`. These labels were derived directly from the source before implementing the trace. Paths below are relative to `demos/birthday-house/`. Keep these labels and edits outside the retrieval process.

In the edited tree, copy `game.ts` to `projector-game.ts`. In the copy change the horizontal target in `beamDistance` from 1 to 2. Replace the single `from './game'` in both `inspection.tsx` and `use-house-round.ts` with `from './projector-game'`. Keep the original game module as a same-name distractor. This retargets both the UI feedback function and the reducer used for reveal.

With the room transition idle, an inserted slide and a lit wick in the attic, horizontal 1 and vertical 2 reveal on the original and prompt a one-dial adjustment after the edit. Horizontal 2 and vertical 2 have the opposite outcomes. Horizontal 0 and vertical 0 point to the glass plate in both versions. Every miss preserves both dials. The original oracle supplies the unlit and slide prerequisites.

## Pinned file contents

| Original path | Original Git blob | Edited path | Edited Git blob |
| --- | --- | --- | --- |
| `inspection.tsx` | `128096042babe1bbdbf49ff76ffa7e5d65aa9e0c` | `inspection.tsx` | `67bccbcb4305e8e11a7c22ba259563b64895ab37` |
| `use-house-round.ts` | `d7b8c0a4fb7a5e81e898542ca5a9e296bb0f555e` | `use-house-round.ts` | `3abcd3ed93c710f2f20f2e1bb73beadfc8713757` |
| `game.ts` | `f21de17dc01edaace2f5a2cfddce1c98dc2ea90d` | `projector-game.ts` | `f6f8218f173de630f86eb368b723dd3448d01f90` |
| `index.tsx` | `903d8768af83041bf861206a6aff477cee3575ff` | `index.tsx` | `903d8768af83041bf861206a6aff477cee3575ff` |

## Independent evidence spans

The expected ranges below cover complete UTF-8 lines, excluding the last line ending. Byte ranges are zero-based and half-open. Lines are one-based and inclusive. Adjacent excerpts can jointly establish a fact. Check the returned bytes against the identified blob.

| Evidence | Original path | Lines in both versions | Original bytes | Edited bytes |
| --- | --- | --- | --- | --- |
| UI import | `inspection.tsx` | 5–5 | `191..253` | `191..263` |
| Release and miss flag | `inspection.tsx` | 305–315 | `9767..10070` | `9777..10080` |
| Status renders feedback from the game and miss flag | `inspection.tsx` | 290–292 | `9306..9430` | `9316..9440` |
| Feedback branches | `inspection.tsx` | 319–339 | `10086..10931` | `10096..10941` |
| Round imports reducer | `use-house-round.ts` | 2–2 | `34..101` | `34..111` |
| Dispatch and next state | `use-house-round.ts` | 35–41 | `1436..1693` | `1446..1703` |
| Same-room commit | `use-house-round.ts` | 52–55 | `1873..1993` | `1883..2003` |
| Attic action dispatch | `game.ts` | 63–70 | `1877..2299` | `1877..2299` |
| Distance | `game.ts` | 51–53 | `1286..1391` | `1286..1391` |
| Reveal and preserved dials | `game.ts` | 54–62 | `1392..1876` | `1392..1876` |
| Round provides perform | `index.tsx` | 29–40 | `1236..1413` | `1236..1413` |
| Inspection receives perform | `index.tsx` | 174–174 | `5119..5202` | `5119..5202` |
