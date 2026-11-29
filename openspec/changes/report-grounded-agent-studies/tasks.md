## 1. Replay and report

- [x] 1.1 Confirm original inputs, scorers, source and identity pins and add the two study adapters.
- [x] 1.2 Generate deterministic machine and human reports showing original quality, counter coverage, uncertainty, decision and next action.
- [x] 1.3 Verify genuine results plus missing, incompatible, zero and adverse controls without provider or platform dependencies.
- [x] 1.4 Independently reproduce four arm rates, exercise rejection, record limitations and publish the evidence on #239.

Local implementation evidence: `python3 -B -m unittest discover -s tests -p test_grounded_study_report.py -v` checks repeated output, independently sums the four public observation totals, rejects modified and missing evidence, incompatible schema and a falsely passing wrong-source control, and retains the intact study. The source replays' original test suites also pass. The new command replaces two separate replay invocations with one offline entrypoint; it does not change the measured studies. Native local-source fallback remains allowed and occurred in the intervention study. Four pairs, one public question, host load and possible provider cache sharing limit inference; the adverse first study remains visible. The [issue #239 report](https://github.com/mortenbroesby/astrograph/issues/239#issuecomment-7257097833) records all four rates and limitations. The pull request records independent exact-head verification.
