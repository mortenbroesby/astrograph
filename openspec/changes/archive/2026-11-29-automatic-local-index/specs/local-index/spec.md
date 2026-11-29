## ADDED Requirements

### Requirement: Automatic local activation

A connected server SHALL use local persistent indexing by default and SHALL create storage only after delivering a response. A private platform cache outside the checkout SHALL be the default. An absolute directory override SHALL be supported. ASTROGRAPH_NO_CACHE=1 SHALL bypass cache reads and writes. Unavailable storage SHALL preserve scan behavior.

#### Scenario: Unconfigured fresh client

- **WHEN** two fresh processes search unchanged files with writable user cache storage and no Astrograph cache settings
- **THEN** the first can populate records after delivery and the second reuses them with live source parity

#### Scenario: Scan-only client

- **WHEN** the server starts with ASTROGRAPH_NO_CACHE=1
- **THEN** the search scans live source without reading or creating cache records
