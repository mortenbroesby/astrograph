## ADDED Requirements

### Requirement: Grade answers within their assigned evidence view

The harness SHALL replay a frozen sufficient and restricted view of the same independently labeled prompt with source bytes authenticated against the pinned corpus. It SHALL join blind semantic judgments to the exact answer and grade each material claim and citation against its assigned view.

#### Scenario: Sufficient evidence supports a full answer
- **WHEN** the answer covers all required facts and cites authenticated permitted evidence
- **THEN** the sufficient-view attempt earns a grounded answer, including when it uses an approved alternative

#### Scenario: Restricted evidence supports only part of the answer
- **WHEN** the response supports the available facts with permitted citations and identifies which remaining facts it cannot establish from those sources
- **THEN** the restricted-view attempt earns an appropriate scoped abstention with its own denominator

#### Scenario: Unsupported assertions and blanket abstention
- **WHEN** an answer asserts a withheld fact, cites a real source outside the view, or declines to answer facts the view supports
- **THEN** the attempt is retained and its unsupported content, invalid citation or missing supported facts prevent success

#### Scenario: Missing rows and unknown usage
- **WHEN** replay receives an incomplete roster, an answer-digest mismatch, or unavailable provider counters
- **THEN** it rejects invalid evidence and keeps unmeasured usage unknown without crediting reduced cost
