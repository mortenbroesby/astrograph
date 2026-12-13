# Prepared evidence was missing from the verifier prompt

PR #254 prepared local provider source, sanitized trial fixtures and a hosted verification log. Two verifier attempts reported missing provider or hosted-test evidence. At controller revision 0e7f2174, the exact-head verification path supplied a CI URL to the network-isolated native reviewer. It omitted the available local evidence directory.

The regression uses a disposable linked worktree, fixture GitHub CLI and read-only verifier launcher. The original launch prompt contained only the verified run URL. With local evidence discovery, the verifier can inspect provider inputs and exact hosted log bytes by name. It still has to check the provider pins, source and acceptance criteria.

Run `python3 -B -m unittest discover -s engineering -p runner_test.py -k local_evidence` from the repository root. The fixtures exercise matching evidence, absent and stale metadata, a replaced log, an unrelated file and a symlink. A subsequent native review of #254 will show whether this addresses the observed rejection.

Two independent verifier attempts on PR #468 at e91cb0ff rejected evidence that identified an earlier executable. Reading the prepared files succeeded. An opt-in candidate replay prerequisite now checks the reported candidate and executable digest before spending a verifier attempt. The disposable CLI regression supplies a stale candidate and then a wrong recorded digest on the same claim. Correcting the receipt permits one verifier launch. Worker verification remains responsible for deciding whether the executable and evidence establish the criterion.

## Caller-tree refresh recurrence

On [#623](https://github.com/mortenbroesby/astrograph/pull/623) at
`c0e3dbc68b825bb3243c1257b7918c66f92c4143`, an independent verifier opened
the prior head's read-only review and selected zero worktree tests. It also
compared the inherited controller fix with the older claim ancestry instead
of comparing the product patch with the submitted integration base.
The attempt exhausted the claim.

The reviewed successor requires a current candidate and binary digest, a
single runnable handoff, the exact-head review and CI before launching
verification. The handoff identifies the submitted integration base and
checks the public suite's test count. The OpenSpec retains a separate
installed-main replay. Check the first successor verdict for the three
observed failure modes.

## Staged publication

On [#699](https://github.com/mortenbroesby/astrograph/pull/699) at `881d92bb`, the first offline verification reproduced the stopped attempt but saw only the initial draft receipt. The result was still pending in that receipt. The review took 149 seconds and left publication unverified. The second review accepted the same candidate after the results receipt was retained and checked against the GitHub REST and GraphQL views. Preserve both timestamps. On the next staged publication, check whether the first review can establish both the freeze and the final disposition.
