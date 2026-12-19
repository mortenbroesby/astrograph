# Direct CLI parser guard

Run from the repository root with npm.

```sh
npm exec --yes --package=@ast-grep/cli@0.51.4 -- sh engineering/ast-grep/check.sh
```

With ast-grep 0.51.4 already on PATH, run `sh engineering/ast-grep/check.sh` offline.

The PR workflow uses the same command for adapter, tooling and workflow changes.
Fixtures cover both handwritten parsers removed during [#484](https://github.com/mortenbroesby/astrograph/pull/484) and [#486](https://github.com/mortenbroesby/astrograph/pull/486).
The scan also checks inline exceptions because the fixture runner ignores suppression comments.
Explain any intentional exception and put `// ast-grep-ignore: RULE-ID` immediately before the line.

The rules check syntax in `src/direct_cli.rs`. They match `args.next()` and `starts_with` with a quoted literal beginning with `-` when the nearest function takes `args: &[OsString]`.
Renamed parameters or iterators, aliases, raw or escaped literals, macros and delegated parsing can evade detection.
Unrelated checks inside a matching function can need a reviewed exception.

## Separate PR scan evidence

The controller authenticates `verify.log` for `engineering.yml`. The standalone scan has its own log.
For a PR's exact head, find the **Direct CLI parser guard** run and its `scan`
job in GitHub, then set `head` to the full PR head SHA, `run` to the run ID,
and `job` to the job ID. Run from the repository root with authenticated `gh`.

```sh
set -eu
mkdir -p target/replay-review
gh api "repos/mortenbroesby/astrograph/actions/runs/${run:?set run ID}" > target/replay-review/scan-run.json
gh api "repos/mortenbroesby/astrograph/actions/jobs/${job:?set job ID}" > target/replay-review/scan-job.json
gh api "repos/mortenbroesby/astrograph/actions/jobs/${job}/logs" > target/replay-review/scan.log
python3 -E - "$head" "$run" "$job" <<'PY'
import json, sys
from pathlib import Path

head, run_id, job_id = sys.argv[1:]
evidence = Path('target/replay-review')
run = json.loads((evidence / 'scan-run.json').read_text())
job = json.loads((evidence / 'scan-job.json').read_text())
assert str(run['id']) == run_id and run['head_sha'] == head
assert run['event'] == 'pull_request' and run['path'] == '.github/workflows/ast-grep.yml'
assert run['status'] == 'completed' and run['conclusion'] == 'success'
assert str(job['id']) == job_id and str(job['run_id']) == run_id
assert job['head_sha'] == head and job['name'] == 'scan'
assert job['status'] == 'completed' and job['conclusion'] == 'success'
log = (evidence / 'scan.log').read_text()
assert head in log and 'ast-grep/cli@0.51.4' in log
for rule in ('no-direct-args-next', 'no-direct-dash-prefix'):
    assert f'PASS {rule}' in log, f'missing passing fixture result: {rule}'
print('Exact-head scan run, job and both rule results verified')
PY
```

These ignored files supplement the controller evidence. The controller does
not authenticate them. Check the original GitHub job when provenance matters.
A missing run can mean the workflow path filter did not trigger.

## Historical replay

In a checkout containing both commits, run each rule separately. Findings exit nonzero.

```sh
for rev in 40fae9d66d6e3a6cf3649d44385e598af7696dc6 3f85626d5f74c2cd38d88cf8959709a4b0240564; do
  for rule in engineering/ast-grep/rules/*.yml; do
    git show "${rev}:src/direct_cli.rs" | ast-grep scan --stdin --rule "$rule"
  done
done
```

Using ast-grep 0.51.4, the iterator rule reports two findings in each revision. The prefix rule reports one and two, respectively. The cached binary can be used directly for this replay.
