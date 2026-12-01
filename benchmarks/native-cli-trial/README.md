# Shell, CLI and MCP retrieval preflight

This trial asks which module supplies Birthday House's projector distance
calculation, which dial settings make the distance zero, and how the release
handler uses it. The original and retargeted checkouts use the same question.
The edited checkout retains the original definition as a wrong-source control.

The three required facts and their source ranges come from the earlier
independently reviewed [projector labels](../frontend-lab/grounded-trace-pairs/prospective-labels.json).
[Freeze commit 2333cb12](https://github.com/mortenbroesby/astrograph/commit/2333cb12761cd30bda326fcf6471d852d0ac4d36)
pins the question, selected labels, published binary, Codex client, model
catalogue and six-slot roster before dispatch. The qualification gate requires a
fully cited answer from shell, CLI and MCP on both versions. If an arm fails,
preserve the gap and stop before the cost comparison.

## Published release and scripted parity

Use the macOS universal archive and SHA256SUMS from the
[Astrograph 2.1.0 release](https://github.com/mortenbroesby/astrograph/releases/tag/v2.1.0).
The extracted binary's SHA-256 is `45936b492ce596a2943ac2bce5c9c24505d93548d6d755d51c3d662668350281`.
The [pinned fixture and edit](../../openspec/changes/trace-frontend-behavior/projector-trace-labels.md)
identify the original source revision and both import targets. The preflight
verifies the full source inventory before making each isolated checkout copy.

[Scripted observations](observations.json) cover search, occurrences and
follow-import on both checkouts. CLI and MCP agree on ordered results, checkout
identity, exact UTF-8/CRLF bytes, and ambiguous or missing bindings. Each
adapter's serialized budget is checked at the full size, one byte below the
full size, and the 320-byte minimum. The released
[tool inventory](live-tools.json) occupies 2,645 bytes in compact JSON.

The CLI rejects `--include` with exit 2 and empty stdout. MCP
`search_code` in occurrence mode rejects a request containing both `path` and
`include` with JSON-RPC `-32602`. Removing `include` restores the three
expected occurrences in the same MCP process, including the release handler.
Follow-import reaches `game.ts` on the original and `projector-game.ts`
after the edit.

From the Astrograph root, set `BINARY` to the verified release and `FIXTURE`
to the prepared source parent. Give the probe a fresh private output path.

```sh
TRIAL=benchmarks/native-cli-trial
python3 -B "$TRIAL/probe.py" "$BINARY" "$PRIVATE/boundaries" --original "$FIXTURE/original" --edited "$FIXTURE/edited"
python3 -B -m unittest discover -s "$TRIAL" -p test_trial.py -v
python3 -B rust/tests/native_cli.py "$BINARY"
```

The focused tests reject a wrong-sibling citation, incomplete or out-of-scope
ranges, and shifted multibyte offsets. The scripted probe disables application
caching. Its process timings include startup and are diagnostic only.

## Setup controls and client dispatch

[Three setup launches](setup-attempts.json) exited before inference when the
nested Codex client could not initialize its app server. Those attempts used
the draft inputs and produced no model events. A separate synthetic control
found that the previous macOS profile allowed direct shell reads under
`/private/tmp` but blocked the released CLI's checkout canonicalization. With
source staged under `/private/var/tmp`, a fresh Codex session retrieved the
exact synthetic source using the released CLI. Direct sandbox checks confirmed
that sibling source exports and separate off-checkout files were denied.

The frozen dispatch keeps private receipts, profiles and labels outside every
trial checkout. Each slot has a new conversation and checkout copy. The CLI
and MCP arms direct the agent to their assigned interface and allow shell
fallback. The shell arm uses ordinary shell reads. This design measures
directed availability and tool use. An optional routing skill is a separate
treatment and is absent from the preflight.

The controller runs `preflight.py prepare` with a fresh private directory and
the pinned catalogue, release and fixture. `preflight.py dispatch` runs each
frozen slot once. `audit.py` projects event, source, permission and provider
records from the private receipts. Semantic grading is independent of route
and token evidence.

## Observed qualification

All six scheduled Codex sessions completed. Each treatment used its assigned
interface. Both CLI sessions ran two successful retrieval commands, one CLI help
command, and one native source read. Both MCP sessions discovered the registered tool and made two MCP
calls, with three and two native shell calls respectively. The audit verified
the full source export, shell scope, model request, and advertised and called
tool inventories for every slot. The developer wrapper matched between the two
versions within each treatment after normalizing temporary paths.

| Treatment | Completed | Semantically grounded | Full frozen coverage |
| --- | ---: | ---: | ---: |
| Shell | 2/2 | 2/2 | 0/2 |
| Released CLI | 2/2 | 2/2 | 0/2 |
| Released MCP | 2/2 | 2/2 | 0/2 |

An independent blind reader verified each fact against the pinned source.
Every actual answer supported all three facts and cited the active module.
Every answer cited `inspection.tsx:307–314` for the release behavior. That range
contains the wick guard and the distance check, miss flag, and action. The
frozen requirement was `305–311`. Lines 305–306 contain the opening button tag
and styling class. A blinded wrong-sibling control retained the correct
horizontal-2 claim on the edited tree while citing the inactive definition
that sets horizontal 1. The reader rejected its source support.

[Results and blind verdicts](results.json) retain the strict and semantic
outcomes separately. The strict gate did not pass, so the repeated cost study
stopped. Raw elapsed time and provider counters are included for the six
preflight attempts. They do not establish matched cost, warm-cache
performance, optional skill overhead, or unprompted adoption. A prospective
follow-up can freeze the actual behavior-bearing lines and verify the
wrong-sibling control before scheduling a new comparison.

## Audit corrections and the stop decision

The revised launcher pins the absolute Codex executable and rechecks both
executable hashes before each dispatch. It only accepts unstaged fixture roots
under an explicit deny rule. These changes apply to future runs. The six
retained slots used the launcher in the published freeze. Their actual
unstaged inputs were beneath `/private/tmp`, and the retained release copies
and installed client still match their recorded hashes.

The audit checks for a restricted filesystem and accepts only the exact
bundled shell helper and each slot's arg0 helper. It attributes Astrograph
calls from the parsed executable and treats help separately from retrieval.
The focused tests reject broader permissions, path lookalikes, changed
executables, root-readable fixtures, and commands that merely mention the
binary. The revised audit replays all six original receipts.

The [read-only replay](replay_check.py) checks the original roster, source
exports, audit records, and full-range citation results against the
[recorded stop decision](stop-record.json). It also applies both permission
negative controls to every recorded configuration. The preflight comparison
retains all six strict and semantic verdicts, route use, elapsed time, and
provider counters. The stop gate leaves repeated cost, cold/warm application
cache comparisons, and optional skill exposure inactive.
