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
