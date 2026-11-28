# Delivery milestones

| Stage | Deliverable | Evidence that permits the next decision |
| --- | --- | --- |
| 0. Establish the baseline | Pin two corpora, label questions, implement the local replay and scoring harness, capture native Codex and Copilot runs. | A second run reproduces deterministic scores. Review one successful and one failed answer from prompt through citations and token accounting. |
| 1. Prove source identity | One Rust executable, TypeScript declaration extraction, exact lookup and selective source reads over stdio. | Both clients complete the lookup independently. Duplicate names, Unicode, CRLF, same-line declarations, edits and worktree isolation pass exact-source checks. |
| 2. Find code from intent | Compact signatures, lexical retrieval and a budgeted response assembler. Trial semantic retrieval as a separate variant. | Compare exact, lexical and hybrid variants on held-out concept queries. Keep the least costly variant meeting the quality gate. |
| 3. Explain behavior across files | Follow verified references and imports, group overlapping evidence and report unresolved relationships. | Agents cite every required hop on multi-file tasks within a measured budget. False edges and extra exploration calls appear in the report. |
| 4. Make daily use practical | Profile larger repos, successive edits, warm starts, two simultaneous clients, and installation from a native artifact. | A fresh Codex session and a fresh Copilot session independently launch the same artifact, see a local edit and complete a cited task. Choose persistence, background updates and distribution using these trials. |

The immediate engineering task is stage 0. Parser selection starts after its first report. Add languages one at a time with their own labeled evidence and support boundaries. Revisit a milestone when a design improves retrieval scores but increases the total cost or reduces the correctness of real client answers.
