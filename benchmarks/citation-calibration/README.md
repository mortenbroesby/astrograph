# Citation calibration on sixteen prospective answers

Both blind readers reached the same whole-answer verdict on all 16 cases. They accepted 7 and rejected 9. The historical anchor scorer agreed on 13 of 16 answers. It falsely rejected 3 of the 7 accepted answers and falsely accepted 0 of the 9 rejected answers. Both readers passed formatting for all 16.

Each false rejection involved an answer with necessary evidence and an additional corroborating citation. Both readers found the extra citation supported the assertion. The anchor rule checks every positive citation against the registered core lines, so a supporting citation outside those lines can fail the whole answer. The discrepancy is identifiable by case ID in [the aggregate report](report.json). Its evidence-type groups overlap. Use each group's own denominator. There were no reader disagreements to reconcile.

The developer can now compare the anchor grade with inspectable blind source judgments and identify the three corroboration cases for review. This does not automatically correct the grade: source adjudication remains the fallback for such discrepancies. The cases were selected to challenge evidence handling. These proportions describe this packet. They do not estimate a population error rate, client performance or cost. A separate independent replay remains outstanding with the controller; a grader change needs its own decision. The published grades and costs from #292 and #294 stand.

## Reproduction

From the repository root, replay both source views and check the public reference report with the authorized local inputs:

```sh
python3 -B benchmarks/citation-calibration/replay.py target/replay-review/calibration --check
```

The replay verifies the sealed decisions and both source inventories before grading. It passes the registered claim kinds, fact mappings and core anchors to the historical scorer. Evidence-type labels are used only to group outcomes. The readers supplied the independent source judgments. The code never uses the custodian's expected verdict to determine a score. Raw sources, claims and reader rationales remain in the sealed packet and independent decision files.

Run the public synthetic controls anywhere:

```sh
python3 -B -m unittest discover -s tests -p test_citation_calibration.py
```

The controls exercise an adjacent irrelevant citation, fabricated coordinates, out-of-view evidence, reader disagreement and packet tampering. The [protocol](protocol.md) records the rules used before comparison.
