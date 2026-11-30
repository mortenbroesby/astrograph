# Compact discovery shortlist experiment

The experiment asks whether Astrograph can replace a broad lexical result with a small list of candidate locations and one verified read per distinct query. It uses the two frozen Frontend Lab behavior questions and their existing per-hop search terms. The probe reads the same MCP-ranked passages in both arms. One shortlist gives a path and line range per candidate. The other also gives the first literal-match line, capped at 96 characters. A benchmark-local handle selects a passage for rereading. Reads verify the file digest, and the post-edit control checks that an old handle returns stale.

**Decision.** Defer making one-read shortlist discovery the default. The compact text lowers the payload cost of evidence already found. At both limits, Canvas TV still lacks two required passages. Orbit needs two different passages for the same query to recover all four hops.

| Frozen task, 5 hits | Direct evidence coverage | Pick first hit | Best with one read per query | Direct JSON tokens | Shortlist with match lines plus correct reads |
| --- | ---: | ---: | ---: | ---: | ---: |
| Canvas TV | 2/4 | 1/4 | 2/4 | 2,137 | 742 for the same 2 hops |
| Orbit | 4/4 | 2/4 | 3/4 | 2,095 | 1,060 for all 4 hops |

Orbit uses four reads across three distinct queries in the last column. Its two hits for `lab:walkthrough-command` are at ranks 1 and 3. Raising the cap to ten preserved the coverage columns and increased the payloads. At five hits, the shipped auto encoding returned the same token counts as JSON. The [full results](results.json) retain the locations-only variant and auto encoding at both limits.

A useful follow-up would test small, labeled context around the selected match and targeted follow-ups for missed hops, while allowing multiple verified reads when one query covers different roles. Evaluate that after the paired Codex baseline to learn how much the agent can save on complete, correctly cited answers.

## Reproduce

Run from the Astrograph root with the archived experiment revision, release Rust toolchain, and a local Frontend Lab Git object store containing fixture commit `1f7ac856af8054cdc1fedd9a9d54637fb2415771`.

```sh
cargo build --locked --release
uv run --no-project --with tiktoken==0.14.0 python -B benchmarks/compact-shortlist/probe.py \
  target/release/astrograph /path/to/frontend-lab > /tmp/astrograph-shortlist.json
python3 -B benchmarks/compact-shortlist/summarize.py /tmp/astrograph-shortlist.json
```

The measured engine is main at `12a92b6b0cf3200ec2e347b8e45d51f1907086b0`. The branch adds benchmark files only. The probe verifies the archived Git tree and every delivered lexical excerpt against its UTF-8 bytes and line range. Each distinct query uses the same ranking inputs and an 8,192-byte cap on the actual MCP search response. The two search limits are five and ten. Oracle selection uses the frozen required paths and spans only after retrieval to show an upper bound on recoverable evidence.

The token columns count each text item with `o200k_base`. The direct baseline uses actual MCP text. The shortlist and read use simulated tool text, including any search notices. Each distinct query is charged once. Oracle read costs charge each distinct supporting passage once, including multiple reads when one query supports multiple hops. The probe does not run a model. Tool definitions, call arguments, model turns, retries, and final answer tokens are outside this measurement.
