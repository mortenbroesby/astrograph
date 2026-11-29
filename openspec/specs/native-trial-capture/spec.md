# native-trial-capture Specification

## Purpose

Preserve provider usage across fresh native client attempts and reproduce portable token counts from the observed model-visible content of a private trial.

## Requirements

### Requirement: Preserve provider observations on every fresh attempt

The runner SHALL emit one versioned record per invocation, preserving observed usage, grounded outcome, failure category, timing boundary and usage completeness independently.

#### Scenario: Interrupted after billing evidence

- **WHEN** a client emits a valid cumulative usage observation followed by malformed input, nonzero exit or timeout
- **THEN** the record preserves the valid observation, exposes the failure, and excludes the partial observation from complete per-success token rates

#### Scenario: Completed cumulative updates

- **WHEN** a pinned client emits confirmed cumulative input totals of 11 then 20 for the same thread and output totals of 2 then 4
- **THEN** complete normalized consumption is 24 with cache and reasoning subsets reported separately

#### Scenario: Ambiguous zero

- **WHEN** the writer can synthesize default zero usage and the available evidence cannot distinguish it from measured zero
- **THEN** the record retains that observation and the complete token total is null

### Requirement: Attribute portable tokens to the actual model-visible content

The capture and replay commands SHALL record the tokenizer version, vocabulary, content provenance, observed component boundaries and missing categories for the journey.

#### Scenario: Failed search followed by a fallback

- **WHEN** the private fixture contains exposed tool schemas, arguments, a failed search result and a later bounded read
- **THEN** offline replay counts each exact observed component with the pinned tokenizer, associates repeated calls and fallback results with their original sequence, and reports observable model-tool rounds separately from calls

#### Scenario: Unobserved context

- **WHEN** a client log provides a tool name but omits its model-visible payload
- **THEN** that component's portable count and any complete total requiring it are null

#### Scenario: Private retention

- **WHEN** the operator chooses private retention for replay
- **THEN** a second offline run reproduces counts from the captured bytes, while the published summary and errors exclude private content
