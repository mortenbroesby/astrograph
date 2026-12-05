# Benchmark guide

## Choose a benchmark by decision

| Evidence | Decision it supports | What would change the decision |
| --- | --- | --- |
| [Historical TypeScript runner task](https://github.com/mortenbroesby/astrograph/blob/0e0a308f/bench/tests/fixtures/benchmarks/tasks/task-runner-artifacts.md) | Interpret a pass as finding a relevant symbol. | A workflow-tracing claim needs evidence of artifact construction and persistence. The [historical scorer](https://github.com/mortenbroesby/astrograph/blob/0e0a308f/bench/src/workflows.ts#L98-L104) accepts the name `runBenchmark` alone. |
| [Stage 0 citation pilot](#pilot-observations) | Replay the frozen attempts when checking citation scoring. | Investigate if the scorer accepts either recorded wrong-line citation or rejects a verified citation. |
| [Targeted lookup](token-savings/README.md) | Compare returned text sizes for known locations. | Investigate a size increase for the same lookup and workflow. Keep the shell and whole-file baselines visible. Use the [fixed-hit experiment](compact-search-results.md) to compare encodings. |
| [Matched frontend investigation](frontend-lab/grounded-trace-pairs/results.md) | Decide whether to pursue ordinary client adoption on these cross-file tasks. | Revisit after a change that yields observed unprompted use and grounded answers. The available arm recorded zero uses in nine sessions. Both native and available had zero grounded answers, so cost per success is undefined. |

See the [grader challenge](../specs/implementation/benchmarks.md#challenge-the-grader) before commissioning fresh trials.

## Stage 0 citation replay

This local benchmark asks two literal questions whose answers can be checked directly against pinned source. It supplies a small end-to-end test of citation scoring and native client evidence collection before a Rust retriever exists.

For Rust server startup and repeated search latency, run the [Criterion benchmark](retrieval-timing.md). For paired release CPU, peak RSS and source-graded latency, use the [macOS resource trials](local-index/resource-trials/README.md).

| Corpus and question | Independent source label |
| --- | --- |
| Tiny TypeScript fixture, unit multiplier | The return statement on line 3 of price.ts multiplies by 3. A preceding comment contains a four-byte UTF-8 character. |
| Original Astrograph, integrity digest selection | Lines 27–28 of src/hash.ts associate the integrity case with sha256. The upstream Git blob is 040b959b776edfdb9aecc99ef714706af1787856 at commit 2da87747f1414bc04daf7c1253197310564877ca. |

The [manifest](questions.json) pins SHA-256 for both inputs. The original source file is vendored so a shallow checkout can run the scorer offline. The pilot exposes only the single relevant file in each workspace. Whole-repository discovery, independent held-out questions and post-edit trials belong to subsequent Stage 0 work. [Original source](https://github.com/mortenbroesby/astrograph/blob/2da87747f1414bc04daf7c1253197310564877ca/src/hash.ts)

## Unified benchmark entrypoint

`python3 -B benchmarks/harness.py list` lists the supported operations, input record kinds, environments and whether they launch a client or measured process. `python3 -B benchmarks/harness.py --help` works offline; use `SUITE OPERATION --help` for runner options. Paths are relative to the caller's working directory, and the entrypoint itself can be invoked by absolute path from elsewhere. Output, error streams and exit statuses come from the owning runners.

```sh
python3 -B benchmarks/harness.py historical replay
python3 -B benchmarks/harness.py historical compare
python3 -B benchmarks/harness.py historical compare --control cheaper-wrong-path  # exit 1
python3 -B benchmarks/harness.py historical compare --control omit-failure         # exit 2
python3 -B benchmarks/harness.py native replay benchmarks/runs/fresh-native-capture/final.json
python3 -B benchmarks/harness.py resources replay benchmarks/local-index/resource-trials/comparison.json
```

A real `native run` launches the selected client and may incur provider usage: `python3 -B benchmarks/harness.py native run codex tiny-unit-price 1`. A resource `run` launches the supplied binaries; see the [paired trial instructions](local-index/resource-trials/README.md) for required arguments and host setup. Native session records, historical pilot bundles and paired reports have different formats and cannot be substituted for each other. Original commands remain available.

To add a suite, add an operation entry to `SUITES` in `harness.py` with its existing runner path, any fixed argument prefix, input and output descriptions, environment and process requirement. For example, an offline `example replay` backed by `example_replay.py` could use `('example_replay.py', (), 'example record', 'example report', 'Python', False)`. The runner continues to own argument validation and scoring; add boundary tests for its route and record compatibility. The catalogue currently covers these five migrated interfaces; portable transcript counting, synthetic scaling, comparator expansion and matched-agent studies still use their dedicated runners. [Suite inventory on #237](https://github.com/mortenbroesby/astrograph/issues/237#issuecomment-7256466776)

From a read-only checkout, exercise the catalogue, runner help and the example registration and dispatch in memory with one command (no provider or example runner is launched):

```sh
python3 -B -m unittest tests.test_benchmark_entrypoint.EntrypointTests.test_catalogue_and_rejection tests.test_benchmark_entrypoint.EntrypointTests.test_every_operation_has_offline_help tests.test_benchmark_entrypoint.EntrypointTests.test_extension_example
```

For an online check of the published suite inventory, fetch its GitHub receipt. For offline review, use the controller's saved copy in the same location. The saved copy confirms consistency with the pinned digest. Establishing publication requires the online fetch or independent confirmation from a reviewer who performed it.

```sh
mkdir -p target/replay-review
gh api repos/mortenbroesby/astrograph/issues/comments/7256466776 > target/replay-review/issue-237.json
```

Check the saved receipt from the repository root. This command only reads the file.

```sh
python3 -IB - <<'CHECK'
import hashlib
import json
from pathlib import Path

receipt = json.loads(Path("target/replay-review/issue-237.json").read_bytes())
expected = "331414993f8893bdc855446c25c2ff4d8c45f29862fe8f2c706066ba1dd57c38"
if (receipt["id"] != 7256466776
        or receipt["issue_url"] != "https://api.github.com/repos/mortenbroesby/astrograph/issues/237"
        or hashlib.sha256(receipt["body"].encode()).hexdigest() != expected):
    raise SystemExit("Inventory receipt differs from the published comment")
print(receipt["body"])
CHECK
```

## Deterministic baseline

Run from the repository root using Python 3.9+, grep and sed.

```sh
python3 benchmarks/targeted_read.py > /tmp/astrograph-targeted-read.json
diff -u benchmarks/runs/targeted-read.json /tmp/astrograph-targeted-read.json
python3 benchmarks/replay.py /tmp/astrograph-targeted-read.json
python3 -m unittest discover -s tests
```

The scripted baseline runs two known search-and-read plans using the grep and sed provided on macOS and Ubuntu. Its output records both commands and their stdout sizes. The scorer verifies both source fingerprints before scoring answers, then demands a complete set of answers, the correct path, an exact UTF-8 quote of one to eight consecutive lines (one-based and inclusive, with only the final LF removed), coverage of the labeled decision and the expected literal answer. It exits nonzero on failure. Tests also exercise skipped, duplicate, irrelevant, stale, wrong-answer, altered-source and fabricated-quote cases. The labels and historical source pins are review inputs.

The deterministic replay results are separate from empirical Codex and Copilot outcomes; passing this replay does not establish client success.

## Fresh native trials

Each command runs one noninteractive agent in a temporary directory containing only its corpus. Keep labels and answers outside the client workspace. The local benchmark creates no repository configuration. Shell shims for the clients must resolve outside this checkout. On the development Mac, Copilot needs the existing asdf Node selection exported for the command.

```sh
python3 benchmarks/native_trial.py codex tiny-unit-price 1
ASDF_NODEJS_VERSION=22.23.1 python3 benchmarks/native_trial.py copilot original-integrity-digest 1
```

Use each client with both question IDs and repetitions 1–3. Reruns consume native client usage. Each model command has a 100-second timeout and Copilot's CLI budget is 30 AI credits per trial. Codex uses read-only sandbox mode, an ephemeral session and its standard login. Copilot allows local read tools and disables built-in MCP servers. The pilot used the clients' default model selection. Tool startup and client instructions can contribute to measured input. The trial records a compact answer and selected native counters. Raw client events can contain machine-specific context and remain outside version control.

Each trial reports elapsed seconds, tool calls, native usage if available and a separately scored citation. These historical trial records have null portable counts. The [targeted token benchmark](token-savings/README.md) pins a tokenizer and counts actual tool output on two labeled lookups. Native counters are provider-specific and include client overhead. Elapsed times include startup and provider latency. The first pilot timed the model command only. The replay command's elapsed time also includes its CLI version probe.

The [benchmark protocol](../specs/implementation/benchmarks.md) defines the larger evaluation, including full corpus coverage, controlled retrieval variants and a shared tokenizer.
## Pilot observations

[Sanitized native records](runs/native-pilot.json) contain three fresh sessions for each client on each pinned question. Codex CLI 0.162.1 passed 6/6 with 12 shell calls total and median elapsed time of 19.35 seconds. Copilot CLI 1.0.114 passed 4/6 with 15 tool calls total and median elapsed time of 22.35 seconds. All twelve returned the expected literal answer. Two Copilot answers quoted the correct switch arm and placed it at lines 29–30 or 28–29. The actual range is 27–28. Both failures remain in the report.

Copilot reported gpt-6-luna. The captured Codex events omit a model identifier. Both supplied native usage. Portable token counts and a monetary cost comparison remain unverified. Initial Copilot launches encountered an unresolved asdf shim and the CLI rejected a 3-credit cap before inference. Resolving the shim and using its supported 30-credit minimum enabled the recorded sample. This two-question pilot establishes that the scorer detects a real false citation. It supplies no estimate of Astrograph's benefit.

## Compare quality and cost on the same questions

Run `python3 benchmarks/report.py` to rescore the saved citations and report each client/question pair. The cost per grounded answer includes observed calls from failed trials. A group with zero grounded answers has an undefined cost per success. Session time includes the client and provider. The two-question pilot cannot measure warm retrieval latency or establish a ranking advantage.

### Offline historical measurement replay

Run `python3 -B benchmarks/measurement_replay.py > /tmp/measurement.json` from the repository root. It verifies SHA-256 pins for both artifacts, the labels and original scorers, verifies labeled source bytes, and emits version 1 attempt and group records. It invokes the original citation rubric and compares native group verdicts with `report.py`. No client or credentials are needed. The scorer revision is the pinned base commit; the report identifies the Python version, OS and architecture used for replay. The original host is unknown.

The native timing boundary is the historical model command, including client startup and provider latency, but excluding the later runner's version probe. Targeted reads have no recorded elapsed time. Neither measures time to first evidence. The Copilot integrity group has durations 22.5, 21.8 and 29.0 seconds, one success and two citation failures: 73.3 seconds per grounded success. The original median is 22.5 seconds. For Codex 0.162.1 the report uses the final recorded cumulative input plus output. Cached input and reasoning output are breakdowns within those counters. Copilot’s raw buckets are preserved with a null normalized total because their historical overlap is unverified. [Pinned Codex JSONL writer](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/exec/src/event_processor_with_jsonl_output.rs#L118-L129) · [Provider usage definitions](https://developers.openai.com/api/reference/resources/responses/methods/retrieve) Portable transcript counts and monetary costs are also null. A missing numerator or zero successes leaves the corresponding rate null.

For independent read-only verification, run from the repository root (the `-B` option prevents bytecode writes):

```sh
python3 -B benchmarks/measurement_replay.py | python3 -B -c 'import json,sys; r=json.load(sys.stdin); print(next(g for g in r["groups"] if g["client"] == "copilot" and g["question"] == "original-integrity-digest"))'
python3 -B -m unittest tests.test_measurement_replay.MeasurementReplayTests.test_read_only_negative_inputs tests.test_measurement_replay.MeasurementReplayTests.test_copied_root_also_checks_loaded_scorers tests.test_measurement_replay.MeasurementReplayTests.test_original_rubric_rejects_plausible_wrong_citation
```

The negative tests substitute bytes in memory and require no fixture writes. If the controller supplies the prepared ignored `target/replay-review` directory, these additional commands exercise the actual bad copies; each must exit nonzero and identify respectively the source fingerprint or artifact identity:

```sh
python3 -B -c 'from benchmarks.measurement_replay import replay_all; replay_all("target/replay-review/bad-source")'
python3 -B -c 'from benchmarks.measurement_replay import replay_all; replay_all("target/replay-review/bad-artifact")'
```

For offline inspection of provider evidence in that directory, verify its Git blob identities and inspect the source and documentation without writing:

```sh
git hash-object target/replay-review/event_processor_with_jsonl_output.rs target/replay-review/protocol.rs target/replay-review/exec_events.rs
sed -n '118,129p;505,512p' target/replay-review/event_processor_with_jsonl_output.rs
sed -n '2268,2284p;2452,2465p' target/replay-review/protocol.rs
sed -n '60,73p' target/replay-review/exec_events.rs
sed -n '1590,1604p' target/replay-review/openai-usage.html
```

In order, the expected blobs are `73e0c9d911c82aae67c44e6b1a4ce54c7092b6be`, `841c794d4d46bb5f9da771b88c05fe09c13826bb`, and `06565c097b28d3bf2ad592943cc30c776b45e236`, from Codex commit `092d3acd6bec3e3a14bdc7e7a2810ab628ab759d`. The writer copies the latest thread total into its usage event; the protocol subtracts cached input from input for its non-cached count. The provider documentation explicitly says cached tokens are included in input tokens and reasoning tokens in output tokens. The downloaded documentation is inspection evidence, not a pinned historical API response. The original scorer files and labels used by the imported scorers are checked as well as those in a copied root.

This replay covers two single-file questions, not the frontend cross-file task. The separate [Canvas TV evidence](frontend-lab/native-repeat.md) records an initial failed citation and two later passing traces; reproducing those scores requires the pinned external Git objects. The historical sample does not establish a retrieval improvement or replace fallback source reads when evidence is incomplete.

Semble evaluates ranked results against annotated source locations, reports NDCG@10, and plots recovery at fixed token budgets. It times cold indexing separately from warm queries and reruns retrieval variants on the same questions. For Astrograph’s first ranked retriever, save ordered results and cumulative serialized-result tokens per query. Count distinct required evidence spans reached at 512, 2,048 and 8,192 tokens, retain misses in the denominator, and report warm query and cold indexing times separately. Use the same tokenizer, checkout and labels across lexical and hybrid runs. Native session token totals cannot reconstruct that curve. [Semble methodology](https://github.com/MinishLab/semble/blob/9e4271eeeffb2073b7177105444f28aee8f4c121/benchmarks/README.md) · [Semble ranking metrics](https://github.com/MinishLab/semble/blob/9e4271eeeffb2073b7177105444f28aee8f4c121/benchmarks/metrics.py)

The root-level `bench` symlink lets the frozen verifier on the preceding main revision replay this migration. All benchmark files and current commands use `benchmarks/`.

## Full-repository cross-file baseline

The [frozen prompt and labels](full-corpus.json) trace the parsed-file integrity
hash through an assignment in the parser and a branch in the hash module.
The adjacent content fingerprint is a distractor. An independent labeler
selected both spans before client execution. The scorer requires the three
answer facts in the requested format and exact source evidence for both hops.
This task shares the historical hash feature with the pilot. Treat it as a
development task when selecting future held-out features.

Each fresh trial receives the 693 tracked files at the pinned commit. The
exporter verifies every file's Git blob identity before launching the client.
The exported directory excludes Git history and the current labels. Trials
inspect source contents and do not execute the historical application.
A local checkout must contain the historical commit. Hosted verification
fetches the full history.

Run one native trial from the repository root. Both clients use the existing
pilot command, permissions, timeout and accounting. Copilot on the development
Mac uses the Node selection documented above.

```sh
python3 -B benchmarks/full_corpus.py codex 1
ASDF_NODEJS_VERSION=22.23.1 python3 -B benchmarks/full_corpus.py copilot 1
```

For a deterministic lexical comparison, these two searches return the required
source spans on the frozen tree. Their queries were selected with knowledge
of the implementation. They measure a targeted lookup with no discovery
or language-model overhead.

```sh
git grep -n -F 'integrityHash: hashString(' 2da87747f1414bc04daf7c1253197310564877ca -- '*.ts'
git grep -n -A1 -F 'case "integrity":' 2da87747f1414bc04daf7c1253197310564877ca -- '*.ts'
```

### Observations from six native sessions

Task and labels were frozen at 74b2f308. All six native sessions used the
exporter at 3e6eb366. The order was Codex/Copilot, Copilot/Codex, Codex/Copilot.
Each started with a fresh source snapshot. The two scripted searches above
returned 125 and 157 bytes respectively, including filenames and line numbers.

| Client | Grounded answers | Observed tool calls across attempts | Median session time (range) |
| --- | --- | --- | --- |
| Codex CLI 0.162.1 | 3/3 | 12 | 28.2 s (24.7–37.5) |
| Copilot CLI 1.0.114 | 2/3 | 15 | 28.8 s (17.9–30.1) |

All six returned the three correct facts. Copilot trial 2 omitted the closing
parenthesis of the parser assignment from its excerpt. Its failed response
remains in the [trial records](runs/full-corpus-integrity.json). Re-score
the records offline with the command below. The test also exercises a
partial answer, a duplicate citation and the adjacent fingerprint assignment.

```sh
python3 -B -m unittest discover -s tests -p test_full_corpus.py
```

Native usage is provider-specific, and portable transcript counts and monetary
costs are unknown. The clients used their default model selectors. Copilot
reported its model and the Codex recorder did not capture one. This measures
ordinary client tools on one historical feature. A comparison with Astrograph
and a held-out task family are still needed to estimate a retrieval benefit.

## Cross-package traversal in Frontend Lab

Two four-hop questions run against all 566 tracked files of a pinned public frontend monorepo. Canvas TV connects shared UI input to app navigation. Orbit connects a presentation command to an effect in an embedded demo. The fixture supports both direct Astrograph retrieval and fresh native-client answer trials. [Setup, scoring and baseline](frontend-lab/README.md)

## Replay fresh provider usage

Each `native_trial.py` invocation prints one version-1 attempt, including on timeout, missing client or a rejected answer. Capture separate trials to separate files and pass every attempt in the comparison to the offline command. The runner exits nonzero for failed trials. Keep the JSON it printed.

```sh
python3 -B benchmarks/native_trial.py codex tiny-unit-price 1 > /tmp/astrograph-trial-1.json
python3 -B benchmarks/fresh_native_replay.py /tmp/astrograph-trial-1.json
```

Replay checks the task, source, scorer and provider accounting. It groups by question, revision, command settings, observed client, launcher hash, model, host platform and timing boundary. Each group reports all supplied attempts and failures. The complete token rate requires a known normalized total for every attempt and at least one grounded success. A new group can form if a version probe or launcher is unavailable. The report cannot detect an attempt file omitted from the command.

The legacy `elapsed_seconds` retains probe and command time rounded to tenths of a second. Fresh records also expose `probe_and_command_seconds`, `version_probe_seconds` and `model_command_seconds`; all exclude source preparation, launcher hashing and offline scoring. The complete journey rate uses the higher-resolution probe-and-command observation. A version-probe failure has a null model-command interval. `launcher_sha256` identifies the resolved executable or launcher bytes read by the harness. External wrapper targets, configured model selection and provider-side settings can remain unknown.

For Codex CLI 0.162.1, the writer emits cumulative thread usage. The final complete snapshot supplies total input plus output. The writer retains the previous total across turns, so repeated final input and output totals do not prove a fresh usage update; both observations remain available but the complete total is unknown. Cache reads and reasoning output are subsets. An all-zero default, unsupported version, decreasing counter, invalid bucket, malformed stream or interrupted process also leaves complete consumption unknown. A normally exited process can still consume measurable tokens when its answer fails the frozen scorer. Fresh results retain known numerical counter fields and command-call outcomes. Raw event streams and stderr stay out of published records. Portable context counts and monetary cost remain unknown.

The [macOS capture evidence](runs/fresh-native-capture/README.md) includes a passing real Codex session and a failed synthetic subprocess for read-only replay.

For a fresh review of the actual fake-client subprocess matrix, the operator can export its seven sanitized rows to an existing scratch directory. This runs the existing test and its assertions, including a five-second timeout; it does not alter the pilot records. Use an empty private directory, since files with these names are overwritten:

```sh
mkdir -p target/replay-review/matrix
ASTROGRAPH_MATRIX_EXPORT=target/replay-review/matrix python3 -B -m unittest tests.test_native_trial.NativeTrialTests.test_real_clients_and_offline_replay
```

The following commands only read the saved rows and repository. They invoke the production replay, check the cumulative snapshots and partial group rate, and run counter edge cases entirely in memory, including repeated positive final snapshots that cannot establish final progress:

```sh
python3 -B benchmarks/fresh_native_replay.py target/replay-review/matrix/{passed,wrong,malformed,nonzero,timeout,bad-answer,missing}.json | python3 -B -c 'import json,sys; r=json.load(sys.stdin); a={x["trial"]:x for x in r["attempts"]}; assert [a[i]["process_status"] for i in (3,4,5,7)] == [0,17,"timeout","unavailable"]; assert a[3]["reason"] == "invalid event stream"; assert [(x["input_tokens"],x["output_tokens"]) for x in a[1]["usage_observations"]] == [(11,2),(20,4)]; assert a[1]["normalized_tokens"]["total"] == 24; g=next(g for g in r["groups"] if g["version"]); assert (g["attempts"],g["grounded_successes"],g["tokens_per_grounded_success"]) == (6,1,None); print("matrix replay: statuses, 24 tokens, partial rate null")'
python3 -B -m unittest tests.test_native_trial.NativeCounterTests
```

The missing executable has a separate identity group; the six-row group retains failed and partial attempts. For hosted evidence, the controller supplies the exact candidate-head `verify` job log as `target/replay-review/verify.log`. Inspect its checkout ref, gate result and named tests alongside the workflow; compare the ref to the candidate SHA supplied by the controller, not the runner setup commit:

```sh
git rev-parse HEAD
rg -n 'ref:|HEAD is now|engineering/gate.py|test_real_clients_and_offline_replay|test_cumulative_snapshots_and_invalid_counters|test_invalid_and_default_zero_counters_in_memory|Ran [0-9]+ tests|FAILED|OK' target/replay-review/verify.log
sed -n '1,35p' .github/workflows/engineering.yml
```

Use the provider blob and source inspection commands in the historical replay section above as well. A log without the exact candidate ref or named test results is insufficient evidence; a previous-head log cannot establish current CI. The matrix demonstrates retained synthetic usage and offline accounting, not live provider costs or retrieval savings. If provider content is absent, a bounded source read remains necessary to ground an answer.

### Private portable token replay

On macOS, capture a single frozen fixture with Codex CLI 0.162.1 and tiktoken 0.14.0. The Python process sets the upstream rollout-trace environment variable for this trial. A normal capture uses a temporary directory and removes it on exit. For offline replay choose a new directory under a personal private location outside the checkout. It will contain raw model requests, responses and source. Publish only the command's numeric summary. Remove the retained directory after review.

```sh
uv run --no-project --python 3.12 --with tiktoken==0.14.0 python -B benchmarks/visible_tokens.py capture tiny-unit-price 1
uv run --no-project --python 3.12 --with tiktoken==0.14.0 python -B benchmarks/visible_tokens.py capture tiny-unit-price 2 --retain "$HOME/astrograph-private-trial-2"
uv run --offline --no-project --python 3.12 --with tiktoken==0.14.0 python -B benchmarks/visible_tokens.py replay "$HOME/astrograph-private-trial-2"
```

Replay reads one root thread and validates ordered trace events and local inference payload references. The evidence digest covers ordered event lines and the SHA-256 digests of the referenced inference payload bytes. Each response tool call contributes the exact emitted argument string. Its later request-side result is linked by call ID. Each delivered text part is encoded separately, including repeated deliveries. Input messages and output answers are counted by role and transmitted text part. A model-tool round is one inference response containing one or more calls. Nested runtime outcomes help identify failed calls. Fallback intent needs the original task and sequence. Schema counts use each actual schema object rendered as sorted compact JSON with unescaped Unicode. They describe that portable serialization. The provider serializes and bills the request independently.

The summary omits raw text, tool names, trace IDs and paths. Complete model context and full transcript totals are unknown. Incremental requests can reference prior responses. Non-text outputs, hidden context and uncaptured schemas cannot be reconstructed. A partial or unsupported delivery has a null part count. The command reports usage for the scored native capture separately. Offline replay recomputes the portable portion. Historical raw artifacts and native CLI summaries require their own scoring and provider replay.

On pinned Zustand `0ea8be27`, an exact search failed and a subsequent read succeeded. Across three captured inference requests, the two model-tool rounds had argument counts 52 and 50; their delivered text parts measured [13, 34] and [13, 66] o200k_base tokens. Three namespace schemas measured [8149, 112, 1204] under the documented rendering. Two offline replays reproduced these counts. The provider reported 68,023 input tokens including 57,088 cached and 211 output. This trial motivates measuring schema exposure and the cost of fallback in controlled pairs. [Codex rollout trace format](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/rollout-trace/README.md)

Run the pinned-tokenizer regression from the repository root. The first command can fetch the Python package and o200k_base vocabulary. Run the second on a host with both caches populated. The standard-library PR gate runs the separate component and privacy tests. This optional test needs the tokenizer and asserts schema [14], argument [1, 1, 1] and delivered result [2, 1, null] counts.

```sh
uv run --no-project --python 3.12 --with tiktoken==0.14.0 python -B -m unittest discover -s tests -p check_pinned_visible_tokens.py -v
uv run --offline --no-project --python 3.12 --with tiktoken==0.14.0 python -B -m unittest discover -s tests -p check_pinned_visible_tokens.py -v
```

For the retained graded and failed-search examples, the [capture record and independent review procedure](runs/visible-token-replay/README.md) describe the private replay inputs and how to verify the published counts.

### Compare grounded outcomes before cost

The comparison command accepts a baseline and candidate in the original native-pilot raw JSON format. It rescans all twelve scheduled client/question/trial identities under the pinned Stage 0 labels and checks each citation against the original source. Keep both files with the report. A new condition can change responses, observed durations and provider usage. Supply the corresponding optional v1 report to verify its pins, per-attempt verdicts and derived groups against the raw evidence.

```sh
python3 -B benchmarks/compare_journeys.py --baseline benchmarks/runs/native-pilot.json --candidate path/to/candidate-native-pilot.json
```

A reviewer can exercise the complete decision command from a read-only checkout without an agent or private evidence. Run each separately to inspect its JSON and exit status.

| Command | Expected outcome |
| --- | --- |
| `python3 -B benchmarks/compare_journeys.py` | Exit 0. The same verified artifact has no lost pass. |
| `python3 -B benchmarks/compare_journeys.py --control cheaper-wrong-path` | Exit 1. The simulated Codex tiny candidate loses trial 1. Its three durations sum to 31.8 seconds for two passes, or 15.90 seconds per grounded success. The baseline needed 21.20. |
| `python3 -B benchmarks/compare_journeys.py --control swap-grades` | Exit 1. Copilot integrity trial 1 loses its pass and trial 2 gains one. The overall success count is unchanged. |
| `python3 -B benchmarks/compare_journeys.py --control omit-failure` | Exit 2. The Copilot failure is missing from the expected roster. |

The synthetic controls modify private in-memory copies and run the same scorer as external files. Reports retain each graded attempt, failed trial costs, jointly passing pairs and incomplete numerators. The quality gate covers exact source and grounded answers on these frozen tasks. Historical environment, price and portable counts are unavailable. Comparisons between distinct historical-format files can diagnose lost grounded answers. Host and model uncertainty prevent causal cost or speed claims. Published v1 summaries alone lack raw answers for citation verification.

The ordinary PR gate discovers the deterministic comparison tests. Controlled hosts run larger release pairs and measure variance. Consequential performance decisions additionally need repeated real-agent trials with matched settings, order, freshness and isolation evidence.

Quality is always required. Add `--require seconds` or `--require tokens` (repeatable) to require complete comparable costs in every scheduled group. A verified lost pass still exits 1. Otherwise a missing required group rate or an unverified cross-run comparison exits 2 and lists each gap. For example, requiring tokens on the frozen replay identifies the Copilot groups with unknown historical normalization.
