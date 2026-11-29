## ADDED Requirements

### Requirement: Replay comparator discovery and source expansion

The harness SHALL retain every scheduled directed trial with pinned tool, corpus, workload, application-cache state and ordered discovery and source-expansion evidence. It SHALL reproduce separate discovery and exact-source coverage outcomes from these artifacts using the frozen grader.

#### Scenario: Orientation identifies a file

- **WHEN** a tool lists the correct file and a later bounded read retrieves a required byte range
- **THEN** grading credits file discovery and the later source read at their respective stages, and records the cost and status of both operations

#### Scenario: Missing or wrong evidence

- **WHEN** setup fails, an expansion omits required evidence, or a plausible citation belongs to another file
- **THEN** the report retains the attempt and its observed costs, identifies the missing or invalid evidence, and leaves unobserved agent costs unknown

#### Scenario: Independent evaluation

- **WHEN** another reviewer replays the frozen roster using the public artifacts or verified rebuilt inputs
- **THEN** the reviewer can reproduce each deterministic grade, detect a changed artifact or omitted attempt and reject a wrong-source control on a question held out from adapter development
