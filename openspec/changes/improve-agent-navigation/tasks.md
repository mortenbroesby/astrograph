# Can an agent keep following the code?

These are proposed stories. Each numbered group is an agent question. Split independent changes into separate contracts before coding. Run the [small comparison](design.md#small-comparison-for-every-material-change) for **each** material change, including a split within a story. Keep both the useful example and its counterexample. Check off work only with linked evidence.

## 1. Read a definition that does not fit

**Where does `decode` reject an empty input?**

Start with [exact-declaration](../../specs/exact-declaration/spec.md). Trace the known range through response trimming. Keep path, lines, selection and a bounded read action. If one line cannot fit, report that constraint and a safe local inspection route.

- [x] 1.1 Put the rejecting branch at the end of long TS and Rust functions. Include CRLF, `é` and a separate oversized single-line body. [Baseline and controls](../../../comparisons/jcodemunch/assessment.md#reopening-definitions-and-callers)
- [ ] 1.2 Follow each continuation without guessing offsets, reconstruct the allowed bytes and cite the rejecting branch. Verify through CLI and MCP.
- [ ] 1.3 Change one byte before resuming. Reject stale evidence and never splice revisions.
- [ ] 1.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 2. Open the caller the tool just returned

**Which `publish` called `save`, and what else does it do?**

Start with [selected-source](../../specs/selected-source/spec.md). Replay the caller ID unchanged through hierarchy first. Check the advertised source action separately. Check for loss of owner or position between relationship output and selection validation before adding a new ID.

- [x] 2.1 Call `save()` from a nested TS `publish` and add a same-name sibling in another scope. Use two Rust types with inherent `publish` methods as the selection control. [Baseline and controls](../../../comparisons/jcodemunch/assessment.md#reopening-definitions-and-callers)
- [ ] 2.2 Follow the returned caller back to the original callee. Open the exact enclosing body and verify its owner in a fresh process using the advertised action. Verify through CLI and MCP.
- [ ] 2.3 Rename the selected declaration or use a sibling checkout. Refuse the old selection even when the name survives.
- [ ] 2.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 3. See the declarations that explain a file

**Where is `retry` defined and what state does it capture?**

Start with [file-outline](../../specs/file-outline/spec.md). Compare named lookup with outline rows before changing the walker. Preserve owner and distinguish data, type, callable and nested declarations. Split unsupported forms by syntax.

- [ ] 3.1 Use a TS type, initialized field, local `const retry = () => limit` and named object method. Repeat applicable forms in JS, MJS and CJS. Include a Rust nested named function. Capture the current answer before editing.
- [ ] 3.2 Open each advertised row at its own source range and show that the body reads `limit`. Keep the Rust nested item selectable. Verify through CLI and MCP.
- [ ] 3.3 Add a same-name local and an anonymous callback. Do not invent a global declaration or treat a type as executable.
- [ ] 3.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 4. Follow a method without guessing the receiver

**Which `flush` can `tick` reach?**

Start with [direct-callees](../../specs/direct-callees/spec.md). Preserve the receiver and enclosing owner at the call site. Require binding evidence for a verified destination. Keep unresolved JS dispatch as a candidate. Scope Rust proof to an unambiguous inherent method on a concrete type.

- [ ] 4.1 Use the Meter and Log classes in the design. Pair with Rust `impl Meter` and `impl Log` each defining `flush` and a direct `self.flush()` inside Meter. Capture the current answer before editing.
- [ ] 4.2 Walk from the method to the call site and back from the supported target. Check the exact receiver expression and the certainty in each direction. Verify through CLI and MCP.
- [ ] 4.3 Replace `this` with an unknown argument or use a Rust trait object. Do not claim a unique target by spelling.
- [ ] 4.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 5. Explain the imported utility

**Which formatter does `render` call, and what transformation happens?**

Start with [module-importers](../../specs/module-importers/spec.md). Trace the local binding through each export to a single file. Test a literal CJS require separately. Pair with two C files each defining `static tidy` to expose global name matching.

- [ ] 5.1 Create `export const tidy = s => s.trim()` and a decoy that uppercases. Import `tidy as clean` and call `clean(label)`. Start with explicit MJS, then vary `.js` to TS, inherited aliases, extensionless paths and directory indexes separately. Capture the current answer before editing.
- [ ] 5.2 Cite the import, call and implementation and explain trimming. Retarget the import and confirm the answer changes. Keep C textual leads file-qualified. Verify through CLI and MCP.
- [ ] 5.3 Introduce conflicting resolution paths or computed require. Report ambiguity or unsupported resolution without naming a winner.
- [ ] 5.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 6. Distinguish rendering, passing and calling

**Where is `Card` rendered and is `save` invoked here?**

Start with [semantic-references](../../specs/semantic-references/spec.md). Separate tag binding, callback value and direct call. Reuse eligible JSX citation work and document any remaining reference gap before expanding it.

- [ ] 6.1 Use `import { Card as Tile }` in TSX with `<Tile onSave={save} />`, `save()` and a string containing the tag. Repeat in JSX and control with a Rust function passed as a value. Capture the current answer before editing.
- [ ] 6.2 Cite the opening tag and callback separately. Verify only the explicit invocation appears as a direct call. Verify through CLI and MCP.
- [ ] 6.3 Shadow `Tile` locally, add `<div />` and a closing tag. Exclude unrelated, intrinsic and duplicate sites.
- [ ] 6.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 7. Keep investigating when symbol lookup fails

**Where is `queue-drained` used when it has no declaration?**

Start with [search-source-coverage](../../specs/search-source-coverage/spec.md). Try the existing scoped occurrence operation before adding automatic routing. Provide a usable literal action with the original scope. Check C eligibility explicitly.

- [ ] 7.1 Place the literal in a JS event registration, a Rust string and a C string plus a comment. Add an ignored file and a genuinely absent string. Capture the current answer before editing.
- [ ] 7.2 Follow the action to the exact current lines in eligible files. Identify text as text and state any coverage gaps. Verify through CLI and MCP.
- [ ] 7.3 Search the absent string and a similarly spelled name. Never assert a verified caller from text or an exhaustive miss from partial coverage.
- [ ] 7.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 8. Explain a route and its reverse impact

**How does `submit` reach `persist`, and who else can trigger it?**

Start with [verified-call-path](../../specs/verified-call-path/spec.md). Preserve endpoints, evidence for each edge and the direction on resume. Check current pagination before changing response limits.

- [ ] 8.1 Create `submit → validate → persist` and `retry → persist` with an unrelated same-name target. Force a partial response. Use a Rust declaration read to check shared continuation validation independently of graph support. Capture the current answer before editing.
- [ ] 8.2 Follow forward and reverse continuations to reproduce the source-backed steps and both incoming sites without duplicates. Verify through CLI and MCP.
- [ ] 8.3 Remove the middle call between pages and add a cycle. Reject stale continuations, terminate and never infer a path from endpoints alone.
- [ ] 8.4 Compare both variations with jCodeMunch and record the source-backed decision for each change.

## 9. Verify each delivery

- [ ] 9.1 Before promotion, link the backlog record, check existing owners and freeze the affected capability delta, supported forms, exclusions and independent source expectations.
- [ ] 9.2 Have an independent reviewer replay the exact candidate, including the misleading case and a second language. Revise any unsupported certainty before integration.
- [ ] 9.3 After each merge, replay the installed build on the same question and variant. Link current citations and remaining gaps. Leave unresolved stories open.
