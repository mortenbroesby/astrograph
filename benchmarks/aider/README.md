# Aider repository map and selected source

This directed, offline experiment separates three observations on the public MIT Zustand checkout. Aider 0.86.0 prints its query-independent repository map. A developer then uses a literal ripgrep lookup restricted to tracked source files advertised in the map. Finally Aider presents at most two size-bounded read-only files via its native formatted prompt. The map has no query rank. The debug prompt includes Aider's synthetic greeting and exits before inference. Both questions are public and previously exposed.

The committed protocol predates evaluated capture at `cd9091f1d41876e4a5d8fb7b1313702ce8c6e1c8`. See [protocol.json](protocol.json) for the exact prompts, runtime identities, selection rule, bounds and retry schedule. Answer labels remain in the original comparator scorer. The separately retained [first checkout failure](failed-checkout.json) stopped both scheduled rows before the map. The successful collection used a separate source of Git objects at the same revision.

## Observed on the pinned Intel Mac

The cold map timed out after 360.09 seconds. The scheduled warm retry completed in 124.89 seconds and displayed 3,540 bytes. This differs from the earlier pilot's map. Both tasks shared this setup. The developer lookup selected `src/vanilla.ts` on the declaration question. Aider's native formatted context displayed the complete source including its declaration at line 60, covering one of one labelled facts. For the selector question the target file was absent from the map. Lookup returned its ordinary no-match status, no source was selected, and zero of four facts were covered. There was no model call or grounded answer. The host ran other engineering work, so these single observed durations cannot establish comparative speed.

## Deterministic replay

From the repository root run the following offline commands. Python's standard library suffices. Replay authenticates displayed source at the pinned Git tree, recomputes the lookup over permitted paths, and preserves the two task denominators and shared setup. The tests corrupt evidence and the roster. Times are observed subprocess boundaries. OS cache state, provider tokens, agent success and time to a grounded answer are unknown.

```sh
python3 -m benchmarks.aider.replay
python3 -m unittest tests.test_aider_source_context
```

Only public repository-map text and the selected read-only USER sections are distributed. The raw output boundaries cover the entire native stdout and stderr. Their digest and size are recorded separately. Source objects exist for verification only and may not supply missing output. This release uses the original [Zustand license](../comparators/ZUSTAND-LICENSE).

Capture saves an atomic checkpoint before each native map, lookup and context command. An interrupted record replays the completed prefix and identifies the pending operation. Its ungraded source and provider outcomes remain unknown. The original full roster and all selected source operations are required for a completed result. Historical context checkpoints may lack parsed lookup matches. When explicitly identified as interrupted, replay verifies the lookup digest against pinned source before recovering its selection. The original streams check the completed events; unfinished streams for the single pending invocation remain ungraded.

At capture, the driver checked the installed distribution metadata, versions and dependency list. A retrospective check compared all 225 retained package files against the released wheel, SHA-256 `386be777c7197494a020337f18c15660fe32a5b4a350123e583bd07ad25365d8`. Of these, 224 matched the frozen upstream commit byte for byte, with sorted path/hash manifest SHA-256 `15716935390b69c66cdd2ecf32b8b28da8d8d6d63cfab94cd7c58fb1f5e8c4ce`. The wheel supplied the generated file `aider/_version.py`. This later check authenticates the retained installation. [Published wheel and SHA-256](https://pypi.org/project/aider-chat/0.86.0/#files)

```sh
python3 -m benchmarks.aider.authenticate_install /path/to/aider-upstream /path/to/venv/lib/python3.12/site-packages /path/to/aider_chat-0.86.0-py3-none-any.whl
```

## Rebuild the native capture

The reference environment was Intel macOS with CPython 3.12.13, Aider 0.86.0, and ripgrep 15.2.0. The driver checks the installed distribution metadata, complete resolved package list, ripgrep executable bytes, two tokenizer resources and Git tree. The observed rg binary is the Intel macOS executable shipped with Codex. A nominal 1,024-token map budget configures Aider. It is not a measured token count.

1. Create a clean CPython 3.12.13 virtual environment, for example with `uv venv --python 3.12.13 /tmp/aider-env`. Install the complete [historical environment](requirements-macos-x86_64.txt) with `uv pip install --python /tmp/aider-env/bin/python -r benchmarks/aider/requirements-macos-x86_64.txt`. An already populated uv wheel cache supports `--offline`.
2. Prepare a full Git object source for Zustand commit `0ea8be27db13019819fc1c0492e5b672dd7b6f4b`. For example, clone `https://github.com/pmndrs/zustand.git` into a new directory and check out that commit. Supply its path to the driver. An incomplete partial clone may fail during offline cloning.
3. Populate a separate tokenizer cache with the unmodified public `cl100k_base.tiktoken` and `o200k_base.tiktoken` files from `https://openaipublic.blob.core.windows.net/encodings/`. Name each file using the SHA-1 of its full URL, as tiktoken does. The protocol lists both expected SHA-256 digests. Runtime execution has no network access.
4. On Intel macOS run the following with absolute input paths. The driver creates a new owner-private output directory, isolated HOME, empty YAML config, fresh tracked corpus and per-run caches. It refuses an existing output directory. A macOS sandbox denies networking to the CLI and lookup, and no provider credentials are forwarded. Source selection reuses the application cache while starting a fresh process. Raw output remains in the private directory for review. Verify local paths and diagnostic text before publishing a new record.

```sh
python3 -m benchmarks.aider.capture --git /path/to/zustand \
  --python /tmp/aider-env/bin/python --rg /path/to/pinned/rg \
  --tokenizer-cache /path/to/public/tokenizer-cache --output /tmp/aider-run-new
python3 -m benchmarks.aider.pack /tmp/aider-run-new/corpus \
  /tmp/aider-run-new/record.json /tmp/aider-extra-objects.json
python3 -m benchmarks.aider.replay --record /tmp/aider-run-new/record.json --extra-objects /tmp/aider-extra-objects.json --raw-dir /tmp/aider-run-new
```

The recorded capture is specific to this runtime. Fresh timings and diagnostic stream hashes can differ. A different map or selection requires its own source proofs. The earlier map-only pilot and its failed attempts remain linked from [Stage 0](https://github.com/mortenbroesby/astrograph/issues/174#issuecomment-7254664979).
