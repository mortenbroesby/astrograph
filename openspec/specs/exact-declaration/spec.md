# exact-declaration Specification

## Purpose

Retrieve the exact current definition of a named declaration from a known literal file. This gives coding agents a source citation and a starting point for related code navigation.

## Requirements

### Requirement: Resolve an exact declaration in a known file

The CLI and MCP SHALL resolve a case-sensitive declared name in a literal checkout-relative path against current supported source. Successful results SHALL identify the declaration with the checkout-relative path, inclusive lines, half-open UTF-8 byte offsets and exact current source. Existing source access, coverage and response bounds SHALL apply.

#### Scenario: Retrieve a declaration from a literal route filename

- **GIVEN** `[id].ts` and `i.ts` both declare `load` and another eligible source file only mentions `load`
- **WHEN** a caller requests `load` from the literal path `[id].ts` through each adapter
- **THEN** both adapters return only the declaration in `[id].ts` with its exact current source coordinates and bytes

#### Scenario: Report multiple matching declarations

- **GIVEN** a supported readable file contains multiple declarations with the same requested name in different scopes
- **WHEN** a caller looks up that name in that file
- **THEN** each adapter reports multiple matches explicitly, and any returned source is bounded and tied to the exact declarations

#### Scenario: Resolve from the current worktree after an edit

- **GIVEN** two linked worktrees contain the same supported file
- **WHEN** the declaration in one checkout moves or is renamed and the lookup is repeated
- **THEN** each adapter returns current information from the requested checkout, including a complete miss for the old name after a supported rename

#### Scenario: Distinguish an unavailable source from a complete miss

- **GIVEN** an inaccessible, unsupported or unparsable file and a readable supported file with no matching declaration
- **WHEN** a caller requests the same name from each file
- **THEN** each adapter distinguishes unresolved coverage from a complete miss and omits invented source
