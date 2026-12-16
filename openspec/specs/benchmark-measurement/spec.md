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

### Requirement: Compare independently defined developer actions

The comparison SHALL bind each action to independently reviewed fixture
labels, permitted inputs, pinned installed versions and public documentation,
process history, effective configuration, numeric budgets and a falsifiable
prediction before measuring either tool. It SHALL retain the complete cost
to the first correct current answer or agreed budget exhaustion, including
failures and recovery.

#### Scenario: A named operation is missing

- **GIVEN** one tool lacks a direct equivalent of the other's command
- **WHEN** another permitted route can produce the same evidence
- **THEN** evaluate that route under the same limits before assigning a verdict
- **AND** keep operation availability separate from correctness and speed

#### Scenario: An index verifies stale content

- **GIVEN** a same-size edit whose timestamp was restored
- **WHEN** a verified excerpt matches the previous bytes
- **THEN** the current-source action fails at that step
- **AND** a later rebuild is graded separately with cumulative recovery costs

#### Scenario: An old selection points to a new owner

- **GIVEN** a method moved and a decoy occupies its original span
- **WHEN** an earlier selection returns the decoy as the original method
- **THEN** the identity check fails even if the spelling and offsets match
- **AND** rediscovery is graded against the new independently labelled owner

#### Scenario: Ranked discovery hides ambiguity

- **GIVEN** two eligible declarations and insufficient evidence to choose one
- **WHEN** a tool presents a unique answer without qualification
- **THEN** the ambiguity check fails regardless of the rank of the correct file

#### Scenario: Compact context requires another call

- **GIVEN** a direct excerpt and a discovery followed by a selected read
- **WHEN** comparing routes under the same evidence budget
- **THEN** include every call and complete serialized reply
- **AND** credit only routes supplying every required fact within budget

#### Scenario: An apparent caller no longer reaches the target

- **GIVEN** an import was retargeted while a same-name property remained
- **WHEN** a result supplies only a text match or the former destination
- **THEN** it earns no verified edge credit
- **AND** the scorer requires the active call site and destination

#### Scenario: Public language coverage differs from extension effort

- **GIVEN** one tool has no equivalent public extension workflow
- **WHEN** both tools return correct declarations on a shared fixture
- **THEN** record the observed declaration coverage
- **AND** leave comparative implementation effort unresolved

### Requirement: Qualify parity and advantage separately

The report SHALL distinguish the observation, the developer outcome and the
product decision per action. It SHALL require independent replay, negative
controls and evidence linked to each finding. A claim of parity SHALL require
both tools to complete the action within agreed limits. A lead SHALL require
a demonstrated correctness advantage on a comparable action or a predeclared
material improvement at equal quality, with all protected controls passing
and confirmation on an unseen case.

#### Scenario: A promising advantage does not repeat

- **WHEN** a development result favors Astrograph but the held-out case does not
- **THEN** withhold the lead and retain both results and the remaining uncertainty

#### Scenario: The grader accepts a plausible wrong answer

- **WHEN** a stale, wrong-checkout or wrong-owner control receives full credit
- **THEN** withhold comparative conclusions until the grader is corrected and affected attempts regraded

#### Scenario: Neither tool completes the action

- **WHEN** both tools fail to retrieve required evidence
- **THEN** record the unmet need and distinguish safe refusals from incorrect answers
- **AND** award neither parity nor a lead

### Requirement: Grade the evidence needed for a retrieval action

A retrieval regression SHALL check the requested identity or action against
independent current source bytes and distinguish initial from recovered
evidence. Equivalent exact answers SHALL receive credit.

#### Scenario: Another owner has an identical method

- **WHEN** a class swap leaves the same method text at the original location
- **THEN** the check rejects the old owner and accepts the requested class at its new span
- **AND** two qualifying paths remain distinct

#### Scenario: The implementation falls outside the excerpt

- **WHEN** a search returns the relevant path without a required action
- **THEN** the check withholds credit for that excerpt
- **AND** an exact passage containing an accepted action earns credit
