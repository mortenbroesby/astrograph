# Verify TSX click handler connections with Tree-sitter

Use the registered TSX parser to select the existing supported `onClick` handlers and verify their lexical receiver or named import. Reuse scoped declaration and write facts and the verified factory return's fixed member facts. Expose the same exact source coordinates, candidate limit, response bounds and source order across CLI and MCP. Preserve occurrence continuations and fallback when a handler or receiver cannot be verified.

Match the existing supported arrow bodies, imported handler references, supplied state callbacks and simple const receivers initialized by a direct factory call. Verify the declaration in effect at the selected use. Keep receiver members from unrelated nested handlers out of the selected connection. Preserve the existing direct property-write controls, including computed writes, deletes and updates.

## Reproduced false link

In the merged factory-return build a TSX click handler calls `ui.act()` on a const receiver initialized by an imported factory. Before rendering, direct `eval("ui.act = replacement")` changes the property. The equivalent strict JavaScript module returns `changed` from the replacement. Both public range adapters must preserve the exact button source and withhold the original callable. The same fixture without the edit must retain the original link. A normal source assignment is a control and already invalidates the connection. Exercise the literal change in one of two running linked checkouts with equal bytes and restored mtime. Confirm that the untouched peer retains its original link.

Run the existing control-source continuation, selected-source and live worktree checks. Keep omissions visible when source proof is unavailable. Use the same change's next call-hierarchy task for references, callers and callees.

## Exact reproduction

Use these UTF-8 files with LF line endings and a final newline. Generate the fixed-width field programmatically to keep the size check independent of whitespace rendering.

```ts
// active.ts, omit this filename line
function execute() { return 'original'; }
export function controls() { return { act: execute }; }
```

Generate `panel.tsx` with this Python script in the fixture root. Change only the selected value of `mutation` between the original and the edited source.

```python
from pathlib import Path

dynamic = 'eval("ui.act = replacement");'
unchanged = '/*' + ' ' * (len(dynamic) - 4) + '*/'
mutation = unchanged  # Use dynamic for the equal-length edit.
Path("panel.tsx").write_bytes((
    "import { controls } from './active';\n"
    "export function Panel() {\n"
    " const ui = controls(); const replacement = () => 'changed'; "
    + mutation + "\n"
    " return <button onClick={() => ui.act()}>Restart</button>;\n"
    "}\n"
).encode())
```

From the fixture root, run `astrograph read-source panel.tsx 4 4 --max-result-bytes 4000` and MCP `read_source` with `{"path":"panel.tsx","start_line":4,"end_line":4,"max_result_bytes":4000}`. Compare the complete result objects and verify that the reported byte range slices line 4 exactly. Original and edited byte coordinates are identical. In the predecessor both adapters report `verified_handlers[0].member_target.name == "execute"` on both revisions. On the candidate that link must be present in the original and absent in the edit. The explicit assignment control replaces the field with `ui.act = replacement;` and withholds the link in both predecessor and candidate.

For the independent runtime result, feed the two lines of `active.ts` to `node --input-type=module` followed by a function containing the fixture's exact third line and `return ui.act();`. Call the function with `console.log`. Compare `original` for the padding control and `changed` for each of the dynamic and explicit assignment cases.
