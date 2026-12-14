# Engineering friction

Record meaningful observations as they happen in active/YYYY-MM-DD-slug.md. Include task and revision, sanitized observation, impact, suspected cause, a bounded change and a comparable validation. Link recurrences to the existing note. Omit transcripts, credentials, personal paths and empty reports.

From the checkout root, run `node engineering/friction.mjs new <lowercase-hyphenated-slug>` and fill in the printed file. The command uses the local date and the checkout's HEAD. It rejects a filename already present in active/ or archived/. To close a nonrecurring record, append the outcome, create archived/ if necessary, and move the completed file there with its original name.

For recurring friction, preserve the observations and links. Keep the issue unresolved until there is a responsible component, an executable regression for the incident, and a distinct later real delivery that demonstrates the remedy. Record the command, remedy revision and later merge SHA. Link the candidate checks and the actual merged replay under its pinned revision. Follow the [verifier-stage example](archived/2026-12-06-post-merge-evidence-in-verifier-criteria.md#resolution-evidence).

The gate check for that incident verifies the named component and regression against local Git, confirms the revision order and checks that the pinned replay section names the later delivery. Independent review checks that the regression reproduces the incident, that the later delivery exercises the same remedy, and that its exact-head checks and actual merged replay demonstrate the claimed result. Guidance alone and an unrelated later delivery leave the issue unresolved.

At each milestone review, group recurrences, prioritize by frequency, impact, confidence and effort, and choose one experiment. Record a baseline, repeat the same tasks after the change, compare failures and cost, and retain, revise or revert. Append the outcome and links. Move resolved records to archived/. Use the existing codex-kaizen workflow for broader cross-project history when authorized.
