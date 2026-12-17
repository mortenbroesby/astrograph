# Tasks

## 1. Select the implementation

- [x] 1.1 Reproduce declaration, reference and caller failures with public synthetic local and direct import fixtures on main.
- [x] 1.2 Resolve the implementation and retain signature evidence in the outline.
- [x] 1.3 Verify references and callers, independent scopes, conflicting exports and missing or competing bodies.

## 2. Verify delivery

- [x] 2.1 Review the exact candidate independently and run the Rust and adapter checks.
- [x] 2.2 Confirm integration and link the evidence in backlog 891.

[Baseline and review](https://github.com/mortenbroesby/astrograph/issues/893) · [Implementation and integration](https://github.com/mortenbroesby/astrograph/pull/901) · [Verified checks](https://github.com/mortenbroesby/astrograph/actions/runs/50150951671)

On merge 377072fd, all four OverloadTests passed again. The Linux gate covered the non-UTF-8 path fixture skipped on macOS. Broader import and budget questions remain in #891.
