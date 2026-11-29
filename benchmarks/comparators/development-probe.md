# Development probe (partial; not an acceptance replay)

On 2026-11-29, a clean `git archive` of Zustand commit
`0ea8be27db13019819fc1c0492e5b672dd7b6f4b` (tree
`675dfd895848533c6a984399f45fb8a43067e204`) was exported from a local Git
object store. The `src/vanilla.ts` blob is
`a20f0f8ca5e70e49f86342c0284142341f534c07`. This is the public MIT-licensed
corpus. The following commands ran in the export, in this order, with Node
24.13.0 and the local SigMap 8.88.0 source archive SHA-256
`b1b01ecd26e1e3bf42b09a7dbcad0ff75499411bcced01c9d38a6d75cf16c870`:

```text
node /path/to/sigmap/gen-context.js
node /path/to/sigmap/gen-context.js ask 'Where is createStoreImpl declared?' --with-source
rg -n createStoreImpl .context/query-context.md
rg -n -C 3 createStoreImpl src/vanilla.ts
```

Generation succeeded after warning that three files with exports produced no
signatures, and wrote `.github/copilot-instructions.md`. The query reused that
generated state and ranked `src/vanilla.ts` fourth of five. SigMap reported
12 of 12 top symbols expanded and 1,388 of 5,736 budget tokens. Its retained
[expanded artifact](development-expanded.md) is 6,984 bytes, SHA-256
`eb9cd1744bbca1d503606395c5c48f6a4b588f520b2b3cb6b1fbe0563f9017f6`;
the third command returned exit 1, with no identifier match. The fourth
command returned exit 0 and showed the declaration on line 60 as well as a
use on line 100. Thus a bounded follow-up search in the discovered file
recovered the declaration that the native expansion omitted. The fallback
was selected for this development example after seeing its ranked file; it
is not a frozen, outcome-independent evaluation policy.

The prior local probe produced the same rank and omission. This fresh probe
starts with no `.context` directory; operating-system cache state is unknown.
The generated artifact includes a timestamp. No timings, portable token counts,
agent costs, provider costs, or factual answer quality were measured. The
reported SigMap token numbers are its own output. The archive digest identifies
the available local tool input; correspondence to the specified upstream
commit has not been independently verified.

A GitHub `ls-remote` attempt and an npm registry lookup failed with DNS
resolution errors. The local object store and SigMap archive made this single
probe possible offline. Full two-tool by two-question execution, frozen
outcome-independent drivers, source-byte grading, artifact and roster mutation
controls, two deterministic offline replays, and independent verification
remain outstanding. This file does not claim acceptance of the contract.
