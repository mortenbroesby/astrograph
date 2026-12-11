## 1. Prepare and validate the project evidence

- [x] Freeze the original and edited eShop artifact inputs plus a reproducible synthetic fixture with same-name, ambiguity and same-line Unicode cases.
- [x] Validate an explicitly selected preparation and its current checkout, project, source membership and artifact digest. Exercise a copied artifact, a changed import, an added source file and incomplete provenance.

## 2. Open the C# reference through normal tools

- [x] Resolve the selected declaration and its references using the official SCIP bindings and exact current source. Reuse shared response and source bounds.
- [x] Replay CLI and MCP on original and edited eShop with an independently checked compiler target. Check stale, reprepared and unaffected sibling results, exact bytes and tight bounds. Preserve the frontend regressions.
- [x] Compare the targeted jCodeMunch reference operation and record the actual preparation and refresh steps.

## 3. Verify and integrate

- [x] Obtain independent exact-head verification with a negative control and required CI.
- [x] Merge, install and replay the eShop workflow. Update the parent story and parity inventory with the observed results.

## Installed delivery

[PR #642](https://github.com/mortenbroesby/astrograph/pull/642) merged at `b04e46dbe7f4096663702a9873cccfeb6787a050`.
The [exact hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/48683156235) and independent review receipt `d0850f83` passed.
A locked install from the merged revision returned the eShop startup call on
both public adapters. The original, tight-budget, stale, freshly prepared
edit and untouched sibling cases returned 1, 0, 0, 0 and 1 references
respectively. Both adapters reopened every labeled line after each lookup.
The successful result used 554 CLI wire bytes and
657 MCP result bytes. With a 320-byte cap both adapters
reported partial coverage in 218 and 277
bytes respectively.

The two eShop artifacts were produced with the same immutable restored
project image, with the verified indexer package baked into the image.
Each capture matched all 1,111 source-file digests before and after the
indexing run. Both adapters rejected networked, mounted or privileged
contexts and a working directory that disagreed with the artifact root.

The external import replay retargeted the call from `CatalogOne.cs`
to `CatalogTwo.cs`, after rejecting the stale preparation. The
[original qualification fixture](compiler-qualification-fixture.json)
reproduces the same-line Unicode, unrelated receiver and ambiguous import
controls. Reconstruct the UTF-8 files from `base_files`, apply the selected
case's `replace_files` and verify their hashes before restoring and producing
the project artifact with the pinned compiler indexer. A fresh ambiguous
project reported partial coverage and no startup edge to either candidate.

The tested jCodeMunch 1.108.501 reference lookup on the original eShop
checkout attributed the SCIP occurrence to `src/HybridApp/MauiProgram.cs`.
The compiler and the installed Astrograph replay independently identify
`src/Catalog.API/Program.cs:26`. This comparison covers the scoped
reference operation and prepared artifact. The merged binary matched 31 frozen MCP
stdio observations, passed the selected-source MCP replay in scan and
persistent modes, and passed bounded C# declaration checks in CLI and MCP.
