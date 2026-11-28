# Merged PR and retained local claim disagree

Issue #167, observed at 144b5f2a. The shared runner ledger retains the
citation-replay claim at af072aa3. GitHub reports that PR #169 merged head
90788055 into main as 19b5861b. A fresh session cannot select another
contract while the claim is active. The receipt predates the final PR head.

Suspected cause: PR revision and merge occurred outside the controller's
recorded transitions. Preserve the attempts. Test a reconciliation procedure
on a disposable copy with matching and mismatched heads, stale receipts and
a squash merge. Require independent evidence before crediting a dependency.
