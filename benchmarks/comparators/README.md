# Directed comparator evidence

For a worked example of checking current worktree bytes after an edit, run the separate [Parcel refresh check](parcel-refresh.md).

## Zustand replay

From the Astrograph checkout run these commands with Python 3.11 or later. Replay reads the retained artifacts and authenticated Git objects, uses the existing Zustand oracle and emits the grades without starting either tool or contacting a provider.

```sh
python3 -B -m benchmarks.comparators.replay
python3 -B -m benchmarks.comparators.replay --record benchmarks/comparators/first-capture.json
python3 -B -m unittest discover -s tests -p test_comparator_replay.py
```

The frozen roster and driver are in protocol.json and workflow.py at commit `31b7d631`. Each tool saw the same public prompts. The per-tool translation and expansion budget were committed before the second prompt was run. That prompt has a previously published independent oracle. It was held out from developing these adapters. Development and held-out results appear separately below.

| Tool and task | File discovery | Native source expansion | Subsequent source read |
|---|---|---|---|
| rg, declaration | Found in sorted matches | No native expansion scheduled | Declaration |
| rg, React selector | Found in sorted matches | No native expansion scheduled | Four required facts |
| SigMap, declaration | Ranked fourth | Declaration absent | Declaration |
| SigMap, React selector | Ranked first | Four required facts | Four required facts |

Discovered files come from rg's path-sorted literal-identifier search in src or SigMap's native ranked query. Both workflows read up to 120 lines of each of the first five discovered files. SigMap first generates context on a fresh export. Its two queries reuse that generated state. Source grades count a fact once even when both expansion and follow-up contain the same span. The development declaration is line 60 of src/vanilla.ts on the pinned tree. The independently authored spans and alternatives for the second question are in the frozen Zustand oracle. No model was called. Agent time, provider consumption, factual answer quality and grounded agent success remain unknown.

## Rebuild the public trials

Install upstream ripgrep 15.2.0 (revision e89fff89ac9af12e8d4ce9d5fd07beb408ca730f) and Node v24.13.0. The retained run records the actual binary digests. Use absolute executable paths, including the actual Node binary behind any shim. SigMap 8.88.0 runs directly from its public source with no dependency installation. Fetch and unpack its pinned public archive, and clone the pinned public corpus.

```sh
git clone --bare https://github.com/pmndrs/zustand.git zustand.git
curl -fL https://api.github.com/repos/manojmallick/sigmap/tarball/27e6c0c6c61cc5a61535e1f2ad54ac2a29d2d70f -o sigmap.tar.gz
mkdir sigmap-source
tar -xzf sigmap.tar.gz --strip-components=1 -C sigmap-source
python3 -B -m benchmarks.comparators.capture --repo zustand.git \
  --rg "$(command -v rg)" --node "$(node -p process.execPath)" \
  --sigmap "$PWD/sigmap-source/gen-context.js" --out rerun.json
python3 -B -m benchmarks.comparators.source zustand.git rerun.json objects.json
python3 -B -m benchmarks.comparators.replay --record rerun.json --objects objects.json
```

The original tarball SHA-256 was b1b01ecd26e1e3bf42b09a7dbcad0ff75499411bcced01c9d38a6d75cf16c870. Capture checks the extracted distribution against upstream Git tree 332f5f49c450e8ebd5ced6ddb2c554eea6448b17 and exports each trial from Zustand Git tree 675dfd895848533c6a984399f45fb8a43067e204. The existing full-corpus exporter verifies file membership and blob bytes before the tools run. Source objects retained for replay include Git trees and only the blobs needed to verify disclosed snippets and the negative control. ZUSTAND-LICENSE covers the published corpus excerpts. The earlier development probe describes the native implementer's independent setup limitations. Its local archive digest matches the authenticated distribution used here.

Use `--tool rg` or `--tool sigmap` on the capture command for an independent adapter-only rerun. To compare, independently grade the two rows with `grade_attempt` and compare their results and retained source bytes with the corresponding complete roster. The main replay entry point always requires the full roster.

## Record boundaries

Version 1 attempts retain identity, command order, return code, elapsed nanoseconds, normalized command output and actual query-context file bytes. stdout/stderr replace machine-specific executable and corpus paths with the corresponding placeholder. Each artifact carries byte count, SHA-256 and Base64 bytes. Direct file reads record path, inclusive lines and bytes. The Git tree authenticates the reference bytes independently. Ranked file discovery, native expanded source, and bounded follow-up are graded separately. Sorted rg paths have no relevance rank. SigMap's generated timestamps, elapsed durations, binary hashes and diagnostics may differ across rebuilds. Operating-system cache state was unknown. Each command duration measures only its subprocess, and each read duration covers opening and reading the file. Full export and dependency verification are outside those timings. These trials took place during other engineering work and support no cross-tool speed conclusion.

first-capture.json preserves the initial full roster. Both native rg attempts ran. Both SigMap attempts were unavailable because the temporary Git database initialization used for source identity validation failed, before either SigMap process launched. The retry corrected that setup command and repeated all four scheduled rows with the frozen drivers unchanged. No failed rows were dropped. Retained outputs were decoded and inspected for machine-specific paths before publication.

Captures after the first published roster also retain an interrupted workflow's completed operations and its terminal error type. Replay validates the observed prefix, credits only authenticated evidence in that prefix and reports the failure. The original workflow digest is retained for replaying the original successful and failed rosters. Rebuild those historical bytes from the frozen driver at 31b7d631. The later error-reporting change preserves both discovery strategies and expansion budgets.
