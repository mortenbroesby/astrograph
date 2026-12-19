## ADDED Requirements

### Requirement: Read a definition that does not fit

When a resolved declaration exceeds the response limit, the agent SHALL retain a verified location and an actionable read or explicit bounded refusal.

#### Scenario: Where does decode reject an empty input?

- **GIVEN** long TypeScript and Rust bodies with a final rejecting branch
- **WHEN** an agent asks “Where does `decode` reject an empty input?”
- **THEN** the returned reads reproduce the allowed source bytes and identify that branch

#### Scenario: One byte changes before the next read

- **WHEN** one byte changes before the next read
- **THEN** the old selection fails without mixing revisions

### Requirement: Open the caller the tool just returned

When two owners share a name, a returned caller SHALL reopen the selected current body without a name search.

#### Scenario: Which publish called save, and what else does it do?

- **GIVEN** a nested caller and a sibling with the same name
- **WHEN** an agent asks “Which `publish` called `save`, and what else does it do?”
- **THEN** the advertised action opens the enclosing caller at the original position

#### Scenario: The declaration changes or the checkout differs

- **WHEN** the declaration changes or the checkout differs
- **THEN** the old selection cannot silently select its namesake

### Requirement: See the declarations that explain a file

When a local callable shares a name with another binding, the outline SHALL distinguish supported bindings by kind, scope and location and expose omissions.

#### Scenario: Where is retry defined and what state does it capture?

- **GIVEN** a local arrow that reads `limit` and another `retry` in a different scope
- **WHEN** an agent asks “Where is `retry` defined and what state does it capture?”
- **THEN** the outline identifies the local owner and opens the body containing `limit`

#### Scenario: An anonymous callback and a type are present

- **WHEN** an anonymous callback and a type are present
- **THEN** neither appears as a named global function

### Requirement: Follow a method without guessing the receiver

When a method name occurs on unrelated types, the answer SHALL cite the receiver and separate verified edges from plausible destinations.

#### Scenario: Which flush can tick reach?

- **GIVEN** Meter and Log methods named `flush` and a call on the current receiver
- **WHEN** an agent asks “Which `flush` can `tick` reach?”
- **THEN** the answer cites the call and identifies Meter with the certainty justified by the binding

#### Scenario: An unknown parameter or trait object receives the call

- **WHEN** an unknown parameter or trait object receives the call
- **THEN** the answer leaves the runtime destination unresolved

### Requirement: Explain the imported utility

When an imported name differs from its export, the agent SHALL receive the proven binding chain or the first unresolved step.

#### Scenario: Which formatter does render call, and what transformation happens?

- **GIVEN** an alias to a trimming utility and an unrelated uppercase function
- **WHEN** an agent asks “Which formatter does `render` call, and what transformation happens?”
- **THEN** the cited import, call and body explain trimming

#### Scenario: The import becomes computed or has multiple valid targets

- **WHEN** the import becomes computed or has multiple valid targets
- **THEN** the answer identifies the uncertain step without selecting a winner

### Requirement: Distinguish rendering, passing and calling

When a component receives a callback, the answer SHALL distinguish a bound render site, a passed value and an observed invocation.

#### Scenario: Where is Card rendered and is save invoked here?

- **GIVEN** an imported Tile alias, a `save` prop value and a separate `save()`
- **WHEN** an agent asks “Where is `Card` rendered and is `save` invoked here?”
- **THEN** only the explicit invocation counts as a call and the opening tag cites the component

#### Scenario: A local binding shadows Tile or a string contains the same tag

- **WHEN** a local binding shadows Tile or a string contains the same tag
- **THEN** neither site is attributed to the imported component

### Requirement: Keep investigating when symbol lookup fails

When the requested literal has no declaration, the agent SHALL get scoped lexical evidence or a usable next action with honest coverage.

#### Scenario: Where is queue-drained used when it has no declaration?

- **GIVEN** an event string in eligible files and another in an ignored file
- **WHEN** an agent asks “Where is `queue-drained` used when it has no declaration?”
- **THEN** the scoped action exposes current text locations without disclosing ignored content

#### Scenario: The search is incomplete and finds no literal

- **WHEN** the search is incomplete and finds no literal
- **THEN** the answer cannot claim absence or promote a spelling suggestion to a match

### Requirement: Explain a route and its reverse impact

When a partial response separates two verified steps, the agent SHALL be able to resume in the requested direction or see an explicit unresolved gap.

#### Scenario: How does submit reach persist, and who else can trigger it?

- **GIVEN** two entry points and a bounded first response
- **WHEN** an agent asks “How does `submit` reach `persist`, and who else can trigger it?”
- **THEN** the resumed traversal cites each edge and both incoming sites without duplication

#### Scenario: A middle call disappears before resumption

- **WHEN** a middle call disappears before resumption
- **THEN** the stale continuation fails and endpoints alone cannot prove reachability
