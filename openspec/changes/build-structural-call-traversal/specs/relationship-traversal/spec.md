## ADDED Requirements

### Requirement: Separate discovery and proof

Relationship operations SHALL distinguish structural candidates from verified bindings, retain current checkout and source identities, charge traversal and resolution against applicable request limits and revalidate consulted evidence before publication.

#### Scenario: A name has multiple owners

- **WHEN** two modules export the same name and a local binding shadows an import
- **THEN** only an unambiguous supported binding establishes a verified edge and unresolved candidates cannot establish absence

#### Scenario: A provider changes

- **WHEN** a provider or package mapping changes between persistent requests or during verification
- **THEN** later requests follow current evidence and stale routes cannot be published as verified

### Requirement: Share facts without conflating relationships

Call impact, direct hierarchy and references SHALL reuse structural facts and binding evidence where applicable while preserving operation-specific semantics, limits and exact live spans.

#### Scenario: A function is passed as a value

- **WHEN** a supported binding appears as a callback argument without an invocation
- **THEN** it may be reported as a reference and supplies no direct call or upstream route by itself
