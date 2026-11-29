# Offline grounded study report

From the repository root, including in a shallow checkout, run:

```sh
python3 -B benchmarks/study_reports/report.py
python3 -B benchmarks/study_reports/report.py --format markdown
```

The same versioned object drives JSON (default) and Markdown. The command checks the committed SHA-256 pins and invokes the original public replays with the current Python interpreter. It does not use Git history, a network, provider, product binary, tokenizer or private inputs. Each study is checked separately; an unavailable or incompatible study produces a nonzero exit while the other remains visible. The pins are based on approved base e15289c7f46196b6d6f6df214f302d0bb9f5e656; source study commits and original reproduction commands are included in the output. Semantic decisions and sanitized audits remain original evidence, not newly independent reviews.

Run focused checks with `python3 -B -m unittest discover -s tests -p test_grounded_study_report.py -v`.

The Markdown summary shows the four arm denominators, measurements, within-study spread, controls, limitations and next action. The JSON retains exact counter values, every attempt's quality, reasons, private-versus-public verification scope and source hashes. Study 274's rejected wrong-source and omitted-slot checks execute the original public functions without private receipts. Study 284's original replay exercises wrong-source and missing-treatment controls. A changed or missing study returns a scoped reason and a null decision while keeping other verified studies available.

A read-only reviewer can exercise the incorrect negative control directly in the checkout.

```sh
python3 -B tests/test_grounded_study_report.py StudyReportTest.test_rejects_bad_control_and_schema
```

The automated depth-one checkout test runs the two output formats twice and verifies their bytes. For a read-only verifier, the controller workspace can supply a pre-created depth-one checkout at `target/replay-review/study-report/shallow`. Run these commands together in a subshell from the repository root. Each format must print one digest twice.

```sh
(
  cd target/replay-review/study-report/shallow || exit 1
  git rev-parse HEAD --is-shallow-repository
  for format in json markdown; do
    for repeat in 1 2; do
      python3 -B benchmarks/study_reports/report.py --format "$format" | openssl dgst -sha256
    done
  done
)
```

The results were published on [issue 239](https://github.com/mortenbroesby/astrograph/issues/239#issuecomment-7257097833). The prepared reviewer workspace includes the GitHub API response at `target/replay-review/study-report/issue239.json` and the hosted verification log at `target/replay-review/study-report/attestation.log`. The task checklist records the hosted job and verified receipt digest.
