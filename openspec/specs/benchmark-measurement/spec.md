# benchmark-measurement Specification

## Purpose

Reproduce historical retrieval and client trial verdicts from pinned evidence and measure cost per grounded success across all attempts.

## Requirements

### Requirement: Replay frozen attempts offline

The harness SHALL verify pinned inputs and emit an explicitly versioned record for every attempt using the historical scoring rubric.

#### Scenario: Replay from a fresh checkout

- **WHEN** a reviewer replays the two pinned artifacts twice without agent credentials
- **THEN** the output reproduces the same trial identities, evidence verdicts, provenance, failure reasons and measurement boundaries both times

#### Scenario: Wrong source

- **WHEN** a source digest differs from its pin
- **THEN** replay exits unsuccessfully and identifies the invalid input

### Requirement: Measure cost across attempted sessions

The report SHALL include failed attempts in the numerator, retain original usage and compute rates only for groups with comparable measurement boundaries and complete relevant counters.

#### Scenario: Two failures in three trials

- **WHEN** one of three sessions for a client and task passes
- **THEN** seconds per grounded success equals the sum of all three measured durations

#### Scenario: Missing evidence for a rate

- **WHEN** the group has zero grounded successes or one attempt lacks a required measurement
- **THEN** the affected rate is null and the report retains attempted and grounded counts

#### Scenario: Provider subsets

- **WHEN** cached input or reasoning output is included in a provider total
- **THEN** the normalized token total counts each token once and exposes available subset counters separately

### Requirement: Replay workspace repair controls

The benchmark SHALL verify the pinned fixture and independently frozen repair prompt, expected behavior, and current-source labels. It SHALL replay trusted synthetic controls offline and report behavior, changed-file scope, and source evidence for each case.

#### Scenario: Equivalent valid repairs

- **WHEN** the current public pricing implementation uses either of the two frozen ceiling repairs
- **THEN** the public path rounds positive fractional quantities upward and preserves integers, the direct consumer retains its original behavior, and the control passes with exact current caller, export, target and direct binding evidence

#### Scenario: Plausible incorrect repairs

- **WHEN** a frozen control uses nearest rounding, adds one to the floor, changes only the former destination, or changes both destinations
- **THEN** the replay reports the corresponding behavior or changed-file failure and preserves each rejected control in its result

#### Scenario: Stale source evidence

- **WHEN** supplied facts omit a required source range or point to the former target or another snapshot
- **THEN** the replay rejects the evidence even if the executable control returns the expected pricing result

#### Scenario: Repeat offline

- **WHEN** a reviewer replays the retained control evidence twice in a read-only checkout without starting Node or creating temporary storage
- **THEN** both runs report the same control identities, judgments, and failure reasons as the executable verification

#### Scenario: Executable verification on a supported Node version

- **WHEN** CI runs the trusted controls on a supported installed Node version
- **THEN** it records the actual runtime and reproduces the frozen behavioral outcomes and verdicts
