# Stage 0 citation replay

This local benchmark asks two literal questions whose answers can be checked directly against pinned source. It supplies a small end-to-end test of citation scoring and native client evidence collection before a Rust retriever exists.

| Corpus and question | Independent source label |
| --- | --- |
| Tiny TypeScript fixture, unit multiplier | The return statement on line 3 of price.ts multiplies by 3. A preceding comment contains a four-byte UTF-8 character. |
| Original Astrograph, integrity digest selection | Lines 27–28 of src/hash.ts associate the integrity case with sha256. The upstream Git blob is 040b959b776edfdb9aecc99ef714706af1787856 at commit 2da87747f1414bc04daf7c1253197310564877ca. |

The [manifest](questions.json) pins SHA-256 for both inputs. The original source file is vendored so a shallow checkout can run the scorer offline. The pilot exposes only the single relevant file in each workspace. Whole-repository discovery, independent held-out questions and post-edit trials belong to subsequent Stage 0 work. [Original source](https://github.com/mortenbroesby/astrograph/blob/2da87747f1414bc04daf7c1253197310564877ca/src/hash.ts)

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

Each trial reports elapsed seconds, tool calls, native usage if available and a separately scored citation. A portable tokenizer is not yet pinned. Its count is null. Native counters are provider-specific and include client overhead. Elapsed times include startup and provider latency. The first pilot timed the model command only. The replay command's elapsed time also includes its CLI version probe.

The [benchmark protocol](../specs/implementation/benchmarks.md) defines the larger evaluation, including full corpus coverage, controlled retrieval variants and a shared tokenizer.
## Pilot observations

[Sanitized native records](runs/native-pilot.json) contain three fresh sessions for each client on each pinned question. Codex CLI 0.162.1 passed 6/6 with 12 shell calls total and median elapsed time of 19.35 seconds. Copilot CLI 1.0.114 passed 4/6 with 15 tool calls total and median elapsed time of 22.35 seconds. All twelve returned the expected literal answer. Two Copilot answers quoted the correct switch arm and placed it at lines 29–30 or 28–29. The actual range is 27–28. Both failures remain in the report.

Copilot reported gpt-6-luna. The captured Codex events omit a model identifier. Both supplied native usage. Portable token counts and a monetary cost comparison remain unverified. Initial Copilot launches encountered an unresolved asdf shim and the CLI rejected a 3-credit cap before inference. Resolving the shim and using its supported 30-credit minimum enabled the recorded sample. This two-question pilot establishes that the scorer detects a real false citation. It supplies no estimate of Astrograph's benefit.

## Compare quality and cost on the same questions

Run `python3 benchmarks/report.py` to rescore the saved citations and report each client/question pair. The cost per grounded answer includes observed calls from failed trials. A group with zero grounded answers has an undefined cost per success. Session time includes the client and provider. The two-question pilot cannot measure warm retrieval latency or establish a ranking advantage.

Semble evaluates ranked results against annotated source locations, reports NDCG@10, and plots recovery at fixed token budgets. It times cold indexing separately from warm queries and reruns retrieval variants on the same questions. For Astrograph’s first ranked retriever, save ordered results and cumulative serialized-result tokens per query. Count distinct required evidence spans reached at 512, 2,048 and 8,192 tokens, retain misses in the denominator, and report warm query and cold indexing times separately. Use the same tokenizer, checkout and labels across lexical and hybrid runs. Native session token totals cannot reconstruct that curve. [Semble methodology](https://github.com/MinishLab/semble/blob/9e4271eeeffb2073b7177105444f28aee8f4c121/benchmarks/README.md) · [Semble ranking metrics](https://github.com/MinishLab/semble/blob/9e4271eeeffb2073b7177105444f28aee8f4c121/benchmarks/metrics.py)

The root-level `bench` symlink lets the frozen verifier on the preceding main revision replay this migration. All benchmark files and current commands use `benchmarks/`.
