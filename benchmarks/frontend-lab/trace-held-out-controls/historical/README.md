These four files preserve the exact original helper bytes named by
`../prospective-freeze.json`. They are historical evidence, not the current
preparation or transport entry points. The freeze, source labels, control
answers, observations and receipts remain at their original paths unchanged.

Use `../replay_review.py --historical` from the repository root with the pinned
decoder interpreter. It authenticates these bytes against the original frozen
dependency map, compiles the original scorer/transport with their original
logical paths, and requires exact equality with the stopped observation.
It does not load an ancestor commit or change captures.

The supported scripts in the parent directory contain the corrections. Their
new checks do not retroactively describe the original pre-dispatch review.
