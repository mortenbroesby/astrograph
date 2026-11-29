# paired-resource-measurement Specification

## Purpose

Compare the latency and process resources of two release binaries on equivalent retrieval journeys, and verify that each response still cites the current source.

## Requirements

### Requirement: Pair comparable graded release journeys

The harness SHALL compare two pinned release binaries under equal workload and cache settings with alternated pair order, identifiable measurement boundaries, fresh isolation and the frozen source oracle.

#### Scenario: Ranked evidence after an edit

- **WHEN** the same-size edit preserves mtime and the candidate returns a stale excerpt or omits expected coverage
- **THEN** grading rejects that journey, retains the failure and prevents accepting a performance improvement

#### Scenario: Live follow-up and restart

- **WHEN** a grader verifies the initial, follow-up, restarted and post-edit results
- **THEN** the report distinguishes launch through usable evidence, live request time, restart with persistent cache, post-edit request and shutdown, each with explicit units

### Requirement: Attribute supported costs and preserve uncertainty

The harness SHALL retain raw ordered pairs, evidence verdicts, collector scope, unit conversions, missing reasons and instrumentation control results.

#### Scenario: Incomplete collection

- **WHEN** a process times out or a resource counter is unavailable
- **THEN** the report preserves completed observations, marks the missing counter null, and lists the incomplete pair

#### Scenario: Measuring observer overhead

- **WHEN** the same release runs in both conditions with the collector enabled in one
- **THEN** the report compares equivalent graded outcomes and paired timing deltas with host and cache state available to the reviewer
