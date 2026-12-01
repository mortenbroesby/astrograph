# Replay the retained qualification

Use `supported_replay.py assess` to reproduce the stopped qualification. The
original assessor and the response-chain correction remain available with
their original evidence. The supported replay reads the same frozen inputs,
eight attempts and independently assigned grades.

- Validate every staged fact against the staged file’s blob and recompute each
  byte interval from its frozen lines. The existing convention includes
  internal line endings and excludes the ending CR or LF from the range.
- Require an authenticated final answer in every completed slot. In
  particular, a completed shell slot with a missing final stops qualification.
- Attribute an exact delivered span when independently supported citations
  collectively cover it. Every part of the selected fact alternative must be
  cited. Delivery authentication and the recorded uncertainty about unique
  attribution still apply.
- Check the 31 inherited inputs observed across the retained replay, including
  the launcher and three oracle or label files, against their Git objects at
  the approved benchmark base. The bootstrap binds the exact manifest,
  original freeze and response-chain correction before importing helpers.
  Execution checks reject repository modules and packages from another path,
  stale compiled code and helpers imported before validation.

## Reproduce the checks

From the repository root, run the offline controls and check the dependency
pins. The controls include wrong source coordinates and blobs, a missing shell
final, a gap in split citations, undelivered bytes and modified replay
dependencies.

```sh
study=benchmarks/frontend-lab/trace-direct-visibility
python3 -B -m unittest discover -s "$study" -p test_supported_replay.py
python3 -B "$study/supported_replay.py" verify
```

With the retained private captures at their original stage paths and the
pinned adapter, client and decoder available, run the assessment with the
decoder's Python environment. The catalog is the first preflight slot’s
`client-config/models.json`.

```sh
"$decoder_python" -B "$study/supported_replay.py" assess \
  "$scored" "$adapter_binary" "$catalog" "$preflight" --decoder "$decoder" \
  > "$private_report"
jq 'del(.rows[].terminal.seconds, .rows[].transport.provider_usage)' "$private_report" |
  cmp - "$study/observations.json"
```

The supported replay passed all eight staged source checks and request audits.
Its normalized output matches [observations.json](observations.json). The
outcome remains stopped because none of the eight answers cited all material
source lines. The trial ran no effectiveness comparison. See the counts and
remaining questions in [results.md](results.md).
