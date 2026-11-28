# Function lookup

Proposed first milestone: given a local repository and an exact TypeScript function name, return each matching named function declaration with its repository-relative path, location, and source excerpt.

Two declarations with the same name should produce two distinguishable matches. A name with no matching declaration should produce an empty result. The command syntax and MCP tool schema are open.

### Requirement for reading a selected declaration

A selected read MUST validate its handle against the current source bytes.

#### Scenario: An edit invalidates the selected handle

**GIVEN** discovery returned a handle for a declaration in the current checkout, **WHEN** the file changes before the caller reads the handle, **THEN** the read reports stale evidence. A fresh lookup can select the edited declaration.

#### Scenario: The selected source is current

**GIVEN** two files contain declarations with the same name, **WHEN** the caller reads the handle for the second declaration and its source is current, **THEN** it receives that declaration’s exact bytes and location in the second file.
