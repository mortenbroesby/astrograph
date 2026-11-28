## ADDED Requirements

### Requirement: Compare equivalent retrieval work

A dependency trial MUST identify the input revision, query, toolchain, build profile, enabled features, measured boundary and correctness oracle. It MUST disclose partial coverage and separate local timing from agent outcome measurements.

#### Scenario: Repeat a query through an existing server

- **WHEN** the baseline searches the pinned fixture in a live process
- **THEN** the benchmark checks the expected path, byte range, line range, exact excerpt and complete coverage before accepting a timing result

#### Scenario: Measure startup

- **WHEN** a trial includes process startup and the first search
- **THEN** its results are recorded separately from repeated requests in a running process and disclose the filesystem cache conditions

### Requirement: Promote a parser or walker with evidence

A production dependency MUST preserve source identity, worktree isolation and bounded output on shared fixtures. A syntax-aware trial MUST distinguish declarations with the same name and leave ambiguous cross-file relationships unresolved.

#### Scenario: Select between retrieval methods

- **WHEN** ranking or syntax extraction is proposed for adoption
- **THEN** compare held-out evidence coverage at a fixed byte budget and tokens and time at matched passing answer quality, recording incomplete answers and non-adoption

#### Scenario: A walker encounters unreadable source

- **WHEN** a trial cannot enumerate or verify eligible source
- **THEN** the disposition distinguishes partial coverage or discovery failure from a complete empty result
