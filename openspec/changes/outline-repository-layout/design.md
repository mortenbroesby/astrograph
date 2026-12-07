## Context

The public directory outline accepts a literal checkout-relative directory and applies the shared bounded, ignore-aware walker. It projects the discovered paths to supported declaration rows. A checkout layout can use the same validated paths to select a narrower outline, list the root manifests, or open a known file.

## Decisions

Expose an explicit layout view on the existing operation and keep its declaration view as the default. Group accepted regular files by the first path component below the requested directory. Directory rows include the count of accepted descendant files. File rows preserve the exact checkout-relative path. Count only paths that passed the same visibility and containment rules.

Use stable path sorting before applying the existing row and wire limits. Distinguish omitted rows from an incomplete directory walk, and return no authoritative totals for an incomplete walk. Preserve the existing traversal bound and actionable narrower-directory response.

## Verification

Frozen inputs list exact visible file paths and ignored controls independently. Exercise root and nested layout, all data through both adapters, relative paths after a rename in one linked checkout, and exclusion of ignored directories and escaping symlinks. Verify result caps and traversal partial coverage. Keep the current declaration tests and unrelated native protocol observations exact.
