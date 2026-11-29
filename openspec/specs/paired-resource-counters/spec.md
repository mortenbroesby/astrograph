# paired-resource-counters Specification

## Purpose

Record kernel scheduler and page-fault counts for the waited server process so developers can interpret source-graded cold and restarted retrieval measurements.

## Requirements

### Requirement: Attribute resource counts to the waited process

The benchmark SHALL record supported voluntary and involuntary context switches and minor and major page faults for the waited server, and SHALL report an explicit unknown for unavailable counts.

#### Scenario: A supported process exits

- **WHEN** wait4 returns a per-process resource record
- **THEN** the capture and replay retain four nonnegative integer counts where available, along with CPU, RSS and their process-lifetime scope

#### Scenario: Old, missing or incorrect measurements

- **WHEN** a report predates these counters, the collector was disabled, or the host lacks a counter
- **THEN** replay preserves its original quality verdict and reports the missing measure as unknown

#### Scenario: A pair contains a failed source grade or invalid counter

- **WHEN** the candidate returns incorrect evidence or a measured count violates its declared type or range
- **THEN** the appropriate pair is excluded or the record rejected, and the report preserves the reason without assigning a speed benefit
