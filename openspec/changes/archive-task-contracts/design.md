## Context

The ledger and the queue answer different questions. Approval remains part of the original contract after integration. The current controller installs as one Python file and must also inspect pinned Git revisions.

## Goals / Non-Goals

Keep selection small, preserve historical records and let maintainers retire contracts during reviewed cleanup. Exclude automatic retirement by age, changes to ownership, benchmark rewrites and changes to receipt semantics.

## Decisions

Use two JSON arrays in Git. Retain the existing active path and move original records in order to `engineering/tasks.archive.json`. Check uniqueness in verification. Keep selection independent of the historical list and consult history for a named diagnosis. Leave the six authenticated Frontend Lab inputs in place and explicitly exclude them from selection. Keep the approved queue order within each partition. Use a reviewed batch at closeout so simultaneous deliveries do not each rewrite both lists.

## Risks / Trade-offs

An abandoned attempt can have a successor or unfinished obligations. Compare the ledger to main, live claims and checklists before moving records. Never infer success from location. Changes to the queue can still conflict. Recheck the live base before merging.
