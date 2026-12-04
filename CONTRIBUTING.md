# Contributing to Astrograph

Use the [roadmap](specs/roadmap.md) to find the milestone and the [engineering workflow](AGENTS.md) to identify its acceptance criteria and review boundaries.

Install rustup and run `cargo run --locked -- --version` from the repository root. Cargo uses the compiler, rustfmt and Clippy pinned in [rust-toolchain.toml](rust-toolchain.toml). The manifest declares the minimum supported Rust version. When changing the compiler baseline, verify both settings against a clean build.

Run the [Rust checks](docs/development.md) before pushing. The local command `cargo lint` runs the same locked Clippy invocation as CI. Test CLI behavior through the executable, including its exit status. Keep fixture bytes intact when testing source ranges or line endings.

For a substantive refactor, run a test that captures the affected behavior before and after the change. Add a case if existing tests miss that behavior. For Python under `engineering/`, CI compares Ruff C901 scores with the PR merge base. A function over 10 fails when it is new or its score increases. Moving a function to another file or changing its qualified name counts as new.

Open a draft PR with the exact commit, the behavior exercised, and any checks that failed or could not run. Changes to CI and acceptance tests receive separate review under the engineering workflow.

## Commit titles and release plans

In a clone, run `git config core.hooksPath .githooks` to enable the commit-msg
hook. To enable it for only one linked checkout when worktree configuration is
enabled, use `git config --worktree core.hooksPath .githooks`. Use Python 3.11+
and a subject such as `fix(cli): preserve line endings`. Use the semantic PR
title as the squash subject, including for a one-commit PR. With the GitHub CLI
pass `--subject` explicitly if the commit and PR titles differ.

Fetch main and release tags, then preview the same JSON that CI writes in its
job summary. Each report identifies the exact base, candidate and contributing
main commits. Rerun after main advances for a current proposal.

```sh
git fetch origin main --tags
python3 -B release/version_plan.py --main origin/main --head HEAD --title 'feat(cli): expose source search'
```

| Squash title | Changed files | PR bump | From a freshly tagged 2.0.0 |
| --- | --- | --- | --- |
| docs: explain search | Guide only | none | 2.0.0 |
| fix(cli): preserve line endings | Rust source | patch | 2.0.1 |
| feat(cli): add search | Rust source | minor | 2.1.0 |
| feat(cli)!: change search output | Rust source | major | 3.0.0 |

Use `!` in the squash title for breaking changes. The highest bump since the
latest stable first-parent tag applies once. The historical launcher and CLI
features in #327 and #345 count as minor by commit identity. A docs-only PR
after either feature therefore proposes 2.1.0. The squash title controls breaking intent before and after merge.
Main pushes refresh open PR proposals in the main run summary. Earlier PR checks
retain their original main SHA. Before merging release preparation, compare the
reported SHA to current main and rebase if it differs.

For release preparation, update the Cargo package version and lockfile together
and add `release/notes/<version>.md` describing user-visible changes and
verification. Commit with `release: prepare <version>`. CI checks the proposed
version and notes when the version changes. npm staging already derives its
manifest from Cargo. Tagging and publishing follow the owner-operated release
procedure, which currently pins 2.0.0. The owner must review and update those
pins for the next release as described in [the release guide](release/README.md).
