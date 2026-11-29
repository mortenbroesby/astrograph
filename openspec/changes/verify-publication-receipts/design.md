## Context

Normal verification already checks exact-head CI and can authenticate selected local job logs. Recovery can compare a bounded JSON inventory to GitHub. The issue-comment REST projection already includes the numeric ID, canonical URLs, body and update timestamp. A pasted endpoint or a digest supplied by a worker alone cannot establish publication.

## Decisions

Use the existing authenticated repository-specific GitHub API and reuse its issue-comment projection. Pin the allowed issue number explicitly in the reviewed contract. Use one optional fixed regular file in the ignored verifier directory. Bound its size, reject symlinks, validate ID and canonical issue URL, compare the actual live projection, and validate the declared digest over the documented bytes. Match this evidence before a verifier attempt is charged. The reviewer can read the matched body locally as evidence. Only a fixed relative filename, canonical resource ID and digest belong in the prompt or ledger. No externally supplied endpoint is executed.

The task uses the existing public #238 scaling publication as its smoke input. Exercise the candidate implementation in an isolated disposable controller because the implementation worktree's trusted controller remains pinned to its approved base. Supply only genuine evidence to the fresh verifier. Record both the trusted base's exact-head verification and the new candidate capability independently.

## Risks and reversal

An edited comment invalidates previously prepared bytes. Re-fetch it explicitly and inspect the difference before retrying. A missing optional file leaves ordinary CI-only and recovery review usable. Remove the ordinary receipt option if it expands trust or permits a candidate to select its own issue. Preserve the reviewed claim and recovery checks.
