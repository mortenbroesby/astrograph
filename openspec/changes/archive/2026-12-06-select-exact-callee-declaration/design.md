## Reproduced selection gap

Use these sibling files in a checkout. The handler's `act` binding selects the inner `execute`. Both declarations are valid independently.

```ts
function execute() { return 'outer'; }
export function controls() {
  function release() { return 'actual'; }
  function execute() { return release(); }
  return { act: execute };
}
```

```tsx
import { controls } from './active';
export function Panel() {
  const ui = controls();
  return <button onClick={() => ui.act()}>Restart</button>;
}
```

On merged `772143107c3cb1580c8648f7f7fb8329111fce02`, MCP `read_source` over `panel.tsx` lines 1–5 at 4,000 bytes identifies `active.ts` line 4, bytes 112–152, exactly `function execute() { return release(); }`. MCP outgoing hierarchy rejects `active.ts::execute#function` as absent or ambiguous. The call owned by the selected declaration is `release()` on line 4, with its local destination on line 3. [Merged member result](https://github.com/mortenbroesby/astrograph/pull/524)

## Selection and freshness

Use the existing public outgoing hierarchy and existing parser. The reusable selection should include the half-open declaration byte range and a version of the exact destination bytes. The existing BLAKE3 dependency can identify those bytes. Bind selection to the active checkout and verify the current declaration name and full span. A stale selection must fail even when a same-length edit preserves the offsets. Scope this change to outgoing calls from the selected declaration. Preserve source, analysis and response limits.

Use the original and retargeted Restart cases to check regression behavior. Add a synthetic outer function with its own call, then verify both selected declarations and the original ambiguity failure. Apply a same-length edit in a linked worktree, reject stale evidence and verify the fresh exact target without changing the original checkout.
