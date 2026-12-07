## ADDED Requirements

### Requirement: Browse the layout of a checkout directory

Astrograph SHALL provide an explicit layout view of a literal checkout-relative directory through CLI and MCP. It SHALL show each visible immediate regular file and directory with at least one visible descendant regular file. Paths SHALL be exact checkout-relative paths. Counts SHALL reflect the same ignore and containment rules as the directory walk.

#### Scenario: An agent opens a mixed-language checkout

- **WHEN** a client requests the layout of the checkout root
- **THEN** the result provides ordered visible root-file and directory rows with complete descendant counts, including subtrees that have no supported declaration rows

#### Scenario: A linked checkout moves a source directory

- **WHEN** one linked checkout moves a directory and an agent requests the layout of both checkout roots
- **THEN** each result reflects its own live paths and counts

#### Scenario: Traversal or result bounds apply

- **WHEN** traversal or response limits prevent full layout delivery
- **THEN** the result distinguishes an incomplete walk from omitted response rows, and makes incompleteness explicit
