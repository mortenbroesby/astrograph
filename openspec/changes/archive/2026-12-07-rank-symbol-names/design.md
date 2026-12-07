## Current behavior

The frozen fixture has two same-name TypeScript definitions, a distinct nearby TypeScript symbol, a call site, a Python class method and an ineligible nested Python function. The exact-name controls return two TypeScript definitions and one Python method with owner `InvoiceFactory`. Both adapters return zero declaration hits for the partial and split-word query. The fixture records exact bytes independently of either adapter.

## Approach

Route `mode: symbols` through the existing declaration discovery path. Reuse its eligibility, parsing, coverage, cache validation and current-source reads. The exact path may skip collecting spans when the full name is absent. Ranked mode must still extract the same candidates when the cache is cold. Preserve existing exact-name and lexical behavior through their current modes.

Rank case-sensitive exact names first. For other results, compare case-normalized identifier words across camelCase and snake_case. Prefer whole-word matches over word prefixes and require all query words in order. Resolve equal scores by checkout-relative path and start byte. Each returned result opens the selected declaration's original source and includes the owner when the existing extraction provides it. Return complete rows under the existing adapter budget. Disclose omissions and incomplete search coverage distinctly.

Keep candidate retention bounded by the requested result count. Reuse existing tokenization where it fits. The lockfile already includes `heck` through the CLI stack. A direct reference is an option if it eliminates custom identifier splitting and preserves the locked version.

## Verification

Use the labelled fixture without changing ranking expectations during implementation. Cover exact and partial queries, equal-score ordering, the Python class owner, the two non-declaration controls and the nested function. Open the selected source after an edit in one linked checkout and keep the original checkout stable. Check cold and warm cache results, row and byte omissions, malformed-source coverage, and a negative replay that rejects a wrong owner or shifted byte range. Run the existing public adapter and exact-declaration checks and repeat the source replay after merge.
