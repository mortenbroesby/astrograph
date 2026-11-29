## ADDED Requirements

### Requirement: Prospective source-grade calibration
The evaluation SHALL freeze new cases and decision rules before grading, retain blind adjudications and report agreement with denominators.

#### Scenario: A supporting citation falls outside a frozen anchor
- **WHEN** an answer adds a valid source citation explaining a supported fact
- **THEN** the study records the anchor verdict and independent source verdict separately

#### Scenario: An adjacent line fails to support the claim
- **WHEN** a deliberately shifted citation points at unrelated source
- **THEN** the adoption replay requires rejection and preserves the historical grades
