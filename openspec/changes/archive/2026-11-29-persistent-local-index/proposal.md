## Why

Codex and Copilot start separate stdio processes. Today each declaration lookup walks and parses the selected checkout, even when an earlier client has already inspected identical source. The owner wants faster refactor discovery and fewer tokens at equivalent answer quality.

## What Changes

- Build a disposable local index on demand in an opted-in repository. Trial SQLite for declarations first, then lexical passages and corpus statistics.
- Measure cold, repeat, fresh-process and post-edit searches against the existing scanner on Nemlig and Zustand.
- Decide default activation and any semantic retrieval trial from scored evidence.

## Impact

The existing search and selected-read contracts remain the public interface. Epic #203 tracks implementation in stories #204 through #209.
