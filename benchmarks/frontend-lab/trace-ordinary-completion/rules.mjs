// Run actual staged TypeScript with an independent sieve as the count oracle.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const fixture = resolve(process.argv[2]);
function sieve(limit) {
  const composite = new Uint8Array(limit + 1);
  let count = 0;
  for (let n = 2; n <= limit; n++) {
    if (composite[n]) continue;
    count++;
    for (let m = n * n; m <= limit; m += n) composite[m] = 1;
  }
  return count;
}
const rows = [];
for (const variant of ['original', 'edited']) {
  const active = variant === 'original' ? 'compute.ts' : 'main-thread-compute.ts';
  const module = await import(pathToFileURL(`${fixture}/${variant}/demos/web-worker-comparison/${active}`));
  const bound = variant === 'original' ? 500000 : 100000;
  const observed = module.countPrimes(500000);
  assert.equal(observed, sieve(bound));
  assert.equal(module.countPrimes(100000), sieve(100000));
  assert.equal(module.countPrimes(2), 1);
  assert.throws(() => module.countPrimes(2000001), RangeError);
  let inactive = null;
  if (variant === 'edited') {
    const sibling = await import(pathToFileURL(`${fixture}/edited/demos/web-worker-comparison/compute.ts`));
    inactive = sibling.countPrimes(500000);
    assert.equal(inactive, sieve(500000));
    assert.notEqual(observed, inactive);
  }
  rows.push({variant, active, selected:500000, inclusive_bound:bound, observed_count:observed,
             independent_sieve:true, inactive_count:inactive});
}
console.log(JSON.stringify({kind:'actual-rule-execution', rows,
  limits:'Pure TypeScript calculation; React event delivery, frame completion and status rendering inferred from source.'}, null, 2));
