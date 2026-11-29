# Offline grounded study report

From the repository root, including in a shallow checkout, run:

```sh
python3 -B benchmarks/study_reports/report.py
python3 -B benchmarks/study_reports/report.py --format markdown
```

The same versioned object drives JSON (default) and Markdown. The command checks the committed SHA-256 pins and invokes the original public replays with the current Python interpreter. It does not use Git history, a network, provider, product binary, tokenizer or private inputs. Each study is checked separately; an unavailable or incompatible study produces a nonzero exit while the other remains visible. The pins are based on approved base e15289c7f46196b6d6f6df214f302d0bb9f5e656; source study commits and original reproduction commands are included in the output. Semantic decisions and sanitized audits remain original evidence, not newly independent reviews.

Run focused checks with `python3 -B -m unittest discover -s tests -p test_grounded_study_report.py -v`.

The Markdown summary shows the four arm denominators, measurements, within-study spread, controls, limitations and next action. The JSON retains exact counter values, every attempt's quality, reasons, private-versus-public verification scope and source hashes. Study 274's rejected wrong-source and omitted-slot checks execute the original public functions without private receipts. Study 284's original replay exercises wrong-source and missing-treatment controls. A changed or missing study returns a scoped reason and a null decision while keeping other verified studies available.

For the independent read-only verification, run both outputs twice and compare their bytes. The following focused test directly mutates the reported wrong-source disposition in memory, requires rejection, and checks an incompatible quality decision without starting a provider session or writing an artifact.

For the prepared depth-one checkout, run this read-only byte comparison from the repository root:

```sh
cd target/replay-review/study-report/shallow && python3 -B -c 'import subprocess, sys; assert subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"]).strip() == b"true"; cmd = [sys.executable, "-B", "benchmarks/study_reports/report.py"]; outputs = [(subprocess.check_output(cmd + args), subprocess.check_output(cmd + args)) for args in ([], ["--format", "markdown"])]; assert all(a == b and a for a, b in outputs); print("JSON and Markdown: repeated bytes match")'
```

The [#239 publication receipt](https://github.com/mortenbroesby/astrograph/issues/239#issuecomment-7257097833) is also available in the prepared local evidence as `cat target/replay-review/study-report/issue239.json` from the repository root.

```sh
python3 -B tests/test_grounded_study_report.py StudyReportTest.test_rejects_bad_control_and_schema
```
