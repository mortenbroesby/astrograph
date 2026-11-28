# A benchmark subdirectory hid the historical corpus

Issue #167, commit 74b2f308. The first full-corpus launch stopped before
invoking Codex. Git reported “current working directory is untracked” when
asked to archive the historical commit from the current benchmarks directory.
Citation-only tests had passed because their object lookups used explicit paths.

Starting Git from the repository root resolved the failure. The new preparation
test extracts the archive and verifies all 693 paths and their blob identities.
It runs in CI without starting a model or consuming a client trial.
