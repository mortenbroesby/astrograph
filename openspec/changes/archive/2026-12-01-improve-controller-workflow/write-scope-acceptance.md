# Write scopes and acceptance pins

These acceptance inputs apply to the write-scope slice of [engineering coordination](specs/engineering-coordination/spec.md#requirement-precise-scope-and-acceptance-pins).

A write root without a trailing slash owns exactly the named repository path. A root with a trailing slash owns its descendants at path-component boundaries. Both submission paths must accept only paths owned by the frozen scope. Recovery must retain its existing restriction to the already submitted paths and the frozen scope.

Reservation must allow sibling files and directories that share only a textual prefix. It must block equal paths, overlapping subtrees, and Git file/directory collisions, including a file path that would replace the root of a reserved subtree. Existing explicit contract conflicts and dependency checks still apply.

For refreshed submission, the selected contract and pinned acceptance input must still match the approved base. An edit to a separate scheduling document may pass if the refreshed candidate satisfies ancestry, default-tip and write-scope checks. A changed or missing acceptance input or a changed frozen contract must block the submission. A new task should pin the narrow document containing its acceptance evidence. Record scheduling context as an alignment reference so it does not become an acceptance-file pin.

Verify all cases in disposable linked worktrees and retain the actual before-and-after evidence in the change checklist.
