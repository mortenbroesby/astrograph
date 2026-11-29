# Native capture on macOS

The input is the single-file public `tiny-unit-price` question from the frozen Stage 0 suite. Each invocation starts a fresh ephemeral, read-only Codex process.

## Original runner

[before.json](before.json) is the sanitized output of `python3 -B benchmarks/native_trial.py codex tiny-unit-price 1` from an export of Astrograph at `66983bf09f1a2241f39e74837c6918a9679779ad`. On Intel macOS, Codex CLI 0.162.1 passed the citation rubric. Its version probe and model command together took 24.3 seconds. The final usage event reported 68,082 input tokens and 119 output tokens, including 57,216 cached input tokens. The original runner did not record separate timing boundaries. Raw events were temporary.

During development, an invocation from the sandboxed implementation session exited 1 after 0.596 seconds. Its implementation receipt records no answer or usage observation. The cause is unknown. That session and the host run have different launch environments. Neither trial measures the effect of capture on agent speed.

## Updated runner

[after.json](after.json) records trial 2 on the same public input, using a frozen copy of the updated runner with SHA-256 `c5cdd2912e71f94d80a015c5e89312c7a03cfe94c316e3ff1da2371b89e8ec33`. The model command took 26.523 seconds on macOS 13.7.8 x86_64. The existing probe-plus-command boundary rounded to 26.7 seconds. The client made two observed shell calls and returned a passing citation. The final provider event reported 68,082 input and 119 output tokens. Of the input, 65,792 tokens were cached. The hosted model identity, portable transcript total and monetary price are unknown.

Run `python3 -B benchmarks/fresh_native_replay.py benchmarks/runs/fresh-native-capture/after.json` from the repository root to recheck the source identity and verdict. This single fixed-order pair demonstrates capture and replay. Its variation in cache use and elapsed time does not establish a retrieval performance change.

[synthetic-nonzero.json](synthetic-nonzero.json) exercises the same process boundary using a fake client. It emitted cumulative snapshots of 11 input and 2 output tokens, then 20 input and 4 output tokens, and exited with status 17. Replay that file with the same command to inspect the failed verdict, retained observations, zero successes and undefined complete cost. Its distinct launcher digest keeps it separate from the real client in a combined report.

[final.json](final.json) is trial 4 on the corrected runner, SHA-256 `afd6e4127f77b2b7649752fcd14de41a1b756052ce21bb8c1b799dbca8c97c9b`. The citation passed. The model command took 20.008 seconds, with 68,088 input and 119 output tokens. The final event reported 57,216 cached input tokens. The correction treats a repeated final positive counter snapshot as ambiguous because the pinned CLI carries the previous observation forward when a new usage notification is missing.
