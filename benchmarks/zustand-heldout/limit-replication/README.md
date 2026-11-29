# Replicating the visible search limit on a second task

From a clean checkout, run `python3 -B benchmarks/zustand-heldout/limit-replication/replay_replication.py`. The public replay uses the independently authored #292 oracle, the two authenticated public source blobs, frozen real answers and blind per-claim judgments. It requires no provider or private inputs. The output includes the full schedule, source-grounding results, normalized provider counters, all-attempt costs, exposure and negative controls.

The launch manifest was committed and pushed at `33c4241fddba6be16a96c55c7199b2632fa7f516` before any scored slot. This was a new, public, three-fact question on the same Zustand revision as #284. For each slot the Mac launcher materialized only `src/middleware/subscribeWithSelector.ts` and `src/vanilla.ts`. A real sandbox probe checked that a permitted source file could be read, a neighboring file could not, and writing into the source root failed. The launcher verified exact bytes before and after each client, used a fresh index cache, and denied client network access. Both directed arms used the unchanged #284 proxy. Only the candidate added the search limit description.

The private host workflow uses `capture_replication.py launch PRIVATE` with the original pinned release in the private directory under macOS temporary storage and the pinned client/interpreter. A launch refuses to overwrite the private roster. `collect_replication.py blind PRIVATE` exports shuffled answers, the public rubric and the two source blobs to the grader. The independent grader binds claim votes to answer hashes before seeing arms or costs. The collector checks each recorded tool invocation and recognizes only scoped Astrograph calls and the observed read-only line-numbered source commands. The blind ID map and the raw invocations stay in private storage. With tiktoken 0.14.0 and the pinned o200k_base vocabulary, `collect_replication.py verify PRIVATE` reconstructs all observations read-only. The `collect` subcommand writes the public observations. Retain raw client, command and model payloads privately.

These seconds span client launch through exit. Preparation, source verification and offline grading are excluded. Tokens use actual provider input plus output, retaining cached/uncached input and reasoning as subsets. Incomplete usage snapshots remain in observations. Monetary cost and an enforced token cap are unknown or unconfigured, as recorded in the manifest. Per-pair differences are descriptive; paired arms share no client or index cache, but may share upstream provider prefix caching.

## Observed result

**Inconclusive.** Each of the eight real clients exited successfully, observed its assigned declaration, found all three expected facts and used source-only native fallback. Independent blinded semantic votes found no contradiction. Yet every answer included at least one additional citation outside the anchor set for its particular claim. The unchanged #292 source scorer recorded 33 such citation errors and assigned zero complete grounded successes in both arms. Neither cost per grounded success is defined.

| Arm | Launched | Grounded | Provider tokens | Input / cached / uncached | Output / reasoning | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original limit description | 4/4 | 0 | 223,143 | 220,277 / 190,208 / 30,069 | 2,866 / 0 | 101.025769 |
| Visible range and default | 4/4 | 0 | 223,307 | 220,291 / 183,552 / 36,739 | 3,016 / 9 | 102.127519 |

Both arms recorded zero cache-write tokens. No search rejected a limit. One-minute host load ranged from 14.68 to 56.37 on four logical CPUs. No comparative timing or benefit conclusion follows from the undefined primary rates.

**One claim illustrates the limitation.** Real slot 1, claim 0, cited middleware lines 51–55 and vanilla lines 83–86. The former includes `selector(api.getState())`. The latter shows `getState` returns current state while `getInitialState` returns the initial state, supporting the claim’s explanation. For the initial-selection fact, the frozen anchors contain only middleware lines 55 and 63–65. Thus the second citation fails the per-citation rule even though it corroborates the claim. The JSON reports the claim index, citation index, facts, path and lines of each off-anchor citation. This example does not establish that all 33 citations were semantically justified. A prospective evaluation can independently adjudicate extra corroborating versus genuinely unsupported citations before another trial. The original grades, citations and experiment decision remain frozen.

A separate synthetic diagnostic uses #292’s previously verified sufficient-source answer across the eight comparable protocol records with modeled 1,000 versus 750 tokens and 10 versus 7.5 seconds. Replacing one synthetic candidate’s citations with the wrong line loses a paired source pass and rejects it. Removing observed treatment makes the diagnostic inconclusive; increasing elapsed cost rejects it. These controls contribute no real attempts, costs or successes.

[Prospective source-rubric calibration is tracked in #299](https://github.com/mortenbroesby/astrograph/issues/299). [Published real replication result on #239](https://github.com/mortenbroesby/astrograph/issues/239#issuecomment-7257706606).


For independent review in the prepared workspace, these read-only commands reconstruct all eight original client receipts and display the source-graded result and explicitly synthetic controls.

```sh
python3 -B -O benchmarks/zustand-heldout/limit-replication/check_private.py target/replay-review/replication-private
python3 -B -O benchmarks/zustand-heldout/limit-replication/replay_replication.py
```

The private checker compares every raw provider snapshot, elapsed receipt, real answer, isolated corpus digest, command and model-visible description. The complete portable-count reconstruction uses the separate pinned-tokenizer command above. The authenticated issue publication can be inspected in `target/replay-review/publication.json`.

When the synthetic candidate loses all four paired passes, its two per-success rates are undefined, but the four observed quality losses still reject it. In the real study both arms scored zero, so there was no observed loss of a paired control pass.

On a capture host with the pinned package and o200k_base vocabulary already cached, run the full private reconstruction with the following command.

```sh
uv run --offline --python 3.12 --no-project --with tiktoken==0.14.0 python -B benchmarks/zustand-heldout/limit-replication/collect_replication.py verify target/replay-review/replication-private
```

### Controller verification with writes and network denied

Run this command from the prepared claimed worktree. It compares the immutable Git launch files and prelaunch timestamp to the actual trace chronology, validates all source blobs and blind grade commitments, negotiates real stdio with the original release directly and through both unchanged adapters using the null device, and reconstructs all portable costs with an already installed Python interpreter and pinned vocabulary. It needs no temporary directory or uv invocation.

```sh
python3 -B -O benchmarks/zustand-heldout/limit-replication/check_roundtrip.py --complete target/replay-review/matrix/passed.json
```

The independently witnessed [integration handoff](https://github.com/mortenbroesby/astrograph/issues/239#issuecomment-7257890597) records grading roles, the blind grade digest and the verified #225 and #239 publications. Its canonical comment projection is supplied in the controller-authenticated `target/replay-review/publication.json`.
