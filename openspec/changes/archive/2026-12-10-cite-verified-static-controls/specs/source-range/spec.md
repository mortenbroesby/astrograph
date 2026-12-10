## ADDED Requirements

### Requirement: Cite the complete static control already covered by a verified source read

A CLI or MCP source-range response SHALL offer an optional copyable checkout-relative citation covering the source lines of a supported static button and its verified handler when the complete element is in the delivered excerpt and the citation covers additional source lines compared with the handler citation. It SHALL retain the existing exact handler citation and omit the additional label before dropping previously fitting response evidence.

#### Scenario: The button label is on a different line from the verified handler

- **WHEN** a range read includes the full static button and a verified handler link
- **THEN** the control citation covers the labelled button and handler lines of that same JSX element in the active checkout

#### Scenario: The control cannot be attributed or the response lacks room

- **WHEN** the label or handler is ambiguous, the element is outside the returned excerpt or the additional citation does not fit
- **THEN** Astrograph omits the additional control citation and retains the previously fitting source and relationship evidence
