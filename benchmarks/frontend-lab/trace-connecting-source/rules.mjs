// Execute the actual graph rules with original, generated input. No React runtime.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

const labels = JSON.parse(readFileSync(resolve(process.argv[2]), 'utf8'));
const root = resolve(labels.fixture_root, 'dependency-map');
// Original input for a reverse-dependency chain plus an unrelated edge.
const links = [
  {source:'direct-a', target:'react-dom'},
  {source:'indirect-a', target:'direct-a'},
  {source:'indirect-b', target:'indirect-a'},
  {source:'unrelated', target:'elsewhere'},
];
const rows = [];
for (const variant of ['original','edited']) {
  const task = labels.interactions['dependency-map'];
  const active = task.retarget[variant === 'original' ? 'old_implementation' : 'new_implementation'];
  const module = await import(pathToFileURL(resolve(root, variant, active)));
  const result = module.impactOf('react-dom', links);
  const direct = [...result.values()].filter(d => d === 1).length;
  const indirect = result.size - direct - 1;
  assert.equal(result.get('react-dom'), 0);
  assert.equal(direct, 1);
  assert.equal(indirect, variant === 'original' ? 2 : 0);
  assert.equal(result.has('unrelated'), false);
  if (variant === 'edited') {
    const old = await import(pathToFileURL(resolve(root, variant, task.retarget.old_implementation)));
    assert.equal(old.impactOf('react-dom', links).size, 4);
  }
  rows.push({variant, direct, indirect, selectedRetained:true, unrelatedExcluded:true});
}
console.log(JSON.stringify({kind:'Actual pure-rule execution with generated links', rows,
  limits:'Generated graph, not the build-time workspace graph. React event delivery, reset/remount and visible rendering remain source-inferred.'}, null, 2));
