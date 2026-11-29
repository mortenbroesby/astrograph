# Same-release scheduler observation

The frozen [protocol](protocol.json) preceded collection. [Raw study](study.json) contains six balanced pairs, both arms using the pinned identical release and enabled wait4 collection. All 48 source responses passed. The host was a shared Intel macOS machine; concurrent work, power, thermals and OS cache were uncontrolled. Load samples accompany each observation. Process totals cover each server lifetime including its second request and shutdown, while the compared wall interval ends after grading the first retrieval. They do not attribute a switch or fault to a request.

| Phase | Pair | Candidate minus baseline graded seconds | Baseline CPU seconds | Candidate CPU seconds | Candidate minus baseline involuntary switches | CPU similar |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Cold | 1 | -0.042584 | 0.362289 | 0.344506 | +126 | yes |
| Cold | 2 | -0.060603 | 0.390017 | 0.343377 | -468 | no |
| Cold | 3 | +0.272229 | 0.380941 | 0.388237 | +848 | yes |
| Cold | 4 | -0.206050 | 0.382085 | 0.371316 | +461 | yes |
| Cold | 5 | +0.159971 | 0.370038 | 0.336922 | -312 | yes |
| Cold | 6 | +0.016859 | 0.365328 | 0.370915 | -121 | yes |
| Restart | 1 | +0.020994 | 0.040272 | 0.080070 | +146 | no |
| Restart | 2 | -0.006619 | 0.045468 | 0.048839 | -114 | yes |
| Restart | 3 | -0.001169 | 0.042003 | 0.039506 | -6 | yes |
| Restart | 4 | -0.064249 | 0.093962 | 0.074335 | +10 | no |
| Restart | 5 | -0.013631 | 0.070582 | 0.039395 | -129 | no |
| Restart | 6 | +0.016306 | 0.036372 | 0.042975 | +93 | no |

There were no failed pairs, missing counters or exact timing ties. Cold has five CPU-eligible pairs: one slower observation had more involuntary switches and four had fewer, so coincidence is mixed or absent. Restart has two CPU-eligible pairs, both with more switches for the slower observation, meeting the predeclared descriptive rule for consistent positive coincidence. Four restart pairs and one cold pair fail the CPU filter. The raw report retains the other counters, CPU, timings and grades, including reversals. Small samples and noise prevent causal attribution or a product speed conclusion; faults do not measure disk bytes. A quieter host and further observations are needed to assess reproducibility.

Previously the developer could inspect CPU and elapsed time but not the wait4 scheduler and fault evidence. The raw process records now retain those four counts, and replay exposes paired deltas. Historical reports still lack these values; missing values remain unknown, and source grading still gates each pair. The elapsed comparison is diagnostic, not a CI performance gate.

Run `python3 -B benchmarks/local-index/resource-trials/scheduler/compare.py` to recompute both decisions, including exclusions and all twelve pair observations. An optional report path allows replay of a saved study. A changed release digest, inconsistent saved summary, or explicitly disabled collector exits with status 2. A missing counter from enabled collection remains unknown and is excluded from that comparison.
