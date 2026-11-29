## Context

At 56e16b37 two runs of targeted_read.py matched the historical file byte for byte. Changing the first answer made replay.py exit 1. report.py rescores the native pilot and reports 10 successes in 12 attempts. Its median omits the total time spent reaching one success.

## Goals / Non-Goals

Support offline measurement replay on hosts with Python. Native process launching, platform profiling, fresh paid trials and product changes have separate contracts.

## Decisions

Reuse replay.py citation validation and report.py scoring. A small Python entrypoint can adapt the two JSON input shapes without a registry service or new dependency. Pin input artifacts, label manifest and source by digest. Identify the scorer revision. Distinguish the historical measurement environment from the environment replaying it. Preserve provider counter names and evidence of their semantics before normalizing. Record the original model-command timing boundary of native-pilot.json. The later runner includes the CLI version probe. Neither boundary measures time to first evidence.

Group by suite, client/configuration, question and timing boundary. Divide total measured seconds and tokens over all attempts by grounded successes. An incomplete numerator makes its rate unknown. Report success count, attempted count and failure reasons alongside rates. A recorded zero has a different meaning from an unavailable counter.

## Risks / Trade-offs

A changed historical label or artifact could produce a plausible but incompatible result. Reject identity mismatches and use copies or synthetic inputs for negative controls. If provider usage semantics cannot be verified for the historical client, publish raw counts and null normalized totals. Reconsider the two input adapters when migrating the next suite exposes real duplication.

## Migration Plan

Run both original scorers alongside the new entrypoint, compare every verdict, and rehearse a failed trial. Keep historical scorer commands available for independent verification.
