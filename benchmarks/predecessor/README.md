# Original TypeScript Astrograph on Zustand

The predecessor returned the target file first on both public questions. Verified expansion recovered the declaration on the development question and the four independently labelled facts about useShallow on the evaluation question. The evaluation prompt was held out from adapter development. The underlying task and oracle were already public.

| Task | Ranked discovery | Verified expansions | Required evidence recovered | Sum of CLI command times |
| --- | ---: | ---: | ---: | ---: |
| createStoreImpl declaration | 1 | 2 | 1 / 1 | 13.71 s |
| useShallow behavior | 1 | 1 | 4 / 4 | 9.38 s |

Both isolated indexes reported 61 parsed files, 263 symbols, zero reused files and stale status. The times include Node and TypeScript loader startup for every command. Setup, source export and dependency hashing are outside that boundary. Host load and OS caches were uncontrolled. No agent consumed the returned source. Agent tokens, seconds per grounded answer and monetary cost are unknown. Freshness after an edit needs a separate experiment.

## Replay

Run from the Astrograph repository root using Python 3.11 or newer. Replay reads the original stdout and stderr, checks command order and verifies each returned byte range using the Git objects and labels from the ripgrep/SigMap comparison. The results are licensed with the [Zustand license](../comparators/ZUSTAND-LICENSE).

```sh
python3 -B -m benchmarks.predecessor.replay
python3 -B -m unittest discover -s tests -p test_predecessor_comparison.py
```

The tests reject altered source supplied with a matching new output digest, missing or reordered trials and a partial command sequence presented as a complete one. A recorded interruption keeps its successful discovery and time. A setup failure preserves both scheduled tasks with unknown measurements.

Successful commands must also provide the required JSON shape at each stage. A malformed success is retained as a workflow error together with completed observations; an undisclosed malformed success is rejected during replay. A failed process remains a separate recorded failure. These checks improve the reliability of the existing retrieval evidence; they do not add a live agent trial or measure answer cost.

## Repeat the capture

The query and expansion budget were frozen at `4cb82cae`. The installed module digest and original capture implementation were committed at `11138674` before launching either roster row. Each task indexes a new export of Zustand commit `0ea8be27db13019819fc1c0492e5b672dd7b6f4b`, searches the identifier in the public prompt and expands at most five distinct returned symbol IDs in rank order. There is no fallback read. All seven command results are retained.

Use a Git clone of Astrograph containing `2da87747f1414bc04daf7c1253197310564877ca`, a Git clone of Zustand containing the pinned revision, and the actual Node v22.23.1 executable. The original tool declares pnpm 9.15.9. A separate clean checkout at the predecessor revision can install its dependencies with that pnpm version and `pnpm install --frozen-lockfile`. The reported lockfile SHA-256 is `89bbcf92ad0341402b0b925980ee27eb9759e116f4f97460c169395a7c566eb9`.

```sh
python3 -B -m benchmarks.predecessor.capture \
  --node "$NODE" --modules "$MODULES" --tool-repo "$ASTROGRAPH_GIT" \
  --corpus-repo "$ZUSTAND_GIT" --output /tmp/predecessor-new.json
python3 -B -m benchmarks.predecessor.replay /tmp/predecessor-new.json
```

The strict capture authenticates every exported source blob and checks the installed files and links against [the Intel macOS installation](installed.json). Some generated pnpm command wrappers contain absolute installation paths and native modules differ between hosts. A clean install can therefore have the same lock and a different byte identity. The harness reports that setup failure. To independently verify source coverage on another installation, record the install and Node identities and repeat the following CLI workflow from the pinned predecessor checkout. Compare outcomes and source bytes separately from the environment identity.

```sh
"$NODE" --import=tsx src/cli.ts index-folder --repo "$CORPUS" --storage-location repo-local --summary-strategy signature-only
"$NODE" --import=tsx src/cli.ts search-symbols --repo "$CORPUS" --storage-location repo-local --query createStoreImpl --limit 5
"$NODE" --import=tsx src/cli.ts get-symbol-source --repo "$CORPUS" --storage-location repo-local --symbol "$RETURNED_ID" --verify true
```

Set `CORPUS` to a fresh export and `RETURNED_ID` to the ID from the actual search. For the retained development run the first result covered bytes 1791–3212 in src/vanilla.ts. Compare its UTF-8 source with that slice of the pinned Git blob. The initial implementation repeated this development probe using a temporary compiled CLI whose build identity it could not verify. The scored capture used the verified TypeScript export with Node's tsx loader.

Keep the export outside any Git worktree: the predecessor can otherwise discover the surrounding repository and index it instead. Capture rejects that configuration before running the CLI. Replay retains completed prefixes when a later operation fails; if no discovery was usable, source coverage and unobserved time remain unknown. The retained successful trials show retrieval coverage, not a measured agent answer or a repeated performance result. An independent live repeat on a standalone export recovered useShallow at src/react/shallow.ts bytes 75–353 with source SHA-256 `895c683f283cf42d7e3d51b1b87bc8f3f454f8444108bb1b9cfff6574ac2db5f`. Its bytes matched the pinned Git blob. A separate nested-export preparation selected 135 unrelated files and was excluded. The original CLI also requires writable SQLite storage even for reads. Use the standalone export for a fresh live check and the public replay for read-only verification.
