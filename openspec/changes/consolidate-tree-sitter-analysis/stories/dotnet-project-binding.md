# Verify the eShop Catalog route destination

From the checkout's startup call at `src/Catalog.API/Program.cs:26`, identify and open the declaration that registers the catalog routes. The eShop revision is already pinned in the [discovery evidence](../../archive/2026-12-10-discover-dotnet-csharp-symbols/baseline.json). The declaration is at `src/Catalog.API/Apis/CatalogApi.cs:13`. The binding depends on the namespace import at `src/Catalog.API/GlobalUsings.cs:3`.

## Observed baseline

- The Catalog project built with .NET SDK 11.0.101. Marking only the destination declaration obsolete with an error produced CS0619 at the startup call. Replacing the global namespace import with an alias for the required `CatalogOptions` type produced CS1061 at the same unchanged call.
- On the same original eShop checkout, the SCIP index from `scip-dotnet` 0.2.14 joined the call to that declaration. Removing the namespace import removed the call occurrence for that symbol while leaving the declaration in the index. The official SCIP CLI decoded and confirmed both file paths and source positions.
- Astrograph's installed CLI and MCP can find the declaration. Direct callee lookup rejects C# input in the independent compiler fixture. jCodeMunch 1.108.501 found zero import-graph references for the eShop method. With SCIP imported, its `find_references` returned a compiler-verified row for `src/HybridApp/MauiProgram.cs`, which has no such call. This persisted with the SCIP root matching the indexed checkout exactly. This observation covers the tested operation and version.
- On a separate original fixture, Roslyn independently verified an extension's destination, a same-length retarget through a changed global import, a competing import that made the destination ambiguous, and the unrelated same-name extension on an integer receiver. CLI, MCP and jCodeMunch declaration discovery all returned the same three candidate files.

## Replay the project observation

In the pinned eShop checkout, restore `src/Catalog.API/Catalog.API.csproj` and build it with `dotnet build src/Catalog.API/Catalog.API.csproj --no-restore -p:OpenApiGenerateDocuments=false -m:1`. Repeat in disposable copies with the obsolete annotation (`error: true`) on the method and with the global import replaced by `global using CatalogOptions = eShop.Catalog.API.CatalogOptions;`.

Generate the comparison artifact with `scip-dotnet index src/Catalog.API/Catalog.API.csproj --working-directory "$PWD" --skip-dotnet-restore --output /tmp/catalog.scip` and decode it with `scip print --json /tmp/catalog.scip`. The two identifier spans in the original UTF-8 bytes are `748..761` at the call and `380..393` at the declaration. Match the raw SCIP symbol in both documents, then import the artifact into an isolated jCodeMunch index for the same checkout and query `find_references` for `MapCatalogApi`. Use a separate index and freshly generated artifact for the linked checkout's edit.

## Acceptance

- Return the exact current call and declaration evidence in the selected eShop project through CLI and MCP. Report an unresolved destination after the namespace import is removed and preserve the original linked checkout's result.
- Recheck the project context that controls the binding. An edit outside the two endpoint files can change their relationship even when both endpoint texts and coordinates are identical. Use the independent fixture to reject a same-name decoy, a stale destination or false ambiguity.
- Reopen each returned path and byte range through existing source retrieval. Fail the assertion if the call is attributed to another file ending in `Program.cs`, even when the external tool reports a verified result.
- Keep the comparison matched to the same source, selected project and edit. Record the compiler evidence, refresh requirements and measured public response bounds. Qualify compiler facts and their source identities before selecting how to bring them into the product.
