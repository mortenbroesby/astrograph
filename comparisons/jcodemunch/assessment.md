# Astrograph assessment

**Baseline** · 15 December 2026 · Astrograph 2.4.0 at [be51a2c5](https://github.com/mortenbroesby/astrograph/commit/be51a2c5a1672ed7fd6551522c635279d563b9ab) · jCodeMunch MCP 1.108.501

This is a directed replay on original examples. It covers selected questions. No decision has been made to adopt a capability. For the other catalog items, absence of an assessment means **unassessed**.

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

## Replay the bounded Astrograph checks

From the repository root, with Git, Python 3.10+ and a trusted Astrograph executable, run

```sh
python3 -B comparisons/jcodemunch/examples/check.py /absolute/path/to/astrograph
```

The check creates disposable folders and a temporary cache. It does not run jCodeMunch. It checks bytes, call and reference sites, ambiguity, freshness on fresh reads and checkout isolation. Negative-control coverage and Vue support are reported separately. A failure on a future revision deserves investigation. A deliberately improved contract may warrant updating the expectation.

## Record a new assessment

Add a dated entry only when a decision-relevant result changes. Include the journey, comparison ID, original case, exact Astrograph revision, expected user outcome, observed evidence, strongest contrary example and link to the test or benchmark. Label the outcome **met**, **partial**, **unmet** or **unassessed**. Record any owner decision separately as **adopt**, **adapt**, **design independently**, **defer** or **reject**, with a reason and a reopening condition.

For relative cost or agent success use the [repository benchmark protocol](../../specs/implementation/benchmarks.md). The older [matched lookup study](../../benchmarks/jcodemunch-matched/) study used a different comparator version. Do not combine its numbers with this snapshot.
