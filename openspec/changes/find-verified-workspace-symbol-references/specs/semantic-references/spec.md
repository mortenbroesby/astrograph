## ADDED Requirements

### Requirement: Resolve symbol references through verified workspace exports

Reference lookup SHALL link supported identifier uses to the selected current declaration through verified literal installed workspace exports. Each reported imported use SHALL include exact use, import and manifest source evidence. A lexical shadow or unused binding SHALL produce no imported use row.

#### Scenario: An installed workspace export retargets

- **WHEN** a supported literal package export moves to another definition in one linked checkout
- **THEN** its current call, callback and value sites identify the new declaration there, exclude the stale target, and leave the untouched checkout correct

#### Scenario: An external or unresolved package relationship is encountered

- **WHEN** the installed link, declaration or manifest cannot be verified or the complete row exceeds the response limit
- **THEN** the lookup withholds the unsupported row and reports applicable partial coverage or omissions
