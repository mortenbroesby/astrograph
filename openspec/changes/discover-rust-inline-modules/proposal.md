## Why

[The walker test in #962](https://github.com/mortenbroesby/astrograph/issues/962) is invisible to declaration lookup because it lives in an inline test module. Developers need to find test and implementation bodies by name.

## What Changes

- Open inline Rust module bodies during bounded declaration discovery.
- Attach the immediate module owner to direct functions, structs and enums. Preserve closer method and local function owners.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `declaration-language-support` includes the supported Rust items in inline modules.

## Impact

Rust outlines, exact lookup, search, selections and prepared records may include additional results. No cross-file module resolution or new surface is needed.
