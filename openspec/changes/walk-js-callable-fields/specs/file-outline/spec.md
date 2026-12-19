## MODIFIED Requirements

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
