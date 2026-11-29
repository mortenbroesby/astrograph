## ADDED Requirements

### Requirement: Discover and dispatch supported offline benchmark operations

The common benchmark command SHALL list and execute the merged offline comparison and study workflows, preserve the underlying evidence and status codes, and report accurate prerequisites and current schema versions.

#### Scenario: A developer replays a study from another working directory

- **WHEN** the developer runs the command by absolute path with a checkout-independent operation and a supported relative input argument
- **THEN** the result matches direct execution and relative input paths use the caller's working directory

#### Scenario: A required tokenizer is unavailable

- **WHEN** the caller requests discovery or help in a standard Python environment
- **THEN** the operation and optional tokenizer requirement are visible without initializing the tokenizer or contacting a provider

#### Scenario: An input fails its original quality checks

- **WHEN** an underlying scorer rejects a malformed or wrong-source input
- **THEN** dispatch preserves the rejection without changing the source oracle
