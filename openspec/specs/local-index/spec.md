# local-index Specification

## Purpose

Allow local coding clients to reuse derived source records across sessions while each worktree supplies its current file membership, contents and citations.

## Requirements

### Requirement: Reuse across clients

The server SHALL automatically reuse compatible derived records in a user-local cache outside the repository when indexing is enabled. Its checkout membership SHALL reflect the selected worktree and current ignore rules. Session handles SHALL remain private to their issuing process.

#### Scenario: Fresh process searches unchanged files

- **WHEN** a second server searches the same unchanged worktree
- **THEN** compatible indexed declarations are reused without reparsing unchanged files and returned evidence matches a live scan

### Requirement: Live source identity

The server SHALL account for current file contents, grammar and index format before reusing records. It SHALL preserve scan ordering, coverage reporting, byte ranges and budgets.

#### Scenario: Same-size edit with restored timestamp

- **WHEN** a declaration changes without a file length or timestamp change
- **THEN** a fresh search returns the updated live evidence and an old handle for the previous contents is stale

#### Scenario: Dirty sibling worktree

- **WHEN** linked worktrees contain different uncommitted contents at the same path
- **THEN** each client receives only evidence matching its selected checkout

### Requirement: Disposable storage

The server SHALL safely recover from missing, unwritable, corrupt or incompatible storage. Concurrent writers and interrupted refreshes SHALL never publish incomplete index state as a complete result.

#### Scenario: Interrupted update

- **WHEN** a process terminates while updating the index
- **THEN** the next search rebuilds or uses a live scan and reports actual source coverage
