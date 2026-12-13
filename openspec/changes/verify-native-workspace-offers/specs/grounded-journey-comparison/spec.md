## ADDED Requirements

### Requirement: Validate native workspace offers and observed tool delivery together

Before a fresh comparison the local preflight SHALL exercise the built-in provider against a credential-free loopback endpoint, require the complete expected request and validate the native transcript of the scripted tool exchange. It SHALL keep local observations separate from live inference and grading.

#### Scenario: A fresh native roster matches

- **WHEN** each offer reproduces the reviewed full context, provider metadata, assigned tools, isolation and source identities
- **THEN** the preflight verifies actual tool outputs, the controlled edit and restoration and reports observations without consuming a scored slot

#### Scenario: The treatment or evidence changes

- **WHEN** a capture omits attribution, changes context, reuses another receipt or alters the follow-up tool delivery
- **THEN** the preflight rejects the affected comparison before scored use and retains the reason
