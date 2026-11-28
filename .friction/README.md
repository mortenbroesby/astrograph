# Engineering friction

Record meaningful observations as they happen in active/YYYY-MM-DD-slug.md. Include task and revision, sanitized observation, impact, suspected cause, a bounded change and a comparable validation. Link recurrences to the existing note. Omit transcripts, credentials, personal paths and empty reports.

From the checkout root, run `node engineering/friction.mjs new <lowercase-hyphenated-slug>` and fill in the printed file. The command uses the local date and the checkout's HEAD. It rejects a filename already present in active/ or archived/. To close a record, append the outcome, create archived/ if necessary, and move the completed file there with its original name.

At each milestone review, group recurrences, prioritize by frequency, impact, confidence and effort, and choose one experiment. Record a baseline, repeat the same tasks after the change, compare failures and cost, and retain, revise or revert. Append the outcome and links. Move resolved records to archived/. Use the existing codex-kaizen workflow for broader cross-project history when authorized.
