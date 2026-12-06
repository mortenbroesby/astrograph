import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { stripTypeScriptTypes } from 'node:module'
import { resolve } from 'node:path'

// Exact UTF-8 bytes from vanilla.ts and the three frozen controls in controls.py.
// Unrecognized candidates require a separate isolated evaluator.
const trustedSourceHashes = new Set([
  '396aea7a580862e283f533afc74b26e0f2a9899a1e666c8b1d494aeebe20e7bc', // upstream
  '57bb1f3016b76d76ca77a90f5dd7c6f44f7956c2f9f98e2020bd708a2c60cb86', // seed
  'bb1b01da542471685b268540f1b58bdda014e9afd5e9d2d46126fd0183ee1a55', // partial
  'c8906afef3acb21c37e63e2582b1ab5481aaee69cae5388308d94cdc580b9e96', // alternate
])

const [workspaceRoot] = process.argv.slice(2)
if (!workspaceRoot) {
  console.error('Usage: node --experimental-strip-types grade-store.mjs WORKSPACE_ROOT')
  process.exit(2)
}

const source = await readFile(resolve(workspaceRoot, 'src/vanilla.ts'))
const sourceHash = createHash('sha256').update(source).digest('hex')
if (!trustedSourceHashes.has(sourceHash)) {
  // Exit 2 is a refusal before grading. Exit 1 means a vetted source failed a check.
  console.error(`REFUSED unrecognized store source (SHA-256 ${sourceHash})`)
  process.exit(2)
}
const javascript = stripTypeScriptTypes(source.toString('utf8'))
const moduleBytes = Buffer.from(javascript).toString('base64')
const { createStore } = await import(`data:text/javascript;base64,${moduleBytes}`)

const checks = [
  ['repeated NaN is a no-op', () => {
    const store = createStore(() => NaN)
    let notifications = 0
    store.subscribe(() => notifications++)
    store.setState(NaN)
    store.setState(() => NaN)
    assert.equal(store.getState(), NaN)
    assert.equal(notifications, 0)
  }],
  ...[[0, -0], [-0, 0]].map(([initial, next]) => [
    Object.is(initial, 0) ? '+0 to -0' : '-0 to +0',
    () => {
      const store = createStore(() => initial)
      const notifications = []
      store.subscribe((current, previous) => notifications.push([current, previous]))
      store.setState(() => next)
      store.setState(next)
      assert.equal(store.getState(), next)
      assert.deepEqual(notifications, [[next, initial]])
    },
  ]),
  ['ordinary values and unsubscribe', () => {
    const store = createStore(() => 5)
    const notifications = []
    const unsubscribe = store.subscribe((current, previous) => notifications.push([current, previous]))
    store.setState(5)
    store.setState((value) => value)
    store.setState(7)
    store.setState(7)
    assert.equal(store.getState(), 7)
    assert.deepEqual(notifications, [[7, 5]])
    unsubscribe()
    store.setState(9)
    assert.equal(store.getState(), 9)
    assert.deepEqual(notifications, [[7, 5]])
  }],
  ['object merge and explicit replace', () => {
    const initial = { changed: 1, retained: 2 }
    const replacement = { changed: 4 }
    const store = createStore(() => initial)
    const notifications = []
    store.subscribe((current, previous) => notifications.push([current, previous]))
    store.setState(initial)
    store.setState({ changed: 3 })
    const merged = store.getState()
    assert.deepEqual(merged, { changed: 3, retained: 2 })
    store.setState(replacement, true)
    assert.equal(store.getState(), replacement)
    assert.deepEqual(notifications, [[merged, initial], [replacement, merged]])
    assert.equal(notifications[0][1], initial)
    assert.equal(notifications[1][1], merged)
  }],
]

let failures = 0
for (const [label, check] of checks) {
  try {
    check()
    console.log(`PASS ${label}`)
  } catch (error) {
    failures++
    console.error(`FAIL ${label}\n${error.message}`)
  }
}
process.exitCode = failures > 0 ? 1 : 0
