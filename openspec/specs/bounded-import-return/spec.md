# bounded-import-return Specification

## Purpose

Preserve verified binding and exact returned-statement evidence through a bounded direct use-site import request.

## Requirements

### Requirement: Preserve exact return evidence for a verified use-site import

The ordinary MCP `follow_import` operation SHALL expose the exact returned object from an eligible statically resolved named import when called with a supported explicit use line. It SHALL preserve the existing return extractor’s unsupported and ambiguous outcomes and resolve all evidence from the active checkout.

#### Scenario: Cite the active hook return after an import changes

- **GIVEN** two linked checkouts with the same verified hook use and an eligible static object return
- **WHEN** one checkout retargets the import and each is queried using the same use line
- **THEN** the direct operation provides exact use-site, import, destination and returned-statement evidence from the applicable checkout

### Requirement: Keep a compact verified response when the body exceeds the budget

When the full resolved use-site response exceeds a supplied byte budget, the MCP operation SHALL return a compact resolved response with the verified import, use site, destination location and exact returned statement if that response fits. It SHALL explicitly mark any omitted destination excerpt and enforce the budget across the serialized response envelope.

#### Scenario: Preserve useful evidence for a long hook body

- **GIVEN** a verified import behind a large body with a short static object return
- **WHEN** a caller supplies a byte limit that fits the compact projection
- **THEN** the resolved response includes the exact returned statement and its current source coordinates and marks the omitted body

#### Scenario: Recover when even the compact response is too large

- **GIVEN** a verified response whose compact projection exceeds a requested budget
- **WHEN** the caller requests that budget and then retries with a larger one
- **THEN** the first response is bounded with an explicit budget outcome and the retry returns verified evidence from the same current checkout
