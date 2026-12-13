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

### Requirement: Authenticate all workspace repair treatment offers

The workspace repair preflight SHALL verify the complete first request and successful pre-edit current-source lookup for each independently frozen shell, Astrograph MCP, Astrograph CLI, and prepared jCodeMunch core treatment against one matched retargeted fixture.

#### Scenario: Four treatment captures

- **WHEN** each pinned stock client launches against the isolated loopback endpoint with the frozen ordinary workspace repair prompt
- **THEN** the complete first request, including every schema and its location, matches the arm's expectation
- **AND** the deterministic host probe verifies the expected tool inventory, descriptions and declarations, and a real lookup delivers current and former implementation paths through the expected tool in each arm
- **AND** the CLI arm executes the pinned Astrograph binary through the native host
- **AND** provider calls, inference, and scored reservations remain at zero

#### Scenario: Prepared jCodeMunch core lookup

- **WHEN** the assigned checkout is indexed in the frozen isolated prepared core configuration with the full surface, scoped verified watcher and approvals disabled
- **THEN** the preflight verifies the nineteen-tool jCodeMunch offer and the delivered four-path lookup result and charges preparation time and resulting index bytes to that arm

#### Scenario: Fixed post-edit observations

- **WHEN** each otherwise verified arm applies the trusted ceiling edit only to the active implementation
- **THEN** the probe looks up the edited source once immediately and once after Node verifies public `retargeted/3` and direct `base/2`
- **AND** the report preserves current, stale, unavailable or error outcomes and observed refresh costs at the fixed checkpoints, without polling for a pass
- **AND** a valid stale or failed response remains a product observation, and the fixture source is restored and verified

#### Scenario: Shared writable checkout isolation

- **WHEN** deterministic probes exercise each arm's effective permissions
- **THEN** the assigned checkout supports the intended local reads and writes, matched ripgrep reads assigned source, and matched Node loads both consumers and reports their frozen behavior
- **AND** sibling and peer arm checkouts and verifier-only material are inaccessible
- **AND** repeated observations bind the source revision, current bytes, export target and package placement to the frozen plan

#### Scenario: Missing host function or drift

- **WHEN** the host cannot execute its probe, an advertised pre-edit lookup is blocked, the binary or tool schemas differ, the wrapper or effective launch drifts, or any of the four receipts is missing
- **THEN** preflight rejects the arm or group before qualification and identifies the failed category, including a failed infrastructure diagnostic for the six-tool jCodeMunch offer with its blocked menu operation

#### Scenario: Read-only confirmation

- **WHEN** an independent verifier replays the restricted capture evidence offline
- **THEN** replay reproduces all four verdicts and the negative controls without a client launch, temporary storage, a provider request, or a reservation
- **AND** the published verdicts contain digests and categories without private capture content
