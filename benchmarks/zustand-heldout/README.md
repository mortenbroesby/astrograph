# Does Codex use Astrograph to explain a React selector?

This #174 pilot holds out one hook from an unrelated TypeScript/React repository. A reviewer inspected the pinned source and supplied the question, four required facts, acceptable combined citation, abstention criteria and a wrong-source control before any client ran. The answer key was outside the client checkout. [Frozen labels](oracle.json) · [MIT licence at the pinned revision](https://github.com/pmndrs/zustand/blob/0ea8be27db13019819fc1c0492e5b672dd7b6f4b/LICENSE)

## Reproduce the pair

1. Check out Astrograph at `ff65debf4343e55f580e434b36eb210aacc93032`. Build with Rust 1.90.0 and `cargo build --locked --release`. Set `TRIAL_ROOT` to an empty scratch directory and place the executable at `$TRIAL_ROOT/target/release/astrograph`.
2. Clone [Zustand](https://github.com/pmndrs/zustand) and archive commit `0ea8be27db13019819fc1c0492e5b672dd7b6f4b` into `$TRIAL_ROOT/corpus`. The trial checked all 137 archived files against their Git blob IDs.
3. From the corpus directory run the native command followed by the available command in [the run records](runs.json). Use Codex CLI 0.162.1. Create the output directories first, substitute the absolute scratch path in each argument, and pass the argument vector directly to the process. Each scored session is ephemeral and read-only. Both use medium reasoning and the CLI default model. Only the available condition registers the checkout-scoped server and requires it to start.
4. Compare answers and cited code against the frozen labels. Count completed native shell and MCP calls from the JSON event stream. Inspect shell commands for out-of-corpus access. Record native usage, including cached input as a subset of input. Measure wall time from client launch to exit. Raw traces stay local.

The first native launch failed before retrieval because the account rejected the requested model. The next used the default model and read a host instruction file. Both attempts are retained as excluded. For both scored sessions the original question carries the same explicit local-source restriction used in the earlier Nemlig pilot. The resolved default model identifier was unavailable.

## Results

| Condition | Correct facts | Facts with full labeled lines cited | Astrograph calls | Shell calls | Native input (cached) | Output | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native tools | 4/4 | 1/4 | 0 | 2 | 41,555 (37,760) | 538 | 26.20 s |
| Astrograph available | 4/4 | 1/4 | 0 | 4 | 40,129 (32,512) | 509 | 24.13 s |

The independent grader received anonymized answers, the oracle and the corpus. Both answers correctly described the ref, selector invocation and both return branches. Both cited the ref initializer directly. Their other anchors point to the start of the wrapper or conditional or to the assignment in its false arm. Reading adjacent lines confirms the claims, but three facts omit part of their labeled evidence. The comparator-only negative control supported zero hook facts. Neither answer contradicted the source.

Each session ran one repository search. The native session then bundled four file reads into one shell command. The available session made three separate read calls. Neither attempted MCP. A separate stdio inventory check returned `search_code` and `read_selected`. The release binary SHA-256 was `e700ea0d1b3a24f003ece264a9efa7754322fd82694476e100580c691fadf233` on x86_64 macOS 13.7.8.

This one fixed-order pair extends the adoption observation to Zustand. The cache counts differed and neither answer used Astrograph, so the observed token and time differences cannot establish retrieval savings. Portable transcript tokens, peak memory and index size were unmeasured. Repeated, order-balanced trials and comparators remain open under #174. The ordinary question named the hook, making direct shell search an easy path. A paired question starting from behavior would test discovery under different conditions. [Separate frontend refactor trial](../nemlig-refactor/image-refactor/README.md)
