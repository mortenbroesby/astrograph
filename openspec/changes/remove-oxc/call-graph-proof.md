# Verify the shared JavaScript and TypeScript call graph with Tree-sitter

Use the registered checked parse to derive bounded per-file facts for references, callers and callees. Keep the existing path and impact consumers, eligible module resolution, adapter response bounds, and live source recheck. Do not retain a second production parser for call analysis.

## Binding and execution facts

- Resolve declaration identity through lexical scope. Preserve writable references while withholding an original callable link after effective writes. Cover directly exported functions, named relative imports, immutable aliases, nested and block shadowing, namespaces and decoded identifier spelling.
- Keep conservative handling of direct eval, dynamic scope, mapped arguments, initialized var redeclarations, loop writes and ambiguous module resolution. A function can be referenced without being callable to a proven destination.
- Attribute direct calls to the selected named executing body. Preserve deferred instance-field abstention and the existing immediate static field and computed class-key cases.
- Share parsed facts across query modes and bound syntax visits, traversal, identifier binding lookups, alias expansion and emitted evidence with the existing analysis budget.

## Reproduction and product checks

The baseline is the integrated handler tree `92db0e170181b6ff8142e25802607c4334bdca3c`. The unchanged call analysis passed 45 of 46 tests locally, with the non-UTF-8 pathname fixture skipped by macOS. The complete suite passed in the hosted Linux gate. [Baseline test source](https://github.com/mortenbroesby/astrograph/tree/92db0e170181b6ff8142e25802607c4334bdca3c/tests) · [Hosted gate](https://github.com/mortenbroesby/astrograph/actions/runs/47734371313)

Run the existing maintained suites using the immutable exact candidate as ASTROGRAPH_BINARY:

```sh
PYTHONPATH="$PWD/tests:$PWD/benchmarks" ASTROGRAPH_BINARY=/absolute/path/to/astrograph \
  python3 -B -m unittest -v test_call_hierarchy test_semantic_references \
  test_verified_call_path test_verified_call_impact
```

The semantic reference identity test replays shadowing, unrelated properties and retargeting. The call path and impact linked tests require both current revisions and expected graph edges in the two worktrees. The caller tests include independently labelled exact CRLF and non-ASCII spans, alias changes, mapped parameters, wrapped eval, and deferred class values and computed keys. The non-UTF-8 pathname check needs a filesystem that supports that fixture. On each replay, require current bytes for every cited edge and the same bounds and unresolved behavior.

Use the existing pinned negative path/impact evidence mutation or an immutable candidate build which changes a single destination or coordinate. Establish the exact expected wrong edge before running the negative. Record the observed failed assertion and confirm the unmodified candidate passes the same check.

## Live exact-source fixtures

For a concise same-length binding-write control, use these sources at checkout root and retain LF endings. The third line of target.ts is a 21-byte field. Run with the padded comment first and then with `chosen = replacement;` in the same position.

```ts
// target.ts, omit this filename line
export function chosen() { return 'old'; }
function replacement() { return 'new'; }
/*                 */
export function consumer() { return chosen(); }
```

```ts
// entry.ts, omit this filename line
import { chosen as selected } from './target';
export function imported() { return selected(); }
```

Call MCP `find_references` and `get_call_hierarchy` with the checkout's absolute path as `repo` and `target.ts::chosen#function` as `symbol_id`. With padding there are two verified callers and two references. After the write there are zero verified callers and three references. The retained sites are `entry.ts:2` and `target.ts:4`, and the added write site is `target.ts:3`. Reopen the exact coordinates from the active checkout for each site.

For the destination retarget, restore the padded comment in `target.ts` and add a same-named export in a separate file:

```ts
// second.ts, omit this filename line
export function chosen() { return 'second'; }
```

Place the same three files at each root in a pair of linked worktrees and query both from running MCP sessions. For each root use the `repo` argument from the write control, and query both `target.ts::chosen#function` and `second.ts::chosen#function` through `find_references` and `get_call_hierarchy`. In one worktree change only `./target` to `./second` in `entry.ts` and restore that file's original mtime. The replacement and original import strings have the same size.

| Checkout and state | References to target.ts | Callers of target.ts | References to second.ts | Callers of second.ts |
| --- | --- | ---: | --- | ---: |
| Either checkout before the edit | entry.ts:2, target.ts:4 | 2 | none | 0 |
| Edited checkout after the edit | target.ts:4 | 1 | entry.ts:2 | 1 |
| Untouched checkout after the edit | entry.ts:2, target.ts:4 | 2 | none | 0 |

Check each exact reference span against the checkout bytes. Confirm `find-references FILE chosen --root CHECKOUT` agrees with MCP for both targets. Use the existing path and impact suites for the shared consumers and their independent wrong-evidence mutations.
