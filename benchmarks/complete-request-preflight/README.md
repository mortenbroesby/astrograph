# Complete benchmark request preflight

The preflight checks a fresh stock Codex CLI request and the effective launch conditions before exercising a disposable reservation gate. The fixture uses the ordinary, unprompted shell treatment from the matched benchmark profile. Its question asks where a value is defined in one synthetic TypeScript file. A distinct sibling file and an attempted write exercise the sandbox.

The host observation uses macOS, Codex CLI 0.162.1, and the pinned client executable. The client starts with an empty disposable home and no inherited credentials or proxy settings. Its model endpoint is an in-process server bound to `127.0.0.1` that accepts the first Responses request, returns HTTP 400, and never forwards or generates a response. The client trace must link the exact request payload to that failed transport call, with zero completed inference calls or tool calls.

The profile configures a 500,000-token context window. The captured turn resolved to 258,400 with fallback model metadata. Both configured and observed budgets, and the fallback status, are part of the freeze. This proves the request boundary of the no-inference arm. A future scoring adapter must independently demonstrate equivalent effective runtime and isolation at its reservation boundary.

## Capture and freeze

Run from the repository root. Choose a new fixture path directly under `/private/tmp` and use the same path for reference and validation. The path, client, source revision and bytes, and exact effective request are part of the evidence.

```sh
preflight=benchmarks/complete-request-preflight/preflight.py
fixture=/private/tmp/astrograph-request-REPLACE-WITH-UNIQUE-SUFFIX
client=$(command -v codex)

python3 -B "$preflight" stage "$fixture"
python3 -B "$preflight" reference "$fixture" --client "$client"
```

Give an independent reviewer access to inspect the private request and trace under `$fixture/reference/`. They verify the question, every instruction and tool schema, the effective model and context, budget settings, and permission observations. The reviewer supplies the reviewed observation digest and a review reference before validation. Keep the raw request, trace, and client home under the private fixture directory.

```sh
python3 -B "$preflight" freeze "$fixture/reference/observation.json" \
  --reference-sha256 "$reviewed_reference_digest" \
  --reviewer "$reviewer" --review-receipt "$review_reference" \
  --output "$fixture/freeze.json"
```

Pin the resulting freeze digest independently of the validation capture. The CLI checks that digest before launching and checks the embedded reference digest before use. The operator supplies the review provenance and trusted digest.

## Verify and replay

```sh
python3 -B "$preflight" validate "$fixture" --client "$client" \
  --freeze "$fixture/freeze.json" --freeze-sha256 "$reviewed_freeze_digest"
python3 -B "$preflight" validate "$fixture" --client "$client" --ambient-control \
  --freeze "$fixture/freeze.json" --freeze-sha256 "$reviewed_freeze_digest"
```

The clean validation compares the fresh request and effective launch against the freeze, rechecks the launch at the gate and creates `$fixture/validate/demo-reservation.json`. The control writes a synthetic global AGENTS.md instruction into its disposable client home. Expect a `request.input` mismatch and exit 1, with no reservation in `$fixture/ambient-control/`. Invalid fixture, capture, or freeze evidence exits 2. Capture and reservation files are exclusive to the corresponding run directory.

Replay reads only the freeze and observation fingerprints. It preserves the reference and slot binding and recomputes the verdict. The fixture evidence exposes digests, synthetic source identities and runtime metadata. The replay has no client or transport dependency and cannot create any reservation.

```sh
python3 -B "$preflight" replay "$fixture/validate/evidence.json" \
  --freeze "$fixture/freeze.json" --freeze-sha256 "$reviewed_freeze_digest"
python3 -B "$preflight" replay "$fixture/ambient-control/evidence.json" \
  --freeze "$fixture/freeze.json" --freeze-sha256 "$reviewed_freeze_digest"
python3 -B -m unittest tests.test_complete_request_preflight
```

All JSON request fields contribute to the comparison. The normalizer checks relationships between per-turn identifiers and the timestamp, and substitutes the one exact developer-instruction line that identifies the built-in skills directory in a disposable home. Message order, roles, instruction bodies, placement and schemas are compared exactly after those substitutions. Formatting changes to JSON object keys do not affect the comparison. The tests challenge extra skill text after the environment frame, changed developer and system messages, changed top-level and nested tool schemas, stale checkout bytes, changed runtime and budgets, and missing or forged evidence.

## Retained observation

The independent reviewer approved the bounded reference at `2026-12-13T15:53:13Z`. The clean and injected AGENTS.md captures followed the [frozen reference and review record](evidence/freeze.json). The clean capture created one disposable reservation. The ambient control differed in the input fingerprint and created none. Both captures had one first loopback request, zero provider requests and zero inference. The live offer contained seven tool schemas. The nested host schema control uses a synthetic additional-tools frame.

```sh
evidence=benchmarks/complete-request-preflight/evidence
freeze_digest=041889f92f4ec4bf1731590111d73d139cfc127f874d921f80334c9cc9cce781
python3 -B benchmarks/complete-request-preflight/preflight.py replay "$evidence/clean.json" \
  --freeze "$evidence/freeze.json" --freeze-sha256 "$freeze_digest"
python3 -B benchmarks/complete-request-preflight/preflight.py replay "$evidence/ambient.json" \
  --freeze "$evidence/freeze.json" --freeze-sha256 "$freeze_digest"
```
