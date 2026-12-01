// Execute the actual pinned TypeScript modules; never copy their implementation.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const fixture = resolve(process.argv[2]);
const rows = [];
for (const variant of ['original', 'edited']) {
  const horizontal = variant === 'original' ? 1 : 2;
  const module = variant === 'original' ? 'game.ts' : 'projector-game.ts';
  const active = await import(pathToFileURL(`${fixture}/${variant}/demos/birthday-house/${module}`));
  const ready = { ...active.initialState(), room: 2, inserted: true, wickLit: true,
    horizontal, vertical: 2 };
  assert.equal(active.beamDistance(ready), 0);
  assert.deepEqual(active.act(ready, 'project'), { ...ready, revealed: true });
  const controls = {
    'opposite-horizontal': { horizontal: variant === 'original' ? 2 : 1 },
    'wrong-vertical': { vertical: 1 },
    'missing-slide': { inserted: false },
    'unlit-wick': { wickLit: false },
    'wrong-room': { room: 1 },
    'far-miss': { horizontal: 0, vertical: 0 },
  };
  for (const change of Object.values(controls)) {
    const state = { ...ready, ...change };
    assert.equal(active.act(state, 'project'), state);
  }
  if (variant === 'edited') {
    const inactive = await import(pathToFileURL(`${fixture}/edited/demos/birthday-house/game.ts`));
    assert.equal(inactive.beamDistance(ready), 1);
    assert.equal(inactive.act(ready, 'project'), ready);
  }
  rows.push({ variant, active: module, target: [horizontal, 2], reveal: 'passed',
    unchanged_state_controls: Object.keys(controls), inactive_sibling: variant === 'edited' ? 'rejected' : null });
}
console.log(JSON.stringify({ kind: 'actual-rule-execution', rows,
  limits: 'Rule modules executed; React event delivery, round hook and browser rendering inferred from source.' }, null, 2));
