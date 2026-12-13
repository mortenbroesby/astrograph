# Workspace repair offer preflight

This preflight qualifies four unscored Codex launches on the same retargeted workspace. Every arm receives the frozen ordinary repair prompt and uses the same anonymous, disposable checkout paths and matched Node and ripgrep. The credential-free loopback sends one fixed tool probe and terminates the next request. Replay compares both complete wire requests with the native trace, checks each executed call and returned value against its delivery, and verifies the effective permissions and exact source evidence.

| Arm | Tool host offer | Immediate lookup after the edit | Lookup after Node |
| --- | --- | --- | --- |
| Shell | 7 shared tools | Current | Current |
| Astrograph MCP | 7 shared + 11 Astrograph tools | Current | Current |
| Astrograph CLI | 7 shared tools, with the pinned CLI reached through shell execution | Current | Current |
| Prepared jCodeMunch core | 7 shared + 19 jCodeMunch tools | Stale | Stale |

The first normalized request matched across the four arms. It carried the native Code Mode tool schemas in the developer `additional_tools` frame. The separate `ALL_TOOLS` probe checked each arm's descriptions and declarations. The six-tool jCodeMunch menu was recorded as a failed infrastructure diagnostic because its indexed `order(list_repos)` call still required approval. The valid prepared arm used the full core surface, an isolated local index, and the scoped `watchfiles` 1.3.0 watcher. The recorded index preparation and cache size changes are arm costs. The stale results record the two observed checkpoints. No refresh completion time was observed for that arm. [Sanitized validating result](evidence/result.json)

Astra completed the independent reference review at `2026-12-13T17:41:14Z` with review SHA-256 `0c13b7058decc9fc2faf18aba5c666dc86659e22177ef7551501566f2d4e8fcb`. Validation used a fresh session and fresh request IDs in each arm. The freeze binds the exact binary and catalog digests, including the native Code Mode host, the comparator package RECORD and isolated watcher artifacts. [Reviewed freeze](evidence/freeze.json)

## Replay the retained evidence

From the repository root, use the private validation and wrong-arm bundles under `target/replay-review/`, plus the private catalog from the capture host. The catalog can be supplied from another file with identical bytes. The two commands launch no client, need no temporary storage and create no reservations.

```sh
suite=benchmarks/workspace-repair/agent-offers
catalog=target/arm-check/models.json
freeze="$suite/evidence/freeze.json"
freeze_sha=5781c62fdf5660841ea3c185088b18f5c44175e64278fbb21e27032127b08606
validation_sha=eb6ccf95c4fdce096590de840c73f351af07c01849d9082c41af18ed283b46de

python3 -B "$suite/preflight.py" replay \
  --catalog "$catalog" --evidence-dir target/replay-review/workspace-agent-offers \
  --freeze "$freeze" --freeze-sha256 "$freeze_sha" --evidence-sha256 "$validation_sha" \
  | cmp "$suite/evidence/result.json" -

python3 -B "$suite/preflight.py" replay \
  --catalog "$catalog" --evidence-dir target/replay-review/workspace-agent-offers-wrong-arm \
  --freeze "$freeze" --freeze-sha256 "$freeze_sha" --evidence-sha256 "$validation_sha"
```

The positive replay matches the retained result byte for byte. The wrong-arm command exits with status 1 and reports `wrong arm receipt` when a shell capture is supplied for the Astrograph MCP arm. The portable regressions run with `python3 -B -m unittest tests.test_workspace_agent_offers tests.test_complete_request_preflight`.

## Capture fresh evidence on macOS

Use the pinned stock client, real Terra catalog, Astrograph executable, Node and ripgrep executables, and private watcher dependency directory. Choose unused matching names under `/private/tmp` and `/private/var/tmp` beginning with `workspace-probe-`. Reuse those two names for the independently reviewed reference and the later validating capture. Each capture owns and removes its exclusive disposable stages, and writes its private raw evidence into an unused output directory.

```sh
python3 -B "$suite/preflight.py" capture \
  --scratch /private/tmp/workspace-probe-REPLACE \
  --workspace-prefix /private/var/tmp/workspace-probe-REPLACE \
  --output target/replay-review/NEW-REFERENCE \
  --client "$client" --catalog "$catalog" --astrograph "$astrograph" \
  --node "$node" --rg "$rg" --watchfiles "$watchfiles"

python3 -B "$suite/preflight.py" review \
  --catalog "$catalog" --evidence-dir target/replay-review/NEW-REFERENCE

python3 -B "$suite/preflight.py" freeze \
  --catalog "$catalog" --evidence-dir target/replay-review/NEW-REFERENCE \
  --review-sha256 "$reviewed_reference_sha" --reviewer "$reviewer" \
  --review-receipt "$review_receipt" --output target/replay-review/NEW-FREEZE.json
```

After independent review, capture once more with the same paths and a fresh output directory. Review the validating bundle to obtain its digest, then run `replay` with that digest and the reviewed freeze. Keep the raw requests, catalog, native traces and sandbox observations private. Matched scoring requires its own reviewed study plan.

## Provider-envelope diagnostic

The original workspace repair pilot stopped at its first live shell request. The historical verifier still reproduces that rejection. The new comparison checks the retained provider attribution, exact assigned workspace, and six message annotations before comparing the remaining request field for field. [Original stop](../pilot/result.json)

In the four fresh credential-free offers, the custom provider display name was OpenAI and WebSocket negotiation was enabled. Each attempted upgrade received HTTP 400. Each native first request matched its terminal fallback POST, included the assigned workspace and six valid annotations, and matched the remaining frozen envelope. None included MCP attribution. Only the original live shell receipt establishes a provider attribution value. The three other live treatments and parity for any fresh scored roster remain unverified.

```sh
suite=benchmarks/workspace-repair/agent-offers
evidence=target/replay-review/workspace-provider-envelope
negative=target/replay-review/workspace-provider-envelope-negative

python3 -B "$suite/provider.py" replay --evidence-dir "$evidence"

# Prepare the negative once, then use the same read-only replay on it.
python3 -B "$suite/provider.py" challenge --evidence-dir "$negative"
python3 -B "$suite/provider.py" replay --evidence-dir "$negative"
```

The negative replay exits 1 with `workspace`. It authenticates the same retained request and supplies a different checkout with identical revision and source digests as the expectation. Any rejected receipt in the four-arm bundle also produces a nonzero exit. Live scoring remains blocked even when all local receipts verify.

An operator can populate a new private bundle with `python3 -B "$suite/provider.py" capture --evidence-dir "$evidence"`. This requires the retained #699 plan and pinned local inputs on the capture host. It refuses to overwrite an existing bundle, stages and cleans a separate credential-free client home per arm, and confines the model endpoint to the assigned loopback port using the reviewed #695 launch. The existing MCP adapter OS restrictions remain active. This endpoint check does not establish whole-client OS network isolation. Every diagnostic response terminates without model output, and no new scoring reservations are created.
