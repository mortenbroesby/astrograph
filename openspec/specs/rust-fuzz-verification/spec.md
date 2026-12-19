# rust-fuzz-verification Specification

## Purpose

Make configuration and source range regressions reproducible with bounded synthetic inputs while preserving stable builds.

## Requirements

### Requirement: Bounded Rust regression checks
The harness SHALL exercise production configuration and range decisions on original bounded inputs without changing stable builds.

#### Scenario: Configuration validity
- **WHEN** a strict configuration or malformed input is supplied to the in-memory reader
- **THEN** the target checks both supported acceptance and rejection of invalid input

#### Scenario: Source coordinates
- **WHEN** an input selects lines containing multibyte characters or CRLF
- **THEN** the target independently verifies exact byte endpoints and text or the applicable rejection and retry

#### Scenario: Failure replay
- **WHEN** a disposable copy shifts a byte endpoint
- **THEN** replay identifies the coordinate mismatch and the unchanged build passes on the same bytes
