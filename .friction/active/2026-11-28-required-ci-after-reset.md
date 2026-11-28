# Reset left a check without a workflow

Task #165, base 2da8774. GitHub reported the reset PR blocked with an empty check rollup. Its default-branch ruleset still required a check from the retired workflow. Delivery required a separate decision and another remote operation. The branch rename carried the default-branch rule to the new implementation.

The owner requested removal of CI. The obsolete check was removed and PR #165 merged at 54ca95f. For #167, verify a real check on an exact PR head before proposing it as required. A repeat run should link the expected check to its actual app, context and tested revision. Permission changes require owner approval.
