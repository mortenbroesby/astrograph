import assert from 'node:assert/strict'
import { registerHooks } from 'node:module'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const [workspaceRoot] = process.argv.slice(2)
if (!workspaceRoot) {
  console.error('Usage: node --experimental-strip-types grade-store.mjs WORKSPACE_ROOT')
  process.exit(2)
}

const entry = pathToFileURL(resolve(workspaceRoot, 'src/vanilla.ts')).href
const hook = registerHooks({
  load(url, context, nextLoad) {
    // The pinned package declares CommonJS, but its source uses ESM syntax.
    const options = url === entry ? { ...context, format: 'module-typescript' } : context
    return nextLoad(url, options)
  },
})
const { createStore } = await import(entry)
hook.deregister()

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
