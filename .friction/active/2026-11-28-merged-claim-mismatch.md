# Merged PR and retained local claim disagree

Issue #167, observed at 144b5f2a. The shared runner ledger retains the
citation-replay claim at af072aa3. GitHub reports that PR #169 merged head
90788055 into main as 19b5861b. A fresh session cannot select another
contract while the claim is active. The receipt predates the final PR head.

Suspected cause: PR revision and merge occurred outside the controller's
recorded transitions. Preserve the attempts. Test a reconciliation procedure
on a disposable copy with matching and mismatched heads, stale receipts and
a squash merge. Require independent evidence before crediting a dependency.

A disposable linked-worktree trial created a real squash merge and replayed
controlled GitHub responses. At 540ecdb2 the final integration failed when
the historical run lost its PR association. The candidate fix persists that
association before merge. The trial also checks rejection of a changed head,
a different unassociated run, a newer failed run and a skipped Rust job.
The live #169 claim has a different PR head and still needs a disposition.
