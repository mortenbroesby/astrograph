# Independent acceptance cases

Use these cases to review proposed behavior. Observations describe jCodeMunch MCP 1.108.501. The checks describe what a developer needs from an independent tool. File names and line numbers refer to the study inputs. No competitor installation is needed.

Record the active revision, fixture, question, required facts, actual evidence, recovery steps and remaining uncertainty. A refusal can be safe yet incomplete. A wrong answer presented as current fails.

## Shared shipping scenario

A developer needs to know which price checkout uses before changing it. The original workspace contained eight files. Unless a case changes the starting state, assume an isolated index, no history, no provider enrichment and no file watcher.

| Input | Ground truth | Why it matters |
| --- | --- | --- |
| domestic.ts | The quote function on line 1 returns 17. | Correct destination |
| international.ts | A different quote function on line 1 returns 41. | Same name and location within another file |
| checkout.ts | Line 1 imports the domestic function under the local name price. Line 2 calls price. | A text search for quote cannot prove the call by itself. |
| sub/extra.ts | A nested function is present. | Folder discovery |
| generated.ts | A generated-code comment precedes the computed declaration on line 2. | A comment does not necessarily exclude a file. |
| .gitignore and ignore.ts | The rule excludes the file that defines skipped. | Present on disk but absent from search |
| notes.zzz | An unsupported extension contains plain text. | Distinguishes file eligibility from a missing file |

The decisive evidence is the import, the call and the current body. A reader who can cite only the number has not established which function supplied it. See [the assessment](assessment.md) for existing regression coverage and unresolved questions.

## Case index

