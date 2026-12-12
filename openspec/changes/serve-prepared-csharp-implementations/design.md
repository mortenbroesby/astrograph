## Evidence and scope

The original eShop Catalog.API preparation is sealed at source revision
f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd. The public SCIP schema records
implementation edges on the implementing symbol. Lookup starts at the
interface and follows the inverse edge. [SCIP v0.10.0 schema](https://github.com/scip-code/scip/blob/v0.10.0/scip.proto)

The supported relationship is one explicitly listed class-to-interface
edge inside one prepared project. A matching name alone cannot qualify.
An inherited implementation remains a separate hierarchy question.

## Decisions

- Add a dedicated find-implementations operation across CLI and MCP.
  Select the exact interface by checkout-relative path and typed name.
  Require one current interface declaration and one exact definition
  occurrence with the same compiler type identity. A path and name
  ambiguity returns an explicit unresolved outcome.
- Reuse the existing preparation validation, SCIP decoder, sealed source
  snapshots, UTF-16 conversion, exact range construction and freshness
  checks. The lookup must neither execute a build nor alter the snapshot.
- Reverse the prepared implementation relationships by full SCIP symbol
  identity. Return only eligible current class declarations with an exact
  compiler occurrence of the selected interface in the class's explicit
  base list. An edge without reopenable source or a verifiable direct base
  occurrence remains partial or unresolved.
- Preserve exact existing reference results and ordinary source behavior.
  Apply the existing response budget and deterministic complete-row limits
  to both adapters. Under a tight budget, report the omission without
  returning truncated source coordinates. Add one model-visible MCP
  capability and preserve the schemas of the existing tools.

## Qualification

Use the original sealed Catalog.API fixture and exact source labels.
Expect only the direct CatalogAI class and the ICatalogAI occurrence in
its base list for the selected interface. Compare the same tracked files
with the existing jCodeMunch implementation lookup.

Build a compact positive and negative control in the existing prepared
compiler fixture pattern. Include an unrelated same-name interface or
class and a subclass without an explicit base-list reference. Exercise
reversed relationships, ambiguous declaration identity, invalid ranges,
and a same-line Unicode or CRLF case. Use the existing linked snapshots to
reject copied preparations and source edits. A fresh preparation that
removes the direct implementation must yield no exact positive edge.
