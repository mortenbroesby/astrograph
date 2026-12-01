# Birthday House import traversal under the fixed byte budget

The first structured search delivery candidate reached 1,042,281 of
1,048,576 wire bytes in 391 calls on the original checkout. The replay failed
because it had not followed the required Round-to-reducer import. The unchanged
replay reproduced the same omitted import with the recorded candidate binary.
[Failed hosted run](https://github.com/mortenbroesby/astrograph/actions/runs/46735939214/job/142959692904)

The replay now resolves visibly called identifiers before broad declaration and
occurrence searches. The traversal still uses the original question and returned
source. It uses no expected paths or citations as queries. The grader still checks
all 12 citation spans and both exact import endpoints in the active checkout. The
full serialized limits remain 8,192 bytes per call and 1,048,576 bytes per replay.

The prior response shape was built from `1700f5908330066200e0d57f3c3c5b10a65810e4`
(SHA-256 `d55c6e84701a556efe02f84fbcae1b94bc8a54f3d8c404a6cf5db84b0dad2411`).
Its Rust sources and dependency lock match the reviewed base. The delivery
binary was built from `e1e0acece486b8a356254026b19ca59e0d0cc322`
(SHA-256 `f299b6bed1ae6a5103266352d6110aea2988690c32e9e247292fd4eb748b72aa`).
Both are Rust 1.90.0 dev-profile builds with `cargo build --locked` on macOS
x86-64. The fixture uses Frontend Lab revision
`1f7ac856af8054cdc1fedd9a9d54637fb2415771`.

| Build | Source version | Calls | Wire bytes | Occurrence omissions | Partial source | Budget truncations |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Prior | Original | 729 | 1,041,651 | 28 | 3 | 1 |
| Prior | Retargeted | 730 | 1,041,116 | 29 | 3 | 1 |
| Delivery | Original | 455 | 1,040,869 | 14 | 2 | 36 |
| Delivery | Retargeted | 455 | 1,042,290 | 15 | 2 | 37 |

Each source version passed twice on each build with identical counts. No
required trace evidence was omitted. Run the existing entry point on each
build to repeat the measurement.

```sh
python3 -B benchmarks/frontend-lab/behavior-trace/replay.py BINARY FRONTEND_LAB_REPOSITORY
```

All eight existing negative checks still reject on both builds. They cover
selection invalidation in each checkout, constant feedback, a stale citation,
an omitted fact, the wrong tree, an unrelated sibling, and insufficient budget.
