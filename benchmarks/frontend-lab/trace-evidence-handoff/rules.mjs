// Execute the actual staged modules; do not copy their implementation.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const fixture = resolve(process.argv[2]);
const rows = [];
for (const variant of ['original', 'edited']) {
  const module = variant === 'original' ? 'rules.ts' : 'deadline-rules.ts';
  const increment = variant === 'original' ? 10 : 7;
  const active = await import(pathToFileURL(`${fixture}/${variant}/demos/merge-bouncer/${module}`));
  const round = active.initialRound();
  active.step(round, 1);
  const before = structuredClone(round);
  active.act(round, 'extend');
  assert.equal(round.remaining, before.remaining + increment);
  assert.equal(round.deadline, before.deadline + increment);
  assert.equal(round.elapsed, before.elapsed);
  assert.equal(round.extended, true);
  assert.match(round.feedback, new RegExp(`\\+${increment} seconds`));
  const first = structuredClone(round);
  active.act(round, 'extend');
  assert.deepEqual(round, first);
  active.step(round, 0.25);
  assert.equal(round.remaining, first.remaining - 0.25);
  for (const status of ['won', 'lost']) {
    const ended = { ...active.initialRound(), status };
    const saved = structuredClone(ended);
    active.act(ended, 'extend');
    assert.deepEqual(ended, saved);
  }
  if (variant === 'edited') {
    const inactive = await import(pathToFileURL(`${fixture}/edited/demos/merge-bouncer/rules.ts`));
    const other = inactive.initialRound();
    inactive.act(other, 'extend');
    assert.equal(other.remaining, 55);
    assert.notEqual(other.remaining, 45 + increment);
  }
  rows.push({ variant, active: module, increment, before: [before.remaining, before.deadline],
    after: [first.remaining, first.deadline], repeat: 'unchanged', tick: 'counts down',
    ended: 'unchanged', inactive_sibling: variant === 'edited' ? 'rejected' : null });
}
console.log(JSON.stringify({ kind: 'actual-rule-execution', rows,
  limits: 'Pure rule execution; React click delivery, hook wiring and HUD inferred from source.' }, null, 2));
