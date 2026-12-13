# Benchmark entrypoint delta

## ADDED Requirements

### Requirement: Observe the complete first request before inference

The preflight SHALL capture the real first inference request of the pinned stock Codex CLI at an isolated loopback endpoint, stop before inference, and verify the request and effective launch conditions against an independently frozen expectation.

#### Scenario: Matching stock Codex request

- **WHEN** a fresh client uses the frozen configuration and source fixture
- **THEN** the preflight verifies all user, system and developer content, including base instructions, environment context and any ambient instructions or skills, and every model-visible tool schema at its request location, including nested host tools
- **AND** it verifies the resolved model and runtime, effective permissions and source isolation, checkout revision and current source identity, budgets and treatment
- **AND** it returns a passing preflight verdict with zero provider requests, inference calls or scored reservations

#### Scenario: Drift outside the task question

- **WHEN** the task question and tool names match but an unexpected instruction or skill is injected, a developer message differs or a nested tool schema changes
- **THEN** the preflight rejects the request and reports the mismatched category without disclosing private content

### Requirement: Gate new scored reservations on matching evidence

For trials that adopt this preflight, the reservation path SHALL reject missing, incomplete, unverified or stale evidence before creating any scored reservation.

#### Scenario: Unverified or changed launch

- **WHEN** a capture is incomplete, a permission or isolation probe fails, or the effective checkout, model, runtime, treatment or budget differs from the frozen expectation
- **THEN** the reservation path fails closed and leaves the reservation state untouched

#### Scenario: Evidence reused for a different launch

- **WHEN** a previously passing verdict is presented for a different frozen plan, slot or effective launch
- **THEN** the reservation path rejects it before recording a reservation

### Requirement: Replay preflight evidence offline

The harness SHALL reproduce the preflight verdict from independently frozen expectations and retained evidence without starting a client or contacting a provider.

#### Scenario: Independent offline reproduction

- **WHEN** a verifier replays the shareable positive and altered fixture evidence offline
- **THEN** replay reproduces the passing verdict and rejects mismatched or incomplete evidence
- **AND** the fixtures, result and errors exclude credentials and private instruction, transcript and source content
