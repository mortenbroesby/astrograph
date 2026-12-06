## ADDED Requirements

### Requirement: Browse current declarations in a known directory

Astrograph SHALL provide equivalent bounded CLI and MCP outlines for a literal eligible directory in the active checkout, including the checkout root. The outline SHALL return only supported declarations from that subtree with checkout-relative path, name, kind, applicable owner and exact current source coordinates.

#### Scenario: Choose between same-named definitions in a mixed-language directory

- **GIVEN** two eligible JS/TS and Python files with same-named declarations under an eligible directory and an unrelated same-named declaration outside it
- **WHEN** a caller outlines the directory
- **THEN** the result lists both in-scope declarations separately and each row opens its own exact source

#### Scenario: Report an incomplete outline within the request bounds

- **GIVEN** a subtree with more eligible entries, source files, declarations or body bytes than the operation can process or return
- **WHEN** a caller requests its outline
- **THEN** the result retains whole rows in deterministic order and reports partial coverage within the requested response bound

#### Scenario: Preserve isolation and freshness

- **GIVEN** two linked checkouts with different current source and an ignored file or a link outside the checkout
- **WHEN** callers outline the same relative directory
- **THEN** each result reflects its own live source and neither exposes ignored or escaping source
