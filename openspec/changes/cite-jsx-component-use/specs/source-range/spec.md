## MODIFIED Requirements

### Requirement: Cite the complete static control already covered by a verified source read

CLI and MCP source-range responses SHALL offer an optional checkout-relative citation for a complete intrinsic button or simple named JSX component with direct static text and a verified handler in the delivered excerpt. The control citation SHALL cover more lines than the handler citation. Adding it SHALL preserve previously fitting evidence.

#### Scenario: The button label is on a different line from the verified handler

- **WHEN** a range read includes the full intrinsic button with static text and a verified handler link
- **THEN** the control citation covers the labelled button and handler lines of that same JSX element in the active checkout

#### Scenario: The verified handler is on a named JSX component

- **WHEN** a range read includes the full simple named JSX element, direct static text and its verified handler
- **THEN** the control citation covers the label and handler of that exact element without asserting runtime rendering or forwarding semantics

#### Scenario: The control cannot be attributed or the response lacks room

- **WHEN** the label or handler is ambiguous, the element is outside the returned excerpt or the additional citation does not fit
- **THEN** Astrograph omits the additional control citation and retains the previously fitting source and relationship evidence
