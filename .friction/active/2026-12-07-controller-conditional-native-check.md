# An intentionally skipped native job blocked an otherwise verified delivery

[Named-import use-site delivery #561](https://github.com/mortenbroesby/astrograph/pull/561) · candidate `639a5a7d0f6703fcd7bbdba2662595199b81ba93` · task `verify-tree-sitter-named-import-use-sites`.

The ready exact-head run completed successfully. The workflow correctly skipped native declaration evidence because the changed product files did not match its path rule. GitHub reported the PR clean. The installed controller refused delivery because `check_mergeable` requires every reported bucket to be `pass`, and GitHub reports the conditional job as `skipping`. [Original ready CI](https://github.com/mortenbroesby/astrograph/actions/runs/47719474303)

The product lane recovered by adding an in-scope regression that changes a real import use to a parameter-shadowed use while both checkout servers run. The same-length edit test triggered native jobs. Recovery required another native implementation receipt, exact review, both platform jobs and a fresh independent verifier for unchanged product code. The additional implementation receipt alone took about 285 seconds. The controller and workflow policy were unchanged.

Evaluate the mismatch in the separate harness lane. A focused regression should establish whether the two explicitly required successful `verify` and `rust` jobs plus an intentionally skipped conditional native job can be delivered. A failed, cancelled, pending, missing, or skipped required job must still block. Compare the number of relaunches, interventions and delivery time to this case.
