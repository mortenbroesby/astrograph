# Citation calibration on sixteen prospective answers

Both blind readers reached the same whole-answer verdict on all 16 cases. They accepted 7 and rejected 9. The historical anchor scorer agreed on 13 of 16 answers. It falsely rejected 3 of the 7 accepted answers and falsely accepted 0 of the 9 rejected answers. Both readers passed formatting for all 16.

Each false rejection involved an answer with necessary evidence and an additional corroborating citation. Both readers found the extra citation supported the assertion. The anchor rule checks every positive citation against the registered core lines, so a supporting citation outside those lines can fail the whole answer. The discrepancy is identifiable by case ID in [the aggregate report](report.json). Its evidence-type groups overlap. Use each group's own denominator. There were no reader disagreements to reconcile.

The developer can now compare the anchor grade with inspectable blind source judgments and identify the three corroboration cases for review. This does not automatically correct the grade: source adjudication remains the fallback for such discrepancies. The cases were selected to challenge evidence handling. These proportions describe this packet. They do not estimate a population error rate, client performance or cost. A supplemental third reader replay is recorded below; independent verification of this work remains with the controller, and a grader change needs its own decision. The published grades and costs from #292 and #294 stand.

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


## Provenance and independent replay

The retained records place the packet hashes before the rules, and the rules before either primary reader started. Pinned projections of the three GitHub comments are in [public-records.json](public-records.json). On changes to this study the hosted verify job fetches those public records from GitHub, checks authorship, exact content and timestamps, and prints the three receipts. Run `python3 -B benchmarks/citation-calibration/provenance.py --live` to repeat that check. A local live check could not resolve GitHub; the offline pins alone do not independently establish that GitHub served these records.

The [reader record](reader-access.json) identifies three distinct fresh sessions by digest. Authorized reviewers can run `python3 -B benchmarks/citation-calibration/verify_readers.py target/replay-review/calibration`, then inspect the corresponding `first-audit.json`, `second-audit.json` and `third-audit.json` there. Each private projection includes an encrypted dispatch message, its timestamp, the no-history setting and chronological tool-call inputs. The primary readers each made four calls requesting the blind directory, case answers and numbered source, citations, and writing decisions. The current copy of that directory matches all 34 files in the sealed reader manifest. The retained commands do not prove their outputs were complete or that the copy matched at the time; the dispatch text is not independently inspectable from these projections. The third reader repeated source adjudication after the initial result was sealed and agreed on 16/16. Its decisions are supplemental and do not change the original denominator. The receipts do not establish hardware isolation or statistical independence between models.
