## ADDED Requirements

### Requirement: Show exact citation destinations for verified handler links

CLI and MCP range responses SHALL provide optional copyable source citations for retained verified handler endpoints when their serialized byte budget permits. Each citation SHALL identify the endpoint's exact current checkout-relative path and inclusive source lines. The renderer SHALL preserve the previous bounded source and relationship evidence and prefer return citations if the full label set would exceed the available budget.

#### Scenario: Cite the verified active hook and declaration

- **GIVEN** independently traced original and retargeted Restart checkouts with byte-identical return text in the active and inactive hook paths
- **WHEN** a caller reads the verified Restart handler through either adapter with enough budget
- **THEN** the citations include the exact handler, local binding, import, active return, and any retained member declaration
- **AND** the citations exclude inactive or unverified endpoints

#### Scenario: Keep verified evidence at its earlier byte cap

- **GIVEN** an exact source response and two retained verified handler links
- **WHEN** the adapter has room for only the return citations
- **THEN** the response retains the earlier source and both connections and includes only their exact return citations
- **AND** at the previous exact response cap it returns the prior evidence without added labels
