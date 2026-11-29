# benchmark-entrypoint Specification

## Purpose

Give developers one command for listing, running, replaying and comparing the supported benchmark workflows.

## Requirements

### Requirement: Discover and run supported benchmark tasks

The harness SHALL provide a documented, provider-free catalogue and a common entrypoint for execution, replay and comparison of compatible workloads.

#### Scenario: Inspect available tasks offline

- **WHEN** a developer lists tasks or asks for help without a configured client
- **THEN** the catalogue identifies supported operations, inputs and live-client requirements without launching an evaluation

#### Scenario: Reproduce a native or deterministic workflow

- **WHEN** a caller selects a supported deterministic or native workflow
- **THEN** the existing runner receives the intended arguments and the caller receives its output and exit status

### Requirement: Preserve evidence compatibility

The common entrypoint SHALL preserve historical results and fail explicitly for unknown or incompatible operations.

#### Scenario: Reject changed evidence

- **WHEN** a comparison loses a previously grounded pass or omits a scheduled attempt
- **THEN** the shared entrypoint preserves the existing decision and distinct rejection or incomparability exit code

#### Scenario: Replay without a provider

- **WHEN** the caller selects offline replay of a previously captured public record
- **THEN** replay recomputes the owning suite's result without rerunning the native client
