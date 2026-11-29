## ADDED Requirements

### Requirement: Compare frozen real-agent conditions

The harness SHALL retain a frozen matched roster and effective client, source and tool settings, record each attempted session under its assigned condition, and grade it against evidence withheld from the agent.

#### Scenario: The directed agent uses a native fallback

- **WHEN** the directed agent consults Astrograph and then reads a discovered file with a native tool
- **THEN** its attempt remains in the directed arm and the report retains both operations, failures and available consumption

#### Scenario: A scheduled pair is incomplete

- **WHEN** a process times out or the study stops before the full roster is executed
- **THEN** the report identifies partial usage, preserves launched failures, identifies unrun attempts and withholds a complete comparison

### Requirement: Reproduce grounded costs from retained evidence

The report SHALL recompute all-attempt quality-adjusted costs, paired outcomes and cost completeness under the frozen workload and accounting conventions.

#### Scenario: Wrong source or missing attempt

- **WHEN** a retained answer cites the adjacent implementation without the required evidence, or a manifest row is removed
- **THEN** independent replay rejects the unsupported pass or incomplete roster and reports the reason

#### Scenario: No measurable benefit

- **WHEN** both arms complete with equivalent settings but assisted outcomes cost more or lose a grounded pass
- **THEN** the report retains the measured direction, quality regression and uncertainty, including every failure under its original condition
