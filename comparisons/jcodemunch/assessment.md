# Astrograph assessment

**Baseline** · 15 December 2026 · Astrograph 2.4.0 at [be51a2c5](https://github.com/mortenbroesby/astrograph/commit/be51a2c5a1672ed7fd6551522c635279d563b9ab) · jCodeMunch MCP 1.108.501

This is a directed replay on original examples. It covers selected questions. No decision has been made to adopt a capability. For the other catalog items, absence of an assessment means **unassessed**.

See the [capability comparison](capabilities.md) for all 91 actions and [design questions](principles.md) for challenges to a proposal.

See [earlier studies](studies.md) for other revisions, installed replays and prior decisions. Keep their results separate from this baseline.

**15 December 2026 follow-up.** The [Area 6 replay](languages.md) with
jCodeMunch 1.108.543 recovered both owners on all eight shared suffixes.
Vue symbol retrieval still needed a file read. Keep Astrograph's language
boundaries and test ownership separately from grammar acceptance.
Comparative contributor effort remains unknown.

For the subsequent six-area review, see the [decisions by action](../../engineering/backlog/174.md#decisions-from-the-six-investigations)
and [delivery sequence](../../engineering/backlog/174.md#delivery-sequence).
The worksheet below retains its historical versions and scope.

## Decision worksheet

Each status applies to the specific Astrograph task at this revision. It is not a parity verdict. The owner can record a decision after evaluating the remaining gap.

| Task | Status | What would change the assessment? | Owner decision |
| --- | --- | --- | --- |
| [S5](scenarios.md#s5) · Rediscover edited source | Met | A fresh lookup returns stale bytes | Open |
| [S3](scenarios.md#s3) · Establish all callers and rule out the namesake | Partial | Confirm absence for the unrelated target within explicit scope | Open |
| [N2](scenarios.md#n2) · Open Vue source from its outline | Unmet | A structural selection returns the exact current body | Open |
| [N1](scenarios.md#n1) · Alternate explicit worktree roots | Met | The other branch’s price appears | Open |
| [N4](scenarios.md#n4) · Complete the task within a matched provider budget | Unassessed | A controlled session supplies cost and citation evidence | Open |

## Where the evidence points

### J2 · Protect source freshness

[Case S5](scenarios.md#s5) · [C16](functionality.md#c16) · [C04](functionality.md#c04)

The saved jCodeMunch selection returned 17 immediately after the edit to 29. Restoring the timestamp also preserved the stale result through default refresh. Astrograph’s fresh path-and-name lookup returned 29 under both conditions. This compares recovery paths. It does not show that reusing a stale handle is safe.

**Development check.** Check the old handle separately from fresh discovery. Require current bytes or an explicit stale refusal. Reopen if either path silently reports the old price as current. The repository’s related control is [Parcel refresh study](../../benchmarks/comparators/parcel-refresh.md).

### J5 · Preserve the binding behind an answer

[Case S3](scenarios.md#s3) · [C48](functionality.md#c48) · [C22](functionality.md#c22)

The jCodeMunch caller view found the direct call while its importer view exposed all three consuming files. Astrograph’s one-hop impact located the direct, renamed and forwarded calls. For the unused international declaration Astrograph returned no callers and incomplete coverage. That limitation matters when someone is considering deletion.

**Development check.** Retarget the forwarding file in only one worktree. Require current destinations and a visible limit when a target cannot be resolved. Do not equate an importer with an executed call.

### J1 and J6 · Make partial language support useful

[Case N2](scenarios.md#n2) · [C15](functionality.md#c15) · [C17](functionality.md#c17)

Both tools recovered the TypeScript, Python and Rust bodies in the small examples. Vue is more instructive. jCodeMunch found the declaration and its line but its selected body was empty. Astrograph reported unsupported declaration and outline inputs. Both recovered the relevant source through file reading.

**Open question.** Would a component-aware outline reduce the steps needed to cite a current implementation? Try two script blocks, an unrelated matching string and a moved declaration. Count correct source recoveries and unsupported responses separately.

### J1 and J3 · Recognize equivalent outcomes

[Case S4](scenarios.md#s4) · [Case N1](scenarios.md#n1)

The jCodeMunch name search selected the overload implementation. Astrograph offered both signatures and the body as ambiguous. Range reads recovered the contract. Both tools distinguished the two same-named folders and linked worktrees under explicit selection. A branch switch in place remains untested.

**Development check.** Ask separately for the public contract and the executing body. Preserve checkout identity through every follow-up. Different output shapes can both supply sufficient evidence.

## Where to verify a proposed change

| Decision | Existing Astrograph evidence | Boundary |
| --- | --- | --- |
| Trust an edited declaration | [Parcel refresh](../../benchmarks/comparators/parcel-refresh.md) and [prepared lookup checks](../../rust/tests/worktrees.py) | Same-size and restored-time edits are covered. A delayed read and a restart without any refresh are separate questions. |
| Trust the selected checkout | [Linked worktree tests](../../rust/tests/worktrees.py) | Distinct roots with independent edits do not establish behavior after moving a root. |
| Use a relationship to guide an edit | [Verified call impact](../../tests/test_verified_call_impact.py) and [semantic references](../../tests/test_semantic_references.py) | A reference can be a use without being a call. Inspect the active destination after retargeting. |
| Extend a language | [Declaration support](../../docs/declaration-support.md) and [outline checks](../../tests/test_file_outline.py) | An outline does not establish exact source recovery, caller support or contributor effort. |
| Compare lookup quality | [Matched lookup evidence](../../benchmarks/jcodemunch-matched/README.md) | Different edition and query set. Ranking evidence alone does not establish full-session cost. |

## How to decide whether to pursue a difference

- **Protect an existing strength.** A compact response loses its value if it silently cites an obsolete price. Keep the current-source check when changing ranking or caching.
- **Investigate a user-visible gap.** For Vue, verify whether a developer can recover the right body after an edit and how many follow-up reads it takes. A longer list of supported extensions alone cannot answer this.
- **Accept another route when it supplies the same facts.** An overload picker and an explicit range read can both answer the type question if the reader can identify each contract.
- **Leave an unknown open.** A proposed efficiency improvement needs matched tasks with the same required citations. Neither response bytes nor a tool’s savings estimate establish provider cost.

## Record a new assessment

Add a dated entry only when a decision-relevant result changes. Include the journey, comparison ID, original case, exact Astrograph revision, expected user outcome, observed evidence, strongest contrary example and link to the test or benchmark. Label the outcome **met**, **partial**, **unmet** or **unassessed**. Record any owner decision separately as **adopt**, **adapt**, **design independently**, **defer** or **reject**, with a reason and a reopening condition.

For relative cost or agent success use the [repository benchmark protocol](../../specs/implementation/benchmarks.md). The older [matched lookup study](../../benchmarks/jcodemunch-matched/) used a different comparator version. Do not combine its numbers with this snapshot.

## Reopening definitions and callers

19 December 2026 · Astrograph 2.5.0 built from [3c42a496](https://github.com/mortenbroesby/astrograph/commit/3c42a496) · jCodeMunch MCP 1.108.501, full public surface, local folder index without AI summaries. Use a fresh Git root and fresh index per variation. These are original examples for [agent navigation](../../openspec/changes/improve-agent-navigation/tasks.md).

**Where does decode reject empty input?** Create CRLF files with the following lines. Put 60 copies of two spaces, `// é` and 72 lowercase x characters between the opening line and the check. Close each function on line 63.

| Path | Opening | Line 62 |
| --- | --- | --- |
| long.ts | `function decode(s: string) {` | `  if (!s) throw Error();` |
| long.rs | `fn decode(s: &str) {` | `  if s.is_empty() { panic!() }` |

Astrograph CLI `find-declaration PATH decode` and MCP `find_declaration` resolved one match but omitted the hit, leaving no coordinates. Reducing the padding to one x per line restored both hits. A separate single-line TS function with the same check after a block comment containing 5,000 x characters also lost its hit. jCodeMunch file outline followed by verified symbol source exposed the rejecting branch in each case. This tests the initial handoff. A separate outline could still help recover a location.

**Can I follow the caller back to save?** Save as `store.ts`.

```ts
function save() {}
function store() {
  const publish = () => { save(); };
  return publish;
}
```

Ask each MCP hierarchy for direct callers of save, then request direct callees of the returned caller ID unchanged. Both identified line 3. Astrograph rejected its own ID as absent or ambiguous even though named declaration lookup located publish. jCodeMunch returned save. Appending `function other() { const publish = () => {}; return publish; }` preserved the difference. This demonstrates a hierarchy handoff failure. Source reopening after an edit remains untested.

As a separate owner control, declare Rust unit structs A and B on consecutive lines, then give each its own inherent impl with `fn publish(&self) {}` on lines 3 and 4. Astrograph exact lookup distinguished both parents and reported ambiguity. jCodeMunch outline distinguished both owners and verified source opened for each. This checks declaration identity only.
