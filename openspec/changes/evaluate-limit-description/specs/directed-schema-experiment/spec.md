## ADDED Requirements

### Requirement: Isolate a schema presentation change

The harness SHALL compare otherwise equivalent real directed sessions, verify that the model received the declared intervention and preserve failed attempts in quality-adjusted costs.

#### Scenario: Observe the advertised limit

- **WHEN** the pinned server is wrapped for the candidate arm
- **THEN** only the declared limit description changes and the model-facing discovery record identifies the delivered variant

#### Scenario: Treatment missing

- **WHEN** exposure, model or roster evidence is missing
- **THEN** replay identifies the unknown observation, retains observed costs and withholds a benefit conclusion

### Requirement: Decide against grounded outcomes

The experiment SHALL independently grade current source evidence before computing benefit under the frozen acceptance rule.

#### Scenario: Faster but wrong

- **WHEN** a candidate response has lower cost but loses a previously grounded pass
- **THEN** the experiment rejects the candidate and reports the lost pass and all measured costs

#### Scenario: All outcomes verified

- **WHEN** the full matched roster has independently verified answers and costs
- **THEN** replay reports both primary metrics, uncertainty, the scoped decision and the next engineering action
