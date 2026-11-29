# Canvas TV native repeat

The controller operator ran the following commands sequentially after claiming the contract at Astrograph revision `0e5446f2bff4b8155699319b28888069494770ff`. Each invocation started a fresh Codex session and wrote its sanitized JSON result to the linked record.

```sh
python3 -B benchmarks/full_corpus.py codex 2 --fixture canvas-tv-remote --repo /Users/macbook/personal/frontend-chapter-day-standalone
python3 -B benchmarks/full_corpus.py codex 3 --fixture canvas-tv-remote --repo /Users/macbook/personal/frontend-chapter-day-standalone
```

The corpus commit is `1f7ac856af8054cdc1fedd9a9d54637fb2415771`, tree `48cf57078af22a87803f92059ccc4e4478211380`. To reproduce, pass any local Git object store containing that commit. The runner exports and verifies the complete tree and starts Codex with `exec --ignore-user-config --ephemeral --skip-git-repo-check -s read-only --json`; its client timeout is 100 seconds.

| Record | Client | Elapsed | Process | Scorer | Input / cached input | Output |
| --- | --- | ---: | --- | --- | ---: | ---: |
| [Repeat 2](codex-repeat-2.json) | codex-cli 0.162.1 | 46.1 s | 0 | passed | 139,587 / 120,832 | 665 |
| [Repeat 3](codex-repeat-3.json) | codex-cli 0.162.1 | 53.7 s | 0 | passed | 221,621 / 202,368 | 913 |

Both records report zero cache-write and reasoning-output tokens. Model and portable transcript token counts are unavailable. The records contain sanitized answers and tool-call summaries, not raw transcripts; the runner's temporary directory is removed after each run. Both scheduled repeats finished on their first invocation.

Re-scoring both saved responses using `benchmarks.full_corpus.score` against the pinned Git objects passed. A separate comparison of each excerpt to the inclusive source lines also passed:

| Path | Repeat 2 lines | Repeat 3 lines |
| --- | --- | --- |
| `shared/ui/src/direction-pad.tsx` | 38–45 | 38–45 |
| `demos/canvas-tv/remote-pad.tsx` | 12–15 | 12–17 |
| `gallery/demo-kit/focus.ts` | 2–4 | 2–9 |
| `demos/canvas-tv/navigation.ts` | 36–41 | 36–41 |

The [original native smoke](native-smoke.json) returned the same four answer values but failed citation scoring. It cited five excerpts for four required hops, including two for the key mapping, and its shared-button excerpt spanned ten lines, exceeding the eight-line limit. All five smoke excerpts match their stated source lines. The scorer rejects the citation count first. These small native samples do not establish a comparative retrieval benefit.
