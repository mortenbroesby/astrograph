# file-outline Specification

## Purpose

Orient within a known checkout-relative JS/TS or Python file by choosing a supported declaration from a bounded outline and opening current source at its reported coordinates.

## Requirements

### Requirement: Orient within a known source file

The CLI and MCP SHALL accept a literal checkout-relative source path and return a bounded, source-ordered outline of supported top-level functions and classes and direct named class methods. Named top-level JS, JSX, TS and TSX classes SHALL also expose direct callable fields as method rows. Supported JavaScript, TypeScript and Python rows SHALL identify declaration name, kind, exact coordinates and owning class when applicable.

#### Scenario: Choose a declaration and open its source

- **GIVEN** a supported file with more than one declaration and a known path
- **WHEN** a caller outlines the file through either public adapter and opens a row using the source range reader
- **THEN** the outline identifies the independently labelled declaration and parent and the range returns current source at its reported coordinates

#### Scenario: Distinguish same-name methods after an edit

- **GIVEN** two class methods with the same name in one file and a second linked worktree containing an earlier version of that file
- **WHEN** a caller renames or shifts one method and outlines the path again in both checkouts
- **THEN** the method stays associated with its own class and each result cites the current coordinates of its own checkout

#### Scenario: Find a handler assigned to a class field

- **GIVEN** two named classes with same-name identifier fields initialized by a direct arrow or function expression, possibly inside transparent syntax wrappers
- **WHEN** a caller outlines the file and searches for the handler cold or from prepared data
- **THEN** the outline identifies each class and search returns each field at its original source location
- **AND** selections refuse stale source after a same-size edit

#### Scenario: Exclude incidental callbacks

- **GIVEN** class data fields, dynamic keys and initializers containing callbacks inside calls, objects or conditional expressions
- **WHEN** a caller requests those field names
- **THEN** the engine does not promote them to callable declarations

### Requirement: Report file and outline coverage

Both adapters SHALL use existing source eligibility checks, preserve deterministic complete rows within the result and byte bounds, and explicitly report whether the outline is partial. Unavailable, unsupported or unparsable input SHALL be distinguishable from a supported file with zero declarations.

#### Scenario: Bound a long outline

- **GIVEN** an eligible source file with more declarations than the requested budget can serialize
- **WHEN** a caller requests an outline
- **THEN** the result stays within the budget, returns only whole entries in source order and reports the partial coverage

#### Scenario: Reject unavailable and unsupported input

- **GIVEN** a missing, ignored, escaping, ineligible or syntactically invalid source path
- **WHEN** a caller requests an outline
- **THEN** the response reports the relevant unavailable, unsupported or unresolved status without fabricated declarations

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

### Requirement: Browse the layout of a checkout directory

Astrograph SHALL provide an explicit layout view of a literal checkout-relative directory through CLI and MCP. It SHALL show each visible immediate regular file and directory with at least one visible descendant regular file. Paths SHALL be exact checkout-relative paths. Counts SHALL reflect the same ignore and containment rules as the directory walk.

#### Scenario: An agent opens a mixed-language checkout

- **WHEN** a client requests the layout of the checkout root
- **THEN** the result provides ordered visible root-file and directory rows with complete descendant counts, including subtrees that have no supported declaration rows

#### Scenario: A linked checkout moves a source directory

- **WHEN** one linked checkout moves a directory and an agent requests the layout of both checkout roots
- **THEN** each result reflects its own live paths and counts

#### Scenario: Traversal or result bounds apply

- **WHEN** traversal or response limits prevent full layout delivery
- **THEN** the result distinguishes an incomplete walk from omitted response rows, and makes incompleteness explicit
