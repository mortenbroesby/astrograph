## Why

The Stage 0 native pilot retains 12 attempts. Its report gives median session duration even when two of three attempts fail. A developer deciding which tool to use needs the cost of all attempts per grounded success and the ability to reproduce the verdicts.

## What Changes

- Replay the deterministic targeted-read artifact and native-pilot artifact offline through their existing scorers.
- Emit a versioned measurement record per attempt and a report per comparable group. Preserve the historical inputs.

## Capabilities

### New Capabilities

- `benchmark-measurement` covers reproducible scoring and quality-adjusted measurement.

## Impact

Python benchmark tooling, tests and contributor instructions. The historical pilot provides no measurements of current agents or comparative Astrograph benefit.
