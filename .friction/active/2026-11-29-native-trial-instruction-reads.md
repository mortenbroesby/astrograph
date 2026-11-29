# Native trial sessions manually loaded excluded instructions

## Observation and evidence

The [thumbnail refactor trial](../../benchmarks/nemlig-refactor/image-refactor/README.md) used Codex CLI 0.162.1, a fresh archive per session, disabled project instruction injection and a frozen prompt restricting source reads. A2 explicitly read a host instruction file. N2 read host and repository instructions. N3 read a repository routing skill. The shell operations succeeded. The rubric was frozen at `92596b0d`; the tool was built from `18e66b14`.

## Impact

The interrupted comparison required an additional pair of runs. Three of eight completed sessions are excluded from efficiency comparisons; one uncontaminated native run remains. Actual incidence is limited to this prompt, version and environment.

## Hypothesis

Disabling automatic instruction loading still permits intentional reads using the read-only shell. The captured commands demonstrate this path. Their independence from other sources of instruction exposure is unverified.

## Improvement and validation

Before the next trial, choose a common way to deny reading excluded instruction files to both arms and verify it with a negative check. Keep source contents, source permissions and ordinary search behavior comparable across arms. Freeze the policy for detected violations before running the next schedule.

## Resolution

Open. Both violations and eligible answers are retained in the trial evidence.
