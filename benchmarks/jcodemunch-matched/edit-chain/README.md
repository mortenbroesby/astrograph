# How did this call chain change after an edit?

This track C pilot follows direct calls from `dispatch` in one original JavaScript file. The before and after snapshots use Astrograph’s pinned Oxc parser and semantic bindings. The experiment asks whether a developer can see which connections changed and inspect both versions of each call. The [caller-parity work](../../../engineering/backlog/174.md#direct-caller-traversal) supplies the broader traversal context.

| Reachable caller | Before | After | Observed change |
| --- | --- | --- | --- |
| `checkout` | `audit()` at line 7 | — | Removed |
| `checkout` | — | `notify()` at line 7 | Added |
| `checkout` | `return charge()` at line 9 | `return reserve()` at line 9 | Redirected |
| `dispatch` | `checkout()` at line 12 | `checkout()` at line 12 | Unchanged |

The unchanged `checkout → log` call also remained reachable. Each snapshot contained five supported calls; four were reachable from `dispatch`. A separate function’s return target changed in the same edit, outside that chain. A parameter named `charge` shadowed the top-level declaration and generated no edge to it. Adding two lines above the edited code moved every call and declaration and produced zero changes. The [recorded output](results.json) identifies the three source snapshots by SHA-256 and gives the byte spans and lines of each changed caller, call site and target.

## Reproduce

From a disposable checkout of this revision, with the repository Rust toolchain and Python 3 installed, run the following commands. The temporary example uses the existing package manifest, dependencies and lockfile.

```sh
study=benchmarks/jcodemunch-matched/edit-chain
mkdir -p examples
cp "$study/probe.rs" examples/edited_calls.rs
cargo build --locked --example edited_calls
python3 -B "$study/replay.py" "${CARGO_TARGET_DIR:-target}/debug/examples/edited_calls" > /tmp/edited-calls.json
diff -u "$study/results.json" /tmp/edited-calls.json
```

The runner writes each version to the same path and starts a fresh process for each parse. It checks the complete expected caller, target and call-line roster and verifies every reported identifier range against that version’s bytes. It calculates reachability in each snapshot before comparing edges.

## Decision and limits

Keep the first experiment small. On this fixture a normal graph walk sufficed once each call resolved to the correct declaration. Naming a change a *redirect* also requires a reason to pair the old and new call sites. Here that reason is a named caller’s single supported top-level return position. Two expression statements at the same line are conservatively reported as removal and addition. Repeated indistinguishable supported calls cause the replay to reject the snapshot.

The probe covers direct identifier calls between uniquely named top-level JS functions in one file, used as an entire expression statement or a returned expression. Other syntax is outside coverage, so a missing edge is inconclusive on general code. The grouping uses stable declaration names within the file. Renamed or moved functions, aliases, imports, callbacks, dynamic dispatch and multi-file edits still need independent fixtures. This trial measures source correctness on one three-version fixture. It supplies no customer-workflow or comparative timing result.
