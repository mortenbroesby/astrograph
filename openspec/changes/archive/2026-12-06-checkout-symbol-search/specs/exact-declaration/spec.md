## ADDED Requirements

### Requirement: Search for an exact symbol name across the checkout

CLI and MCP SHALL provide case-sensitive exact-name search over the supported TypeScript declaration subset. They SHALL return distinct declarations with deterministic checkout-relative source locations and apply the requested scope and existing source eligibility. The response SHALL disclose omissions due to row, byte or source limits. A bounded response SHALL distinguish incomplete coverage from a verified unique match.

#### Scenario: Choose between same-named definitions

- **GIVEN** two eligible TypeScript files declare the same name and another file only calls it
- **WHEN** a developer searches by exact name without supplying a file
- **THEN** both adapters identify both declarations, omit the call site and allow each location to be opened as current source

#### Scenario: Preserve ambiguity under a limit

- **GIVEN** two matching declarations and a limit that permits only one result
- **WHEN** either adapter returns a single row
- **THEN** the response discloses an omitted match

#### Scenario: Refresh a renamed declaration

- **GIVEN** linked checkouts with two matching declarations
- **WHEN** one declaration is renamed in one checkout
- **THEN** the new search excludes that match in the edited checkout and still finds it in the unchanged checkout
