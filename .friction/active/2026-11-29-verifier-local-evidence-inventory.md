# Prepared evidence was missing from the verifier prompt

PR #254 prepared local provider source, sanitized trial fixtures and a hosted verification log. Two verifier attempts reported missing provider or hosted-test evidence. At controller revision 0e7f2174, the exact-head verification path supplied a CI URL to the network-isolated native reviewer. It omitted the available local evidence directory.

The regression uses a disposable linked worktree, fixture GitHub CLI and read-only verifier launcher. The original launch prompt contained only the verified run URL. With local evidence discovery, the verifier can inspect provider inputs and exact hosted log bytes by name. It still has to check the provider pins, source and acceptance criteria.

Run `python3 -B -m unittest discover -s engineering -p runner_test.py -k local_evidence` from the repository root. The fixtures exercise matching evidence, absent and stale metadata, a replaced log, an unrelated file and a symlink. A subsequent native review of #254 will show whether this addresses the observed rejection.

Two independent verifier attempts on PR #468 at e91cb0ff rejected evidence that identified an earlier executable. Reading the prepared files succeeded. An opt-in candidate replay prerequisite now checks the reported candidate and executable digest before spending a verifier attempt. The disposable CLI regression supplies a stale candidate and then a wrong recorded digest on the same claim. Correcting the receipt permits one verifier launch. Worker verification remains responsible for deciding whether the executable and evidence establish the criterion.
