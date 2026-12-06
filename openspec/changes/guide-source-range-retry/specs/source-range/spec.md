## ADDED Requirements

### Requirement: Suggest a valid prefix after an eligible range rejection

For an eligible request rejected at EOF or the excerpt limit, both adapters SHALL return the longest nonempty prefix of whole lines from the requested start as retry coordinates. The bounded rejection SHALL contain status, reason, and available retry coordinates from the active checkout.

#### Scenario: Recover from an end line past EOF

- **GIVEN** the 117-line original flight hook and an otherwise valid read beginning at line one and ending beyond EOF
- **WHEN** CLI or MCP rejects the request
- **THEN** it reports retry lines one through 117 without source text and the suggested request returns the exact current bytes under the recorded budget

#### Scenario: Recover from an excerpt-size rejection

- **GIVEN** an eligible source request whose full slice exceeds the source excerpt limit and whose first requested line fits
- **WHEN** either adapter rejects the request
- **THEN** it names the largest prefix of complete lines that fits the excerpt limit and reports no partial source payload

#### Scenario: Recheck a changed worktree

- **GIVEN** two checkout snapshots whose eligible files differ in line count after an edit, including UTF-8 bytes and CRLF endings
- **WHEN** the same running server rejects an overshooting request in the edited checkout
- **THEN** the hint reflects the edited file, and the separate server retains its original line bound

#### Scenario: Omit coordinates when no eligible prefix exists

- **GIVEN** an unavailable path, an invalid range, a start past EOF, or a request whose first selected line exceeds the excerpt limit
- **WHEN** either adapter rejects the request
- **THEN** it returns the corresponding failure with no retry coordinates or source payload