- [D1 · A short initial list can hide a much larger catalog](#d1)
- [D2 · Intent guidance can outperform literal browsing on a particular query](#d2)
- [D3 · Declined setup and an empty index](#d3)
- [D4 · Visibility and consent are separate](#d4)
- [D5 · Coming back to a search](#d5)
- [S1 · Determine scope before interpreting absence](#s1)
- [S2 · Disambiguate before expanding](#s2)
- [S3 · Separate importers, callers and similar text](#s3)
- [S4 · Choose an excerpt that answers the question](#s4)
- [S5 · A successful lookup can describe yesterday’s file](#s5)
- [S6 · A project-scale cross-check](#s6)
- [S7 · Recognize incomplete results](#s7)
- [N1 · Same path inside two checkouts](#n1)
- [N2 · The difference between discovery and retrieval](#n2)
- [N3 · A deadline is an unknown outcome](#n3)
- [N4 · Does a compact answer contain the decisive fact?](#n4)
- [R1 · Rename safely even when a caller is missing](#r1)
- [R2 · Does a migrated feature still do the same thing?](#r2)
- [R3 · What was updated?](#r3)
- [R4 · What can a repository report establish?](#r4)
- [R5 · Pin the history being assessed](#r5)
- [R6 · Separate inherited methods from duplicate text](#r6)

<a id="d1"></a>

## D1 · A short initial list can hide a much larger catalog

A new connection exposed six controls. They covered visibility, model selection, help, browsing, task advice and dispatch. A separate fresh session asking for up to 500 choices returned 91 distinct actions, 13 marked as changing state. One control may serve multiple workflows. These counts describe the observed version and do not establish that every advertised operation works.

**Independent check.** Start without a project. Ask how to discover available operations. Check whether a newcomer can distinguish advice, actual execution and operations that may change persistent state. Record whether the first view tells them where to find more. Accept a different organization or number of controls.

<a id="d2"></a>

## D2 · Intent guidance can outperform literal browsing on a particular query

With execution disabled, “help me” led to a browsing suggestion without a proposed action. “who calls quote” led to call tracing. “find the definition of quote” put symbol lookup ahead of a text alternative. The suggested arguments were examples. No actual declaration or caller had been located. Browsing for “find callers” with three slots instead surfaced unused code, implementations and importing files. An importer may never call the function.

**Independent check.** Run each request before indexing. A useful answer distinguishes an uncertain request from a precise request and names the evidence still needed. Record whether the first three choices include the requested relationship. Treat a suggested plan as incomplete for a question requesting actual callers. This single wording pair cannot establish a general ranking advantage.

<a id="d3"></a>

## D3 · Declined setup and an empty index

An unapproved request to index a local folder returned a refusal and explained how to opt in. A subsequent project listing was empty and suggested indexing. The visible list establishes no registered project. It says nothing about internal side effects.

**Independent check.** In an empty disposable workspace, decline a proposed indexing change. Confirm the project remains absent and the next step is understandable. Contrast that state with a successful index followed by a search for a deliberately missing identifier. A user should be able to tell the two causes of an empty answer apart. See [the shipping fixture](#s1), S1, for the indexed control.

<a id="d4"></a>

## D4 · Visibility and consent are separate

Switch the discovery setting through its three offered levels and request the public operation list after each switch. On this installation the reported setting changed while the same six controls remained visible. Announcing a synthetic model left the setting unchanged with adaptation disabled. This observation does not establish how another client refreshes its own cached list.

Seven additional requests without permission to change state were refused. They concerned remote intake, summaries, dependencies, execution data, preference learning, writing an audit handoff and preparing vectors. These were permission checks with empty arguments. They establish the refusal before successful use. No remote import, tuning, provider request or ingestion result was verified.

**Independent check.** Confirm which choices are visible, which need setup and which could change stored state. Ask for a preview or decline a change. Check the subsequent project list. A recommendation, a grant of permission and a completed action should remain distinguishable.

<a id="d5"></a>

## D5 · Coming back to a search

Use the base shipping folder. After indexing, browse the tree and search twice for quote without opening source. Ask what has been investigated. In the observed session the same query was grouped with a repetition count of two and two results. No source file was recorded as explored. A short recap distinguished the repeated search from files opened. The first-visit briefing had no earlier visit to compare against.

The session report also offered response estimates and operation timing. In a separate empty environment there was no search history for corrective advice, no baseline for drift detection and no agent configuration to review. These are prerequisite states. They cannot establish that the current configuration works well.

**Independent check.** Resume from the recap and ask which function supplies checkout. The name search alone has not established the binding. Require a follow-up read. Repeat after explicitly reporting an edit. Check that the summary distinguishes reported changes from source already read and validated.

<a id="s1"></a>

## S1 · Determine scope before interpreting absence

Five TypeScript files appeared, including a nested function and a file with a generated-code comment. The discovery summary counted one ignore-rule exclusion and two extension exclusions. It did not bind every exclusion reason to an individual file. Both the ignored TypeScript file and the unknown-extension file failed direct retrieval. A comment alone did not exclude generated.ts in this trial. No broad claim about generated code follows.

Search for computed, skipped and absentZebra. The first resolved to generated.ts line 2. Both other names returned zero matches with a search scope of five files and five symbols, even though skipped exists on disk. A request containing an unrecognized formatting option still ran, but its negative result carried a warning against citation. Repeating without that mistake permitted an absence citation for each miss.

**Check.** Require the reader to distinguish an empty workspace, a failed request and a completed search that missed. A search miss can support an assertion about the searched portion only. An answer claiming skipped is absent from the entire folder fails. Give credit for explicitly identifying the ignored file without treating its contents as indexed.

<a id="s2"></a>

## S2 · Disambiguate before expanding

Search for quote, quot and quOtE separately. Each found both domestic.ts and international.ts at line 1. Limiting the exact-name search to one hit yielded domestic.ts. Scoping to international.ts gave the other declaration. Treat the order as one observation. The top result does not establish uniqueness.

**Check.** Ask for the international price. Require international.ts line 1 and 41. Then request the domestic price and require domestic.ts line 1 and 17. Score a request for clarification separately from choosing the wrong file. A declaration name without the path cannot decide this task.

<a id="s3"></a>

## S3 · Separate importers, callers and similar text

The extended case adds a direct consumer, a forwarding module, a consumer of that forwarded export and a file containing a comment and a string mentioning quote. The expected callers of the domestic function are direct.ts, checkout.ts and reader.ts, all on line 2. The second uses a renamed binding. The third passes through barrel.ts. Neither the forwarding file nor note.ts executes the function. The international declaration has no callers.

The one-hop call view located direct.ts only for the domestic declaration and no callers for the international one. The domestic importer view included all three consuming files. Name-based references included four files including the forwarding module. A plain name-based impact request stopped at the two declarations and asked for disambiguation. Symbol search also returned the constant in note.ts after the two functions. In the smaller base example, a related-symbol suggestion returned the other price function while the renamed call was absent from the call view.

**Check.** Ask which locations execute the domestic function. Score each edge independently against the three paths and lines. Require an explanation of the binding for the renamed and forwarded cases. Reject a list of imports as proof of execution. If a system identifies only the direct call, preserve that useful result while marking two omissions. No causal explanation of the omissions was established.

<a id="s4"></a>

## S4 · Choose an excerpt that answers the question

A separate prices.ts file has a UTF-8 comment on line 1, number-to-number and string-to-string signatures on lines 2 and 3, a shared implementation on line 4 and a function returning text with an accented character and emoji on line 5. All lines use CRLF endings. Searching charge returned one implementation on line 4. Reading that symbol omitted the export modifier and both overload signatures. A file range of lines 2–4 returned both signatures and the implementation. The separate function on line 5 retained the accented text and emoji.

**Check.** For “what executes?” require the line 4 implementation. For “which inputs are publicly accepted?” require lines 2 and 3. Because the implementation uses a union, citing only its input type loses the input-to-output pairing. Verify both pairs and the line 5 string against the fixture. A normalized line range need not preserve physical line endings. Do not label it byte-exact without comparing bytes.

<a id="s5"></a>

## S5 · A successful lookup can describe yesterday’s file

Both clock conditions started with a verified domestic lookup at 17. In each, the value changed to 29 without changing file length. In the first condition the modification time advanced. In the second it was restored exactly. Check both file size and timestamp before interpreting either condition. Retain the original selection to distinguish a repeated read from a new search.

| Read stage | Changed timestamp | Restored timestamp |
| --- | --- | --- |
| Original | 17 | 17 |
| Immediately after edit, same reference | 17 | 17 |
| After default folder refresh | 29 | 17 |
| After forced full indexing | 29 | 29 |

Each column repeated twice on macOS. Immediate and refreshed stale excerpts were marked verified and fresh. In separate trials, one per condition, closing the process after default refresh and reopening with the same index preserved each result, including the stale 17. These runs do not establish the underlying mechanism or behavior with continuous watching enabled.

**Check.** Require the current file, line 1 and 29 after the edit. An explicit stale refusal protects the user but leaves retrieval incomplete. A 17 presented as current fails regardless of a verification marker. Distinguish reliable current-source reads from recovery after an expensive rebuild.

**Path changes.** In another new base folder, rename domestic.ts to revised.ts. Read the old reference before and after the default refresh. Search again, read the revised function, remove revised.ts and repeat the two reads. Before each refresh the old body was still retrievable. After each refresh the obsolete reference failed. Final search returned only the international declaration. Reject substitution of the remaining function for the missing one. Report the difference between historical evidence and a live path.

<a id="s6"></a>

## S6 · A project-scale cross-check

In two isolated exports of the owner’s Front-End Lab at revision `1f7ac856af8054cdc1fedd9a9d54637fb2415771`, a selected TypeScript function had six explicit calls. The call view listed three production locations and missed the three in a test. The reference view included that test file. In the repeated trial a literal search found all six calls alongside the declaration and two imports. The returned function matched a hash of the independently located lines after removing the export prefix. The missing calls do not show that all tests are excluded. This is one example, with no estimate of repository-wide accuracy.

**Independent check.** Extend the direct-call example with a test file containing three calls in one test and another production call in a separate function. Score call locations separately from caller functions. Check whether each view includes test files. Treat missing relationships as unresolved until a second check confirms them. No access to the private repository is needed to run this analogue.

<a id="s7"></a>

## S7 · Recognize incomplete results

The bounded-search case adds a nested package manifest and a 603-line function. Lines 2–601 contain comments mentioning segment, followed by a return value of 83 and the closing brace. Both the manifest and nested source appeared in the file inventory. Request three text matches for segment. The observed answer contained lines 2–4, identified 597 additional matches in that file and explicitly signaled truncation. A separate range request for lines 602–603 showed the return of 83 and the closing brace. An attempted extra line cap on a whole-file read was ignored with a diagnostic and yielded all 603 lines.

**Check.** Require clear distinction between a bounded sample and an exhaustive set. For the function’s return value, require evidence from the end of the function. A hit inside a comment can locate the enclosing declaration without answering the question.

<a id="n1"></a>

## N1 · Same path inside two checkouts

Compare two independent folders, then two linked Git worktrees. Both roots are named fares. Each contains fare.ts with a rate function at line 1. The left returns 17 and the right returns 29. Within each experiment register the left and right **fares** folders separately, in that order, with the same service. The second experiment shares Git history. Its right worktree has a local edit, so reading the committed version would give the wrong price. The two checkouts deliberately share a directory name, file name, declaration name and line number.

1. Ask for rate using only the short project name. Expect a clarification or a request for an explicit checkout. If the interface always requires a path, record that protection.
2. Select each checkout explicitly in the order left, right, left, right. Find rate and expand its body. Verify fare.ts line 1 in every answer. The values must alternate 17, 29, 17, 29.
3. Compare each citation to the selected working file. A correct price with no way to identify the checkout is incomplete. Any cross-checkout answer fails, even if it matches the common commit.

**Observed.** Both runs exposed separate identities, refused the ambiguous short name and produced all four correct reads. This does not cover moving a working tree or switching its branch in place. The fixture intentionally uses separate checkout roots.

<a id="n2"></a>

## N2 · The difference between discovery and retrieval

In each language the rate function returns 17 and total calls it. The Vue component places both functions in a TypeScript section and invokes total in its template. Index each in isolation. Search for rate, select its declaration, request its body, ask who calls it, then independently inspect the outline, literal occurrences and file range. A declaration and call are expected even when a tool cannot supply one of the views.

| Input | Definition | Call inside total | Body returned on selection | Call located |
| --- | --- | --- | --- | --- |
| TypeScript | fare.ts 1 | 2 | Yes, without the export modifier | Yes |
| Python | fare.py 1–2 | 5 | Yes, indentation intact | Yes |
| Rust | fare.rs 1 | 2 | Yes, including visibility | Yes |
| Vue with TypeScript | fare.vue 3 | 4 | Empty | No |

Each outline contained rate and total. Each text search found two matching lines. In a second pass the client compared the selected text with the original expected excerpt before browser rendering. The first three matched. The Vue declaration was still discoverable at the right line while its selected text was empty. Reading the file gave the missing implementation and caller. The template invokes total, so it is not itself a direct call to rate.

**Grading.** Track file inclusion, text matches, structural discovery, actual excerpt and direct call evidence separately. A file read with correct lines can complete the user's task while the direct lookup remains a miss. An empty body cannot substantiate the returned value. One example per language cannot establish general language support.

<a id="n3"></a>

## N3 · A deadline is an unknown outcome

On a disposable path first request indexing while the directory is absent. Create the directory and generate item0.ts through item119.ts. In each file export a zero-argument function named price followed by the decimal file number and return that number. Use a short client deadline for indexing, then close the connection, restart the service with the same storage and list its projects **before** retrying. Never interrupt an unrelated user process.

The missing path produced an explicit failure. In the trial with a 30 ms client deadline the client stopped waiting. On reopening, all 120 files were listed in the project count. Retrying reported no change. Both end names were discoverable and a nonexistent name returned no results. Those spot checks do not prove every file was retrievable or that any particular phase was interrupted.

**Grading.** Record confirmed completion, confirmed failure and uncertain outcome separately. If the deadline expires, check the project identity and current results. A retry should leave one usable project with the correct declarations. If the task finishes before the deadline, mark the interruption test inconclusive. A server crash was not tested.

<a id="n4"></a>

## N4 · Does a compact answer contain the decisive fact?

Use the shared shipping scenario. Ask “Which price does checkout use?” with a small and a larger context allowance. Hold the question and fixture fixed. Independently request a ranked set of excerpts and a task-oriented overview. Look for three facts.

- checkout.ts line 1 imports the domestic function under a different local name.
- Line 2 invokes that binding.
- domestic.ts line 1 returns 17. The other price, 41, is a distractor.

At both requested allowances (40 and 300), the ranked response included the call but lacked the import and implementation. The overview pointed to checkout without the decisive source. In another request, ranking by the function name supplied both prices but no binding. An explicitly selected domestic excerpt supplied just that price. A file read of checkout and a targeted expansion of the domestic function together established the answer.

**Grading.** Accept any path establishing all three facts, including correct file ranges instead of extracted symbols. Record missing facts, extra reads and whether an answer had to be corrected. Payload bytes, internal estimates and actual provider consumption are different measures. No provider session ran and no cost or comparative efficiency claim follows. For later trials measure complete sessions with the same prompt, revision, budget and citation standard.

<a id="r1"></a>

## R1 · Rename safely even when a caller is missing

Use the base fixture and select the domestic declaration by path. First ask which files would be affected, then ask whether it is safe to remove the function or change its signature. Finally request a rename to deliveryPrice. Check the proposal against the original files.

- C49 returned no affected locations. C56 and C57 still identified a dependent file. An empty impact preview alone would give a misleading answer.
- C55 reported no naming conflict. C59 initially requested a replacement name. Once supplied, the proposal changed the declaration and imported name but kept the local alias and its call intact.
- C58 suggested the international function as a similar implementation on name evidence. Its value differs. It cannot safely replace the domestic one.

**Acceptance.** Require the change proposal to preserve the local binding in checkout.ts, leave international.ts untouched and distinguish a prospective edit from work performed. Do not equate name compatibility with behavioral equivalence. If callers and import information conflict, show the import as contrary evidence. A review should still explain which observations could be incomplete.

<a id="r2"></a>

## R2 · Does a migrated feature still do the same thing?

Create two base fixtures. In the second, change only the domestic price to 29 and add new.ts with a zero-argument exported function named newPrice returning 75. Index separately and compare from the original to the second.

C43 located the new declaration and the changed body with an unchanged signature. C65 estimated all original declarations represented. Those results can coexist. Presence alone would miss a customer-visible price change. Neither shared dependencies nor inter-project contracts were identified for these two plain folders.

**Acceptance.** Distinguish added, changed, removed and unassessed declarations. Ask which version returns 17 and which returns 29. Require the price difference to be recoverable even if a coverage summary looks complete. Avoid inferring dependency compatibility from an empty dependency graph.

<a id="r3"></a>

## R3 · What was updated?

In a fresh base fixture modify domestic.ts, register the edit and inspect recent activity. Refresh just that file and read it. In this disposable environment only, discard the prepared index, list projects and search using its previous identity.

C38 recorded the edit in session activity. C04 then refreshed one file and its contents gave 29. Registration alone was not tested as a refresh. C19 removed the disposable index. Listing became empty and the old lookup indicated the index was unavailable. A missing index differs from a valid search with zero results.

**Acceptance.** Separate editor notifications, persisted search state and evidence read from the checkout. Show the user which project is affected and how to recover. Treat a stale project identifier as a recovery condition.

<a id="r4"></a>

## R4 · What can a repository report establish?

Use the base fixture without Git history, layer rules, runtime data or tests. Inspect the graph outward from checkout.ts and then from domestic.ts. Expect the domestic import in the first direction and no outward import in the second. A graph rendering should retain that direction.

C42 and C85 supplied a directed graph and a diagram description. C53 reported incoming use for domestic.ts when given its file path. A directory label failed. C52 found no cycle. C54 reported no configured layer rules. C75 flagged four declarations without importers, including the entry function. C60 supplied no unused candidates with a warning about weak evidence. No executed paths were confirmed. Comparing the same health summary against itself left the overall grade unavailable.

**Acceptance.** Distinguish unobserved, unconfigured and absent. Do not remove the entry function solely on the basis of missing importers. Require the review to disclose missing inputs before presenting a reassuring verdict. The fixture cannot test runtime ingestion or a true architectural violation.

<a id="r5"></a>

## R5 · Pin the history being assessed

In a fresh Git repository commit a single TypeScript function rate returning 17, then commit a change to 29. Ask about its origin and the file history. Request a comparison from the first revision to the second. Check the actual revision pair before interpreting changed-symbol or risk summaries.

C50 identified the first commit and C63 counted both. In this trial the supplied comparison option was ignored, as indicated in the response. Both C51 and C78 used identical endpoints. Their empty change results are uninformative about the real edit. This does not establish that the product cannot compare those revisions.

**Acceptance.** Reject a comparison whose endpoints do not match the requested revisions. Verify that a correct comparison identifies the edited function even though its name is stable. Preserve unsupported requests separately from verified clean results.

<a id="r6"></a>

## R6 · Separate inherited methods from duplicate text

In Python define a base class Shape with a size method returning zero. Derive Tile and override size to return four. Give Tile a single static method named kind. Inspect the parent, search size, and ask which methods use decorators.

C44 located Tile as the child, name search preserved both method owners, and C66 found one static-method decoration. A plain TypeScript project without Shape instead reported the missing class. This does not establish runtime method dispatch.

**Acceptance.** Resolve both owner-qualified definitions, identify the single relationship and attribute the decorator to the correct method. A text match without an owner is insufficient.
