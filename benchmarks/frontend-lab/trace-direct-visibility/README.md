# Held-out frontend trace qualification

This qualification checks whether ordinary Codex can explain a visible React control with exact current-source citations before and after the implementation is retargeted. The old implementation stays in the edited checkout. Both arms have shell access and receive the same plain question. The available arm exposes Astrograph functions in the first request with the standard launcher.

## Inputs and preflight

`source-labels.json` pins the Frontend Lab revision, four source exports, both plain questions and the material citation ranges. Recreate the checkouts with `python3 -B fixtures.py FRONTEND_LAB_REPO OUTPUT`, using an empty output path. `browser-witness.json` records browser checks of the active implementations on disposable copies of those files. In Signal Garden, pulse duration describes simulation time. A measured wall-clock duration is outside the question. A correct explanation can say the painter draws and fades the expanding ring without giving its duration.

`preflight-inputs.json` pins the merged adapter, stock client, launcher, model catalogue and full available tool schema. `preflight-observations.json` records one empty-source session per arm. Both received the exact same prompt, returned `READY` in one request, and used zero tools. The three Astrograph functions were directly available only in the available arm. Use `preflight.py verify PRIVATE_RECEIPTS BINARY MODEL_CATALOG` to authenticate the retained raw events and provider requests.

`citation-controls.json` uses source-backed synthetic answers to check complete evidence and reject an omitted connection or an inactive target. Run `python3 -B citation_controls.py SOURCE_ROOT` to reproduce it. This preflight and the browser witness contain no scored trial result. The subsequent qualification retains every scored attempt and yields no comparison of cost or quality between arms.

## Scored roster

`qualification.py` freezes the inputs and stages the eight source-version and arm assignments. Dispatch requires a committed freeze, authenticated preflight and independent acceptance of the exact revision and private preparation. Each slot writes a reservation before invoking the client and has at most one attempt. `assess.py packets` creates shuffled answer packets for the independent review described in [grading.md](grading.md). `assess.py assess` verifies those grades against exact final message bytes and joins current citations to authenticated source delivery. Qualification requires complete grounded traces and at least one independently supported citation from Astrograph in every available slot.

If dispatch is interrupted, keep the reservation and raw files. Check the original supervisor and any recorded process group. Once the supervisor and any known group have stopped, use `--retain-unresolved` for both assessment steps to record the reserved attempt and all unlaunched slots as a stopped qualification. A reserved slot is never launched again.
