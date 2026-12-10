# source-range Specification

## Purpose

Retrieve exact current source by checkout-relative path and inclusive line range so a developer or agent can verify a citation through either public adapter.

## Requirements

### Requirement: Read exact lines of current source

The CLI and MCP SHALL resolve a checkout-relative file path and one-based inclusive line range against current source in the active checkout. A successful response SHALL report the path, requested line numbers, half-open UTF-8 byte offsets and the exact source slice, including its original line endings.

#### Scenario: Cite specific lines from a known path

- **GIVEN** a UTF-8 file with CRLF line endings and an unterminated final line
- **WHEN** a caller requests a valid line range through either adapter
- **THEN** the response coordinates and excerpt match the byte slice on disk, including the final line when requested

#### Scenario: Read after an edit in one of two worktrees

- **GIVEN** two linked worktrees contain the same relative file path
- **WHEN** the file is edited in one worktree and both receive the same request
- **THEN** each adapter returns the exact current bytes and offsets from its own worktree

### Requirement: Bound file access and responses

The operation SHALL enforce the shared source reader's path and file limits, the checkout's existing ignore rules, and the existing per-excerpt and serialized output limits. An unavailable file, invalid or out-of-file range, or oversized result SHALL report a defined failure without source content.

#### Scenario: Reject invalid or unavailable source

- **WHEN** the path escapes the checkout, crosses a symlink, is ignored or cannot be read as eligible source, or the requested range is zero, reversed or outside the file
- **THEN** the response reports the corresponding failure and exposes no source bytes

#### Scenario: Reject an excerpt that exceeds its budget

- **WHEN** the exact requested slice exceeds the source excerpt cap or its serialized success result exceeds the caller's budget
- **THEN** the operation returns a bounded failure without emitting a partial excerpt

### Requirement: Return verified connections for fully contained click handlers

A successful TSX range read SHALL return one source-ordered collection of independently verified connections for the fully contained click handlers it analyzes. Each CLI and MCP entry SHALL identify its handler, immutable receiver binding, active relative import and return with exact checkout-relative coordinates. The binding, import and return SHALL include exact source text.

#### Scenario: Cite the active Restart hook after an import retarget

- **GIVEN** independently labeled original and edited Restart ranges and identical return source at line 116 in active and inactive hook paths
- **WHEN** a caller reads original lines 96–150 and edited lines 105–155 through either adapter with a 4,000-byte budget
- **THEN** the exact requested excerpt remains available with a verified connection from its own Restart handler to the active return and no inactive destination
- **AND** a same-server request after retargeting reports the new current destination while a separate worktree still reports its own target

#### Scenario: Keep verified adjacent handlers independent

- **GIVEN** two eligible fully contained handlers with different current destinations, and a clipped or unsupported neighbor
- **WHEN** the range is read through either adapter
- **THEN** the two verified handlers retain their own exact coordinates and destinations in source order
- **AND** the clipped or unsupported neighbor appears only as part of the original excerpt

#### Scenario: Withhold a relationship when its ownership cannot be established

- **GIVEN** a clipped handler, an unsupported or mutated receiver, an unresolved import or source that changed during verification
- **WHEN** a caller reads the range
- **THEN** the response omits that connection and applies the existing range-read rules to the current source

#### Scenario: Bound optional handler analysis

- **GIVEN** more than six fully contained click attributes in the requested range
- **WHEN** the range is read through either adapter
- **THEN** the response considers at most the first six attributes in source order for optional connections and preserves the exact requested source

#### Scenario: Preserve the range at its earlier budget

- **GIVEN** independently verified connections and a budget that fits only part of their connected evidence
- **WHEN** the range is read through either adapter
- **THEN** the response preserves the exact original range and a deterministic source-ordered prefix of whole connections within the budget
- **AND** a budget that fits only the original response returns that response unchanged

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

### Requirement: Suggest an exact retry after a serialized source budget rejection

When an otherwise valid exact range is rejected by the serialized response limit, the adapter SHALL return the longest nonempty whole-line prefix from the requested start that can succeed within the same adapter's budget. The rejection SHALL preserve its reason and withhold source and optional handler evidence.

#### Scenario: Recover from an adapter-specific serialized rejection

- **GIVEN** an eligible source range whose raw bytes fit the source excerpt limit and whose serialized result exceeds the requested budget
- **WHEN** CLI or MCP rejects the request
- **THEN** the returned retry coordinates reflect that adapter's encoded size and the next request returns the exact current prefix under the same limit
- **AND** extending the suggested prefix by one line fails at that limit

#### Scenario: Omit coordinates when the first line cannot fit

- **WHEN** no complete line at the requested start fits the serialized source budget
- **THEN** the rejection exposes no retry range or source

#### Scenario: Preserve successful source and verified relationships

- **WHEN** the original request fits the applicable serialized budget
- **THEN** the response retains its exact range and applicable verified handler evidence

### Requirement: Show the verified implementation of a directly called returned member

When a verified handler directly calls a static member of its verified factory receiver, Astrograph SHALL supply an optional exact declaration target if the active returned property resolves to one local function declaration. The target SHALL identify the member, the declared name, the checkout-relative path and exact source coordinates.

#### Scenario: Open the function called by Restart

- **GIVEN** independently traced original and retargeted Restart variants with the same returned member name
- **WHEN** a caller reads the range containing the Restart click handler
- **THEN** the target identifies the actual declaration in its active hook and allows the caller to reopen the exact definition
- **AND** the existing call hierarchy can verify the supported `release` edge when supplied the exact active function identity

#### Scenario: Withhold an unverified target

- **GIVEN** the member is computed, its returned reference is ambiguous or has been reassigned, or the handler only reads the member
- **WHEN** a caller reads its source range
- **THEN** it receives no guessed declaration target

#### Scenario: Preserve the existing handler connection under a tight budget

- **WHEN** a budget fits the previous exact connection but cannot also carry the member target
- **THEN** the adapter retains the exact source and previous connection within the output limit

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

### Requirement: Cite the complete static control already covered by a verified source read

A CLI or MCP source-range response SHALL offer an optional copyable checkout-relative citation covering the source lines of a supported static button and its verified handler when the complete element is in the delivered excerpt and the citation covers additional source lines compared with the handler citation. It SHALL retain the existing exact handler citation and omit the additional label before dropping previously fitting response evidence.

#### Scenario: The button label is on a different line from the verified handler

- **WHEN** a range read includes the full static button and a verified handler link
- **THEN** the control citation covers the labelled button and handler lines of that same JSX element in the active checkout

#### Scenario: The control cannot be attributed or the response lacks room

- **WHEN** the label or handler is ambiguous, the element is outside the returned excerpt or the additional citation does not fit
- **THEN** Astrograph omits the additional control citation and retains the previously fitting source and relationship evidence

### Requirement: Preserve exact handler member evidence through a supported optional nested call

A verified handler with one directly called returned member SHALL retain that member's exact current declaration selection when a following optional static nested member call uses the same verified unwritten receiver. The selection SHALL preserve existing source-coordinate and response limits.

#### Scenario: An optional canvas focus follows a verified direct command

- **GIVEN** the current handler directly invokes one verified returned member and then optionally calls a static nested member through the same receiver
- **WHEN** a caller reads the supported current handler range
- **THEN** the CLI and MCP return the verified direct member's exact selection when it fits
- **AND** the additional optional nested call does not receive unverified destination evidence
