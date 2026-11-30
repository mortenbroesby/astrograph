# Choosing a Rust verification gate

Select the row whose failure would change the developer’s answer. Start with one focused check and run the [normal Rust gates](development.md) before submitting. The [engineering workflow](../.github/workflows/engineering.yml) runs the PR checks on hosted Linux. The [release staging workflow](../.github/workflows/release-staging.yml) builds, tests and checks npm installation on both supported Mac architectures when preparing a release. The trusted controller pins the role instructions at the contract base and checks the independent review and CI at integration. [Controller procedure](../engineering/controller.md)

| Invariant | Executable evidence | What a reviewer should challenge |
| --- | --- | --- |
| Source bytes and Unicode coordinates | `cargo test --locked generated_bindings_recover_the_exact_live_bytes` and `test_byte_offsets_select_the_exact_excerpt` | A correct-looking excerpt with an endpoint shifted after a multibyte character. The Proptest fixture generates 32 combinations of identifiers, Unicode prefixes, newline styles and TS/TSX source. |
| Malformed arguments and recovery | `cargo test --locked rejects_missing_unknown_and_extra_arguments` and `test_budget_validation_and_bounded_discovery_error` | Check the CLI exit code or MCP error at its own boundary. These cover specified inputs. Fuzz coverage remains an open tool decision. |
| Stale selections | `python3 -B benchmarks/selected_stdio.py target/debug/astrograph` | A same-length edit can preserve coordinates while changing the selected source. |
| Checkout isolation, path containment and repeatable ordering | `test_checkout_isolation_and_tied_hit_limits` and `test_scoped_occurrences_in_divergent_worktrees` | Create files in opposite orders and a link into the other worktree. Check the winning path and the actual bytes. These fixtures cover the exercised filesystem cases. |
| Serialized response budget | `test_serialized_result_budget` | Count encoded output including escaping and metadata. Check the exact boundary. |
| Partial coverage | `test_partial_coverage_preserves_hits_and_recovers` | Invalid UTF-8 exercises a decode failure. For actual OS read denial, use `test_permission_denied_preserves_hits_and_reports_partial`. Both tests retain the readable hit and require complete coverage after repair. |
| Index refresh | `test_incremental_declarations_in_concurrent_worktrees` and `cargo test --locked --test cache` | After an edit or rename, check which source records are returned across sessions and worktrees. |

For the Python test names above, build with `cargo build --locked`, then run, for example:

```sh
python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v -k test_serialized_result_budget
```

For the freshness harness itself, run `python3 -B -m unittest discover -s tests -p test_selected_source.py`. Its controlled false observations exercise the checker. The stdio command above exercises the product. The [original competency trial](https://github.com/mortenbroesby/astrograph/issues/180) records actual coordinate, budget and false-coverage mutations. Its paired agents both passed eight checks. They found different first failures and both had to rebuild a stale binary. That trial supports retaining independent boundary checks; it did not establish a productivity gain.

### Paired verifier trial

Two fresh verifiers received the same review question on identical product source: identify checks for false complete coverage and a stale selection after a same-length edit. One used the role at `c9b89558`, the other the routing and guide at `1932738f`. Both chose the correct product checks, distinguished the scripted checker from a live run and spotted the missing OS permission fixture. They reported three exploratory searches and two respectively. No build was requested in either session. This single comparison supports discoverability; it does not establish a change in implementation quality or overall review time. The [read-denial regression](https://github.com/mortenbroesby/astrograph/pull/336) addresses the gap they independently identified.

## When to add tooling

- **Dependencies.** Inspect locked features, sources, MSRV, licences and current advisories when changing a crate. The [dependency gate contract](../engineering/backlog/233.md) owns the cargo-deny and cargo-audit comparison and a known-failure trial before enforcement. [RustSec tools](https://rustsec.org/)
- **Generated inputs.** Extend the existing Proptest when combinations or shrinking expose a demonstrated gap. For a parser or decoder, identify a bounded input domain, a crash or coverage objective and a replayable corpus before adopting cargo-fuzz. [Rust Fuzz Book](https://rust-fuzz.github.io/book/)
- **Performance.** Criterion already measures live-server lookup and process startup. Use `cargo bench --locked --bench retrieval` for those questions. Establish a profile, comparable runs and equivalent answers before changing a hot path. [Benchmark source](../benchmarks/retrieval.rs) · [Rust Performance Book](https://nnethercote.github.io/perf-book/)
- **Conditional tools.** Evaluate nextest for a measured isolation or runtime problem, Miri for a specific unsafe invariant and Loom for a bounded synchronization protocol. An externally supported Rust library would justify evaluating cargo-semver-checks. The current package publishes a CLI through npm. [Rustonomicon](https://doc.rust-lang.org/nomicon/) · [Cargo compatibility guide](https://doc.rust-lang.org/cargo/reference/semver.html)

Record a repeatable missed case, misleading instruction or unnecessarily costly check through the [existing friction process](../.friction/README.md). Preserve the failed result, candidate revision and the check that discriminates the correction.
