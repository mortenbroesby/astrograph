# A successful process can leave approved role edits incomplete

Task `guide-existing-delivery`, base `d56aa8d0e168dbacb936a25cea63abbaf9359912`.

The native worker reported that two guidance documents were writable while the three role prompts and one local skill were protected. It exited successfully and explicitly reported partial completion. A coordinator reading the exit code alone could have submitted incomplete guidance.

The approved paths describe task scope. They do not predict the worker sandbox’s ability to edit role configuration. Compare the worker’s report and changed paths with acceptance before submission. Preserve the existing restrictions. A separate assigned Sol implementation pass took responsibility for completing the permitted files.

For a subsequent guidance task, compare the actual modified files and role decisions with the pinned contract before submission. Keep the issue open until a regression catches a successful but incomplete worker and a later delivery demonstrates the remedy.

[Delivery and worker report summary](https://github.com/mortenbroesby/astrograph/pull/727) · [Decision exercise](../../openspec/changes/archive/2026-12-14-deliver-outcome-driven-harness/tasks.md#role-guidance-replay)
