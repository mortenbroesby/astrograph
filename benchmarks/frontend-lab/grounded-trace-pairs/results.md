# Matched frontend investigation results

All 36 scheduled Codex sessions completed. None covered every required source
connection. Astrograph was available without a hint in nine sessions and was
called in zero. All nine directed sessions called Astrograph and then used
shell fallback. These observations favor retaining native search for this
workload while improving evidence selection and answer composition. [Prospective
freeze](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7294512740) ·
[Sealed blinded judgments](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7295059453).

## Grounded answers and all-attempt cost

| Arm | Grounded / scheduled | All provider tokens | Client seconds | Tokens or seconds per grounded answer |
| --- | ---: | ---: | ---: | --- |
| Native shell | 0/9 | 569,945 | 292.86 | Undefined |
| Astrograph available, no hint | 0/9 | 566,624 | 278.03 | Undefined |
| Astrograph directed | 0/9 | 875,987 | 350.48 | Undefined |
| Directed JCodeMunch comparator | 0/9 | 880,483 | 337.95 | Undefined |

Provider tokens were known for all 36 attempts and include input and output.
Cached input and reasoning are reported as subsets in the [machine results](results.json).
No pair jointly passed. The directed arms cost 53.7% and 54.5% more total tokens
than native shell respectively. The available arm used shell exclusively.
The elapsed timings include the fresh Codex client and its tool calls.
JCodeMunch also spent 27.32 seconds on its nine isolated indexes, separately
observed. One-minute host load ranged from 1.29 to 4.93 for the primary arms
and from 1.41 to 93.62 for the comparator. These observations give limited
evidence for a stable time difference. Whole-model context, pricing, provider
queue time, peak memory, warm query latency and edit-to-visible latency were
unmeasured.

| Arm | Correct facts | Complete source spans | Valid citations | Format passes | Inferences | Tool calls reported failed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native shell | 77/129 | 61/129 | 174/185 | 3/9 | 48 | 4 |
| Astrograph available | 72/129 | 56/129 | 168/178 | 3/9 | 48 | 3 |
| Astrograph directed | 75/129 | 59/129 | 160/172 | 3/9 | 88 | 7 |
| JCodeMunch comparator | 79/129 | 63/129 | 170/178 | 4/9 | 76 | 9 |

Native and available each selected shell first in 9/9 sessions and made 39
shell calls. Both directed arms selected the discovery broker first in 9/9.
The Astrograph-directed arm made 23 searches and 47 subsequent shell calls.
JCodeMunch made 15 calls and used the shell 41 times. Its indexes covered
437 files per original source export and 438 per retargeted export, with
3,936 indexed-file entries independently matched to source. Its declared
package digest excludes runtime dependencies.

## What blocked complete answers

- All 12 Canvas TV answers stated seven of nine required facts. They omitted
  the two explicit connections from the adapter imports and the mapping
  function's dictionary read. The distinctive source lines for both
  connections were present in delivered tool text in all 12 sessions. These
  misses occurred during answer composition. Their causes remain unknown.
- All 12 answers per Birthday House version gave the correct target. Exact
  citations completed target support in 1/12 original and 4/12 retargeted
  answers. All 24 omitted the four steps wiring the round's action through
  the component hierarchy. In both versions the complete behavior can
  be stated with the prospectively frozen source spans.
- Twenty-three answers exceeded the eight-line citation limit, including 22
  Birthday House answers. No answer cited a nonrelative path. The factual
  misses remain even if the citation length restriction is ignored.

Complete reference answers using the exact frozen labels pass for all three
tasks in the replay. Removing a required connecting citation fails each
control. Swapping the retargeted active destination citations to the original
same-name module also fails. These generated controls are excluded from all
live counts and costs.

## Scope and reproducibility

The 27 primary sessions repeat native, available and directed conditions on
Canvas TV and both Birthday House variants. The three Latin-square positions
are balanced per task. The nine JCodeMunch sessions are a separate cohort.
Each uses a fresh source export, client and cache, the same provider model,
low reasoning and a 100-second client deadline. The retargeted version was
present before its sessions. Consecutive trials on the same features have
limited independence.

Separate reviewers graded opaque answers without their arm, order or cost.
One display copy masked a source-tool name. The original answer, original
digest, claim order and citations were retained. Exact source coverage was
computed separately and bound to the pinned exports. The frozen tokenizer
reported an unsupported call for the broker in 18 slots. The supplemental
replay matched all 20 exact discovery calls to a unique delivery, checked their
scopes separately and retained the frozen omissions and original verdicts.
Both analyses produced zero fully grounded answers. [Replay checkpoint](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7294715945).

Run from the repository root with the private reviewed bundle and pinned
release. The command writes the full replay inside the bundle. The public
machine results contain no answer text, trace payloads or blind mapping.

```sh
python3 -B benchmarks/frontend-lab/grounded-trace-pairs/audit_live.py "$BUNDLE" "$BINARY"
uv run --offline --no-project --python 3.12 --with tiktoken==0.14.0 python -B \
  benchmarks/frontend-lab/grounded-trace-pairs/replay_live.py \
  "$BUNDLE" "$BINARY" "$BUNDLE/judgments.json" "$BUNDLE/recheck.json"
```

The measured blocker is completing and citing connections, alongside zero
unprompted selection. Keep the traversal experiment private and preserve ordinary tool choice. The next comparison needs a narrower
pass-capable task or a citation-ready treatment that closes a known missing
connection at the same required quality. A reversal requires independently
grounded successes in both arms, natural Astrograph use, and lower cost over
all attempts. Retain the full-chain and wrong-sibling controls.
