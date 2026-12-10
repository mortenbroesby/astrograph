## ADDED Requirements

### Requirement: Find affected callers through verified workspace exports

Impact lookup SHALL include direct and supported upstream calls through verified literal installed workspace exports. Each workspace hop SHALL include exact call, declaration and manifest evidence for the current checkout. It SHALL preserve the existing bounded path and ordering rules.

#### Scenario: An installed workspace export retargets

- **WHEN** a supported literal package export moves to another definition in one linked checkout
- **THEN** its verified direct and upstream callers appear for the new target, the stale package route disappears there, and the untouched checkout retains its original route

#### Scenario: Workspace caller evidence is unsupported or truncated

- **WHEN** a workspace hop cannot be verified or its complete path cannot fit
- **THEN** the lookup withholds that path and reports applicable uncertainty or omissions
