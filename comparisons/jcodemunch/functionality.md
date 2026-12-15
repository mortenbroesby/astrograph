# Functionality · jCodeMunch MCP 1.108.501

[Start with a task](README.md) · [Evidence and limits](sources.md) · [Astrograph assessment](assessment.md)

[Find a public tool by name](tools.md) · [Choose between similar tools](tools.md#choices)

Each entry separates the public description from the study outcome. **Inputs and scope** and **How to read the result** interpret the published material and the action descriptions visible in discovery. They include practical cautions. Only the line carrying an evidence label reports what the study established. **Practical check** proposes an independent test. Treat defaults from release notes as version-sensitive.

Unless indicated otherwise, start with the correct indexed project. A declaration means a particular definition in a file, including its containing type where relevant. A name alone can refer to several declarations. A hop is one step along a relationship. A snapshot is the indexed view at a point in time. It can differ from the working files.

**57 observed** includes counterexamples. **25 limited** means missing prerequisites, empty results or diagnostics. **7 permission only** means the change was declined before execution. **2 advertised** have no execution test.

1. [Getting started](#workflow-1)
2. [Indexing and scope](#workflow-2)
3. [Browsing and reading](#workflow-3)
4. [Search and filtering](#workflow-4)
5. [Relationships and impact](#workflow-5)
6. [Context and handoff](#workflow-6)
7. [Editing and refactoring](#workflow-7)
8. [Change history and migration](#workflow-8)
9. [Design and maintainability](#workflow-9)
10. [Unused code and tests](#workflow-10)
11. [Runtime and request paths](#workflow-11)
12. [Projects and workspaces](#workflow-12)
13. [Diagnostics and tuning](#workflow-13)

<a id="workflow-1"></a>

## Getting started

**Where should I start?** Give an agent an unfamiliar project. Can it discover the right operation and distinguish a suggestion from an executed search?

<a id="c89"></a>

### C89 · Change visible tool scope · set_tool_tier

Choose a smaller or broader discovery setting for the current client.

**Inputs and scope** — Choose the desired visibility level for this connection. Record the initial control list and the larger catalog separately.

**How to read the result** — The guide describes a session override. The reported level, the client’s visible entry points and the set of actions accessible through dispatch are distinct observations. A visibility change does not authorize a write.

**Observed** — Three visibility settings retained the same initial six entry points. [Publisher · User guide · L745](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L745)

**Practical check** — Compare each list before and after the switch, then reconnect. Verify whether the client refreshed its view and whether the same action still requires consent.

<a id="c90"></a>

### C90 · Declare the active model · announce_model

Tell the service which model is being used so supported discovery settings can adapt.

**Inputs and scope** — Report the active model identifier and establish whether adaptive visibility is enabled.

**How to read the result** — The configuration guide makes the model announcement conditional on adaptation. With adaptation disabled a model can be acknowledged while the configured profile stays in effect. The announcement alone does not switch the model doing the work.

**Observed** — Announcing a synthetic model left the current visibility setting unchanged. [Publisher · Configuration · L573](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CONFIGURATION.md?plain=1#L573)

**Practical check** — Compare the reported profile and exposed controls before and after an announcement. Record any explicit override separately. The enabled branch remains untested here.

<a id="c91"></a>

### C91 · Get agent usage guidance · jcodemunch_guide

Request the publisher’s current instructions for agents using the service.

**Inputs and scope** — Request guidance for the installed release when orienting a new client or checking a version mismatch.

**How to read the result** — The advertised material describes agent usage for that edition. Its presence does not establish that a client loaded the guidance, that all actions are enabled or that the suggested workflow succeeded.

**Advertised** — Agent guidance was listed. No vendor instructions were imported into the handoff. [Publisher · User guide · L745](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L745)

**Practical check** — Verify the edition against the live session and confirm a suggested capability through discovery. Keep vendor instructions separate from the independent comparison.

<a id="c46"></a>

### C46 · Suggest first searches · suggest_queries

Use the indexed project’s contents to propose where an unfamiliar reader could begin.

**Inputs and scope** — Choose a project without supplying a search term. This is useful before learning its vocabulary.

**How to read the result** — The overview proposes words and starting files from project characteristics, alongside language and declaration distributions. Suggestions describe routes into the project. They leave individual matches unresolved.

**Observed** — Exploration suggestions included a breakdown by language and declaration category. [Publisher · User guide · L691](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L691) · [Technical specification · L290](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L290)

**Practical check** — Pick one proposed term, run [C18](#c18) and open a result. Compare with the known startup file to see whether the suggestion leads to a useful entry point.

<a id="c37"></a>

### C37 · Plan an investigation · plan_turn

Turn a broad question into candidate files, declarations and follow-up reads.

**Inputs and scope** — Give the project and a natural-language objective. Decide how many suggested locations are useful.

**How to read the result** — The guide describes text relevance combined with graph importance to recommend symbols and files. Confidence, potential insertion locations and reading cost help plan the next retrieval. A recommendation need not contain source.

**Observed** — A suggested reading plan listed both price candidates without their bodies. [Publisher · User guide · L741](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L741)

**Practical check** — For a question with two candidate prices, check whether both are offered. Resolve the imported one and read its body before answering with a value.

<a id="workflow-2"></a>

## Indexing and scope

**Which checkout am I searching?** Edit a file, restore its timestamp and inspect it again. Require the current value or an explicit refusal. Repeat in two same-named folders.

<a id="c01"></a>

### C01 · Index a remote project · index_repo

Start from a hosted repository and make its code searchable without preparing a local checkout yourself.

**Inputs and scope** — Supply a GitHub repository address. Choose incremental reuse, extra exclusions and whether to generate summaries. Remote access and an explicit write decision precede any usable local search.

**How to read the result** — The publisher describes a reusable snapshot with file and declaration counts. A repeat can skip unchanged material. Optional summaries add another dependency.

**Permission only** — External repository ingestion requires an explicit change request. [Publisher · User guide · L678](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L678) · [Technical specification · L82](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L82)

**Practical check** — Check which branch and revision were actually indexed. A successful registration alone cannot answer a question about local uncommitted changes.

<a id="c02"></a>

### C02 · Index a working folder · index_folder

Choose a checkout and see which files, languages and definitions became available for search.

**Inputs and scope** — Choose a local root, decide whether to reuse the existing index and set exclusions before scanning. Summaries can be disabled.

**How to read the result** — Discovery descends the tree, applies ignore rules and constrains links. The report separates indexed files, extracted declarations and skipped inputs. A readable file can yield zero declarations.

**Observed** — A local index reported visible files, declarations and reasons for skips. [Publisher · User guide · L679](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L679) · [Technical specification · L102](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L102)

**Practical check** — Plant one ignored file and one visible file with no declarations. Find each in the appropriate coverage category before interpreting an empty search. Recheck a same-size edit with S5.

<a id="c03"></a>

### C03 · Fill missing descriptions · summarize_repo

Add short explanations to an existing index so a reader can screen candidates before opening source.

**Inputs and scope** — Select an existing index whose declarations lack useful descriptions. Check provider configuration and permission to send content first.

**How to read the result** — This is a second enrichment pass over existing material. Its intended deliverable is descriptive text associated with the index. The refusal established neither the provider used nor how existing summaries are treated.

**Permission only** — Adding summaries to an existing project required consent. [Publisher · Release notes · L34893](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34893)

**Practical check** — Compare one previously undescribed declaration and one with a description. Check whether source, description and search results change separately.

<a id="c04"></a>

### C04 · Refresh a single file · index_file

After saving one edit, update the affected file without requesting a full project scan.

**Inputs and scope** — Give the edited file’s path inside an indexed local root. Use folder indexing for initial discovery.

**How to read the result** — The published rule allows unchanged files to be skipped after freshness checks. A targeted update refreshes that file’s contribution. It does not certify every dependent or every other file.

**Observed** — Refreshing one edited file exposed the new price. [Publisher · User guide · L680](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L680) · [Technical specification · L123](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L123)

**Practical check** — Read the edited line through both a saved selection and a fresh search. Check another edited file separately. The restored-timestamp folder experiment in S5 tests a different path.

<a id="c05"></a>

### C05 · Look inside a dependency · index_dependency

Bring an external package into scope to follow a call beyond the application boundary.

**Inputs and scope** — Identify the indexed local consumer and an installed package. The relevant version is the one resolved in that project’s environment.

**How to read the result** — The advertised operation brings dependency source into search scope. A package manifest alone cannot establish what was installed. Resolution order across multiple installations remains open.

**Permission only** — Bringing in a dependency required consent. [Publisher · Capabilities · L27](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L27)

**Practical check** — Give two consumers distinct installed versions. Require the selected version and source location before attributing an API to either consumer.

<a id="c11"></a>

### C11 · List prepared projects · list_repos

See the available project identities before choosing a search scope.

**Inputs and scope** — Ask for the inventory visible to the current service before choosing a project.

**How to read the result** — Each entry identifies an index and summarizes its scope through counts, languages and available version metadata. Two entries can describe folders with the same leaf name.

**Observed** — The project list distinguished the two workspace identities. [Publisher · User guide · L682](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L682) · [Technical specification · L183](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L183)

**Practical check** — Resolve the active path with [C13](#c13) and match its identity here. Confirm a unique declaration before relying on a familiar project name.

<a id="c12"></a>

### C12 · Check automatic refresh · get_watch_status

Ask whether file monitoring is active and which folders it covers.

**Inputs and scope** — Ask about background monitoring for local indexes. The service must be inspectable for a reliable status.

**How to read the result** — Separate the operating service’s availability from each root’s watch coverage, outstanding refresh and reported staleness. A pending refresh leaves a period of uncertainty.

**Limited** — Watch status was indeterminate when the service check failed. [Publisher · CLI guide · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CLI-AND-ENV.md?plain=1#L39)

**Practical check** — Edit a known line and check the returned text after monitoring reports completion. An unavailable service check leaves monitoring unknown.

<a id="c13"></a>

### C13 · Identify a checkout · resolve_repo

Turn a folder location into a specific indexed project and check that it is available.

**Inputs and scope** — Start with the current directory or a nested path. No project name guess is necessary.

**How to read the result** — The published lookup checks the supplied location before trying its Git root. A match supplies identity and index information. An unresolved path can still receive a prospective identity and setup guidance.

**Observed** — Resolving the indexed folder reported it ready to load. [Publisher · User guide · L683](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L683) · [Technical specification · L191](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L191)

**Practical check** — Resolve two same-named checkouts and a subfolder in each. Check the actual content selected. A computed name without an index is insufficient.

<a id="c19"></a>

### C19 · Forget a prepared project · invalidate_cache

Remove a disposable index so later searches cannot silently reuse it.

**Inputs and scope** — Choose the exact disposable index to retire after checking its identity. This changes persistent search state.

**How to read the result** — The documented reset removes project metadata and cached text. A saved selection can consequently stop resolving. The operation targets the index, with no demonstrated guarantee about other clients’ retained answers.

**Observed** — Removing a disposable index emptied the listing and the prior selection failed. [Publisher · User guide · L684](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L684) · [Technical specification · L166](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L166)

**Practical check** — List projects again, retry a saved selection and verify a different project still resolves. Check the original workspace separately before rebuilding.

<a id="c79"></a>

### C79 · Prepare semantic retrieval · embed_repo

Precompute representations of symbols for searches that rely on similarity in meaning.

**Inputs and scope** — Choose an indexed project and configured embedding provider. Decide whether existing representations can be reused or should be regenerated.

**How to read the result** — This prepares representations for later semantic searches. The guide also describes on-demand preparation. Precomputation shifts the work earlier and can involve provider requests. It does not by itself select semantic ranking.

**Permission only** — Preparing vector representations required consent. [Publisher · User guide · L681](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L681) · [Technical specification · L145](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L145)

**Practical check** — Check a meaning-based query and an exact name separately. Confirm which provider ran and which declarations were covered before comparing retrieval.

<a id="workflow-3"></a>

## Browsing and reading

**What does this file actually contain?** Ask for both the overloads and the implementation. A correct body can still omit the public contract.

<a id="c21"></a>

### C21 · Survey a repository · get_repo_outline

Get an initial breakdown of files, languages and declarations before choosing a path.

**Inputs and scope** — Choose the project when the goal is orientation across the whole tree.

**How to read the result** — The summary aggregates languages, directories and declaration types. Frequently imported files and central symbols offer distinct starting points. The documented Git tip indicator can detect revision movement while a working edit leaves the tip unchanged.

**Observed** — A project summary grouped indexed files and symbols by language and location. [Publisher · User guide · L692](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L692) · [Technical specification · L271](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L271)

**Practical check** — Compare the summary with [C14](#c14) for one directory. Check an uncommitted edit separately before assuming a stable revision means current content.

<a id="c14"></a>

### C14 · Browse a file tree · get_file_tree

Walk through folders and files to narrow a large project to a likely area.

**Inputs and scope** — Choose an index and optionally restrict the tree to a path prefix.

**How to read the result** — The result organizes indexed paths under directories, with language and declaration counts where available. Prefix selection bounds the portion being browsed.

**Observed** — The tree separated the nested source from top-level files. [Publisher · User guide · L693](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L693) · [Technical specification · L213](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L213)

**Practical check** — Compare a nested subtree with the whole tree. If a path is absent, inspect exclusions and the selected checkout before treating the file as deleted.

<a id="c15"></a>

### C15 · Outline one file · get_file_outline

List declarations, their locations and enclosing types without opening every body.

**Inputs and scope** — Select an indexed file or a supported group of files. Start here when the name of the declaration is unknown.

**How to read the result** — Read the hierarchy from containing types to members. Signatures and available descriptions help select a declaration without loading its implementation. Nesting depends on language support.

**Observed** — Outlines retained the Vue declaration even where expansion was empty. [Publisher · User guide · L694](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L694) · [Technical specification · L231](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L231)

**Practical check** — Expand the selected member with [C16](#c16). If the body is missing, use its line location with [C17](#c17). A valid outline can coexist with an unusable excerpt.

<a id="c74"></a>

### C74 · Build a ranked project map · get_repo_map

Put likely entry files and their important symbols first when space is limited.

**Inputs and scope** — Choose a project and reading budget without supplying a search term.

**How to read the result** — Graph importance orders a compact map of files and declaration signatures. The budget limits how much appears. This helps locate prominent modules while overlooking some narrowly used implementation details.

**Observed** — A ranked file map placed the imported domestic module first. [Publisher · Capabilities · L7](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L7)

**Practical check** — Find the central pricing module on the map, then read the definition. A signature can establish where to look but cannot settle which price is returned.

<a id="c16"></a>

### C16 · Read a declaration · get_symbol_source

Select a particular symbol and request its implementation, file and line span.

**Inputs and scope** — Supply either one selected declaration or a batch from the same project. Optional surrounding lines widen the excerpt.

**How to read the result** — The published single lookup yields the selected span. A batch can return successes alongside misses. Verification compares retrieved text with a stored digest. Agreement can still describe an older snapshot.

**Observed** — Selection returned excerpts with file and line information, sometimes missing modifiers. [Publisher · User guide · L700](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L700) · [Technical specification · L309](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L309)

**Practical check** — Mix one valid selection and one missing selection. Inspect the individual failures, then compare the valid span to current source, including modifiers and overloads outside the reported start.

<a id="c17"></a>

### C17 · Read a line range · get_file_content

Recover surrounding imports, signatures or code omitted from a symbol excerpt.

**Inputs and scope** — Choose the indexed relative file path. Omit bounds for the whole file or give first and last lines.

**How to read the result** — The documented interval includes both ends, counts from one and clips to the file. The result reads indexed text, so it can recover syntax outside a declaration span while sharing its freshness problem.

**Observed** — A file range recovered overloads and the Vue implementation. [Publisher · User guide · L703](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L703) · [Technical specification · L250](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L250)

**Practical check** — Request the same start and end for a single line, then widen to include the preceding declaration and the implementation. Check the line numbers against the current file.

<a id="workflow-4"></a>

## Search and filtering

**How do I find code when I know only part of its name?** Search for two functions with the same name. Require explicit paths. For a miss, check whether the file was in scope.

<a id="c18"></a>

### C18 · Search by symbol · search_symbols

Look for named declarations and narrow ambiguous candidates by location or kind.

**Inputs and scope** — Give a name fragment or descriptive query. Restrict by declaration kind, language, decorator or file pattern when the project contains namesakes.

**How to read the result** — The specification describes BM25 text relevance over declaration information. Optional centrality favors influential matches. A combined order uses both. Fuzzy recovery uses character triples and edit distance. Semantic ranking requires a provider and can blend with lexical results or replace them. The documented default uses lexical ranking with fuzzy and semantic modes off. The specification caps standard signatures at 200 characters. For empty or weak results, the guide describes additional evidence about the unsuccessful search.

**Observed** — Partial and mixed-case searches found duplicate declarations. [Publisher · User guide · L709](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L709) · [Technical specification · L391](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L391)

**Practical check** — Inspect path, enclosing type and signature before expanding the result. Repeat with a typo and with an unrelated namesake. A shortened signature needs a source read. Neither rank nor similar spelling establishes identity.

<a id="c20"></a>

### C20 · Search literal text · search_text

Locate strings, comments and other occurrences that have no declaration of their own.

**Inputs and scope** — Choose indexed text, a literal or regular expression and the desired path scope. Set a result limit and surrounding lines according to the question.

**How to read the result** — Matches are grouped under files with locations and optional context. One file can contain many hits. A capped page can contain fewer displayed matches than the reported total. Strings and comments are eligible.

**Observed** — Literal search marked a capped result and reported further occurrences. [Publisher · User guide · L710](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L710) · [Technical specification · L422](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L422)

**Practical check** — Search for a name used in an import, invocation and comment. Classify each location from surrounding lines and inspect truncation before claiming completeness.

<a id="c25"></a>

### C25 · Find a data column · search_columns

Search column metadata across supported data models to locate a field by name.

**Inputs and scope** — Choose an indexed data project with model metadata. Supply a column query and restrict the model scope where supported.

**How to read the result** — The search operates on described columns associated with models. A code variable with the same spelling need not appear. Missing metadata prevents an informative negative answer.

**Limited** — Column search requested metadata absent from a plain TypeScript project. [Publisher · User guide · L711](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L711) · [Technical specification · L463](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L463)

**Practical check** — Check one known column in two models. Preserve both owners and distinguish unavailable metadata from a completed search with no matching column.

<a id="c71"></a>

### C71 · Search by syntax pattern · search_ast

Locate a structural pattern, such as deeply nested control flow, regardless of exact wording.

**Inputs and scope** — Select a supported structural predicate such as deep nesting. A free-text description may be rejected before matching.

**How to read the result** — The publisher’s deep-nesting preset targets at least five levels of control flow. It examines recognized structure, so visual indentation and a textual mention of a loop give different evidence.

**Limited** — A recognized nesting check found no deep branches. Arbitrary search text was rejected. [Publisher · Capabilities · L43](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L43) · [Capabilities · L43](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L43)

**Practical check** — Try inputs on either side of the stated depth and an invalid predicate. Distinguish invalid requests, unsupported syntax and a successful scan with no findings.

<a id="c88"></a>

### C88 · Combine search constraints · winnow_symbols

Narrow a set of declarations by multiple characteristics in a single request.

**Inputs and scope** — Define one or more constraints over declaration kind, name pattern, file pattern, annotations, complexity, calls, churn or importance.

**How to read the result** — The publisher describes intersection. A candidate must satisfy every selected constraint. Missing historical or graph data can make a restrictive combination difficult to interpret. Equality on a path and a file pattern may behave differently. Operators vary by criterion. Churn conditions can have distinct time windows.

**Observed** — A declaration-kind filter returned functions. A file equality filter yielded no matches even for the known domestic path. [Publisher · Capabilities · L47](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L47)

**Practical check** — Run each condition alone against a known declaration, then add conditions one by one. Record the first unexpected exclusion and the accepted operator before concluding nothing qualifies.

<a id="c45"></a>

### C45 · Find related declarations · get_related_symbols

Use a known symbol as a starting point for discovering related candidates.

**Inputs and scope** — Start from one identified declaration and constrain the number of neighbors.

**How to read the result** — The documented heuristic rewards proximity within a file, consumers in common and overlapping name fragments. Any one can produce a plausible neighbor with no execution relationship.

**Observed** — A related declaration shared a name but served a different price. [Publisher · User guide · L734](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L734) · [Technical specification · L486](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L486)

**Practical check** — Compare a similarly named price in another module with the actual caller. Ask which evidence explains the match and confirm any claimed call separately.

<a id="c73"></a>

### C73 · Find structurally similar code · find_similar_symbols

Look for clusters of definitions that may be candidates for consolidation.

**Inputs and scope** — Select the project and establish whether semantic comparisons are available.

**How to read the result** — The publisher describes comparing signatures, overlap among called functions and optional semantic similarity. Linked candidates can form a group through intermediaries. A central representative can be suggested without proving equivalence.

**Limited** — Structural similarity returned no clusters on the small fixture. [Publisher · Capabilities · L7](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L7)

**Practical check** — Check the two least similar members directly. Compare return values, state changes and error behavior before considering consolidation.

<a id="workflow-5"></a>

## Relationships and impact

**Who really calls this function?** Compare a direct call, a renamed import, a re-export and a comment. Grade bindings separately from text matches.

<a id="c22"></a>

### C22 · Find importing files · find_importers

Start from a module and locate files that consume its exports.

**Inputs and scope** — Select one or several target files. Direct the question from each supplier back toward consumers.

**How to read the result** — The answer associates each target with importing files and whether any were found. Forwarding can expose an indirect consumer. A module relationship alone leaves the specific imported binding unresolved.

**Observed** — Import consumers included an indirect reader via a forwarding file. [Publisher · User guide · L717](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L717) · [Technical specification · L602](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L602)

**Practical check** — Inspect the intermediate export and the final import. A consumer importing only a sibling declaration should count for the file without counting as a call to the target.

<a id="c23"></a>

### C23 · Locate references · find_references

Start from an identifier and inspect the files and locations associated with its use.

**Inputs and scope** — Supply one or several identifier spellings. Keep the original export name and any local alias available.

**How to read the result** — Classify the reported sites by their evidence, including imports and re-exports. A forwarding file can carry the identifier onward without executing anything. Name matches can cross unrelated declarations.

**Observed** — Identifier references included the forwarding module itself. [Publisher · User guide · L718](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L718) · [Technical specification · L621](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L621)

**Practical check** — Repeat for both spellings and follow each binding to its originating file. Use [C48](#c48) separately for invocation evidence.

<a id="c24"></a>

### C24 · Check for any use · check_references

Ask whether a candidate has visible consumers before investigating a change or removal.

**Inputs and scope** — Ask about one or several names and decide whether to include a content scan alongside structural references.

**How to read the result** — The published default adds textual mentions to import evidence. This widens recall for indirect uses but admits comments and unrelated names. Overlap between channels can describe the same line twice.

**Observed** — A use check identified the import despite an empty caller view. [Publisher · User guide · L719](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L719) · [Technical specification · L639](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L639)

**Practical check** — Compare with the structural-only result. Inspect the additional lines for an alias, a comment and a genuine call before using the report to assess deletion.

<a id="c42"></a>

### C42 · Trace file dependencies · get_dependency_graph

Follow imports outward from one file to see which modules it needs.

**Inputs and scope** — Anchor the graph at a file. Choose outgoing dependencies, incoming consumers or both and a documented depth of one to three steps.

**How to read the result** — Each edge represents a file dependency. At one step the neighbors are direct. A second step can reach a supplier through an intermediary. Reverse traversal changes the question without reversing the original import.

**Observed** — Forward dependencies from checkout included the domestic module. [Publisher · User guide · L720](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L720) · [Technical specification · L658](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L658)

**Practical check** — Follow checkout to the pricing file, then ask for consumers of that file. Check arrow direction in [C85](#c85) and use [C48](#c48) for actual calls.

<a id="c44"></a>

### C44 · Explore inheritance · get_class_hierarchy

Find the parents and descendants of a type and distinguish similarly named methods.

**Inputs and scope** — Name a class and verify which declaration it resolves to before following type relations.

**How to read the result** — Read upward for ancestors and downward for subclasses or implementors. The type relationship can account for an inherited method even when no new method body exists in the child.

**Observed** — The class tree linked the derived class to its parent. [Publisher · User guide · L732](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L732) · [Technical specification · L499](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L499)

**Practical check** — Contrast an inherited method, an override and an unrelated method of the same name. Open the declaring type for each before claiming an implementation.

<a id="c47"></a>

### C47 · Estimate change reach · get_blast_radius

Start with a symbol and ask which other parts of the project could be affected.

**Inputs and scope** — Start with a change target. If a name resolves to several declarations, narrow it before estimating consequences.

**How to read the result** — The public specification separates confirmed and possible dependents. It reports direct exposure separately and discounts distant layers by the reciprocal of distance raised to 0.7. A score summarizes graph evidence, not the probability of a failing build.

**Observed** — A name-only impact request stopped at two candidates. [Publisher · User guide · L721](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L721) · [Technical specification · L512](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L512)

**Practical check** — Use two functions with identical names and different consumers. Confirm only the intended branch is explored, then inspect one direct and one indirect dependency.

<a id="c48"></a>

### C48 · Trace callers and callees · get_call_hierarchy

Follow calls into or out of a selected function and inspect the reported sites.

**Inputs and scope** — Select a declaration, incoming callers or outgoing callees, and a depth. Use one level for immediate calls.

**How to read the result** — The guide distinguishes parsed calls from a text-based fallback. For deeper results follow the reported intermediate caller. A path through another function gives indirect reachability. It adds no direct call at the root. The guide puts nearer rows first and limits each direction to 100 by default. Zero requests all rows. Distinguish the total across depths from the direct count and check truncation per direction.

**Observed** — Direct calls were visible where renamed and forwarded calls were missed. [Publisher · User guide · L722](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L722)

**Practical check** — Compare a direct call, a local alias, a re-export and a string. Trace each binding to its declaration. When an expected edge is missing, check [C23](#c23) and [C20](#c20) before accepting absence.

<a id="c49"></a>

### C49 · Preview affected locations · get_impact_preview

Ask which files and symbols a proposed change could disturb before making it.

**Inputs and scope** — Choose the exact declaration considered for removal or renaming.

**How to read the result** — This preview follows call relationships beyond the target and reports affected locations. An unresolved first hop can hide the entire remaining path. The result depends on the available edges.

**Limited** — The impact preview returned no affected locations for the alias example. [Publisher · User guide · L724](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L724)

**Practical check** — Check the direct caller view and the import-based deletion assessment. If [C56](#c56) finds a consumer despite an empty preview, inspect the consumer before deciding what would break.

<a id="c58"></a>

### C58 · Find possible implementations · find_implementations

Identify other definitions that may serve the same role as a selected symbol.

**Inputs and scope** — Start with a contract, abstract member or method. Determine whether compiler or language-service evidence is available.

**How to read the result** — The guide distinguishes explicit implementation evidence and parsed inheritance from weaker shape or handler matches. A plausible candidate can share spelling without implementing the same contract.

**Observed** — The other price function was suggested by name similarity, without proof of a shared contract. [Publisher · User guide · L733](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L733)

**Practical check** — Check the declaring type, required member shape and actual binding. Preserve a same-name false positive alongside a confirmed implementor when evaluating precision.

<a id="workflow-6"></a>

## Context and handoff

**Can the next reader answer from this context alone?** Ask which price checkout uses. A complete answer needs the alias, the call and the current value. Capture the missing fact before measuring savings.

<a id="c26"></a>

### C26 · Collect selected source · get_context_bundle

Choose known symbols and request their supporting context together.

**Inputs and scope** — Start with known declarations and decide how much room to give their source and imported context.

**How to read the result** — The specification describes combining source with imports, deduplicating dependencies and optionally including callers. The optional budget report identifies included and excluded items. Selection can favor frequently imported material, reserve the primary item first or use signatures alone. The same selection can therefore yield different evidence.

**Observed** — A bundle for one selected symbol contained the domestic price. [Publisher · User guide · L701](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L701) · [Technical specification · L342](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L342)

**Practical check** — Ask for the actual price. Check whether the defining body fits, then whether the binding into checkout fits. A compact signature can answer a type question while omitting the value.

<a id="c76"></a>

### C76 · Pack relevant excerpts · get_ranked_context

Fit ranked source snippets into a requested context allowance for a query.

**Inputs and scope** — Describe the question, include known identifiers and specify the reading budget. Optional filters restrict declaration types and directories.

**How to read the result** — The guide prioritizes recognized exact names. Other candidates compete on lexical relevance, graph importance or both. The documented combined strategy packs ranked excerpts as space permits. A large body can crowd out a small but decisive binding.

**Observed** — Ranked excerpts exposed source but missed the alias binding. [Publisher · User guide · L702](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L702) · [Technical specification · L366](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L366)

**Practical check** — Ask which price checkout uses. Require the caller, import binding and selected body. If one is missing, narrow the request or fetch the missing span. Compare with [C26](#c26) when the target is already known.

<a id="c77"></a>

### C77 · Assemble a task briefing · assemble_task_context

Start from a natural-language task and gather orientation and supporting evidence in one response.

**Inputs and scope** — Describe a concrete task and set the available reading budget. Include any known target names.

**How to read the result** — The publisher describes classifying the intent, locating likely anchors and collecting evidence in stages suited to exploration, debugging, refactoring, extension, audit or review. Each contribution identifies its stage and origin.

**Observed** — Task-oriented context identified the checkout area but omitted the actual price. [Publisher · Capabilities · L17](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L17)

**Practical check** — Ask to diagnose an incorrect price, then ask to rename the same function. Inspect whether the first includes its value and the second includes consumers. A plausible task label alone establishes neither.

<a id="c31"></a>

### C31 · Resume working context · get_session_context

Recover which searches, reads and edits the current session has recorded.

**Inputs and scope** — Request the active session’s activity after searches, reads and explicit edit notifications.

**How to read the result** — The history separates queries, accessed paths and registered changes. Repeated searches can be grouped. An accessed file may only have been skimmed, and a registered edit records a notification.

**Observed** — Working context grouped repeated searches and recorded an explicit edit. [Publisher · User guide · L742](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L742)

**Practical check** — Repeat a query, open one result and register an edit to another file. Verify that each appears in the appropriate category before resuming the investigation.

<a id="c32"></a>

### C32 · Summarize a session · get_session_snapshot

Produce a concise recap for a reader who needs to pick up the investigation.

**Inputs and scope** — Ask for a compact account of work already done in this session.

**How to read the result** — The snapshot condenses explored material and recent searches into a resumption aid. It can omit details needed to justify a conclusion. Cross-session persistence was not established.

**Observed** — A session summary distinguished recent searches from explored files. [Publisher · User guide · L743](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L743)

**Practical check** — Have a second reader identify the last question and the next file to inspect. Reopen that file before carrying a previous conclusion forward.

<a id="c35"></a>

### C35 · Finalize an evidence-backed report · finalize_handoff

Combine a written conclusion with supporting references for a later reader.

**Inputs and scope** — Supply the project, audit question, authored sections and references to material retrieved in this session.

**How to read the result** — The publisher describes reference validation against session evidence. An unknown reference blocks completion. Successful assembly yields a receipt for a stable Markdown resource scoped to the session. The caller supplies the conclusions. A receipt can bind a specific range and digest to a snapshot and retrieval operation. Check its scope before citing the entire file.

**Permission only** — Writing an audit handoff required consent. [Publisher · Capabilities · L202](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L202) · [Capabilities · L206](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L206)

**Practical check** — Try a reference never retrieved, then a valid one. Check whether the cited lines actually support the claim. Save an authorized copy before ending the session if long-term access matters.

<a id="c36"></a>

### C36 · Catch up on a project · digest

Get a short orientation when returning and check whether there is an earlier visit to compare.

**Inputs and scope** — Select a project and establish whether an earlier visit exists to compare against.

**How to read the result** — The release note describes recording the first visit’s revision, then summarizing changes since the recorded revision alongside current hotspots and links to declarations. A first visit has no prior interval. The study did not verify later updates.

**Observed** — A first-visit briefing explained the absence of earlier state. [Publisher · CLI guide · L59](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CLI-AND-ENV.md?plain=1#L59) · [Release notes · L33147](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L33147)

**Practical check** — Record a known first visit, make one change and return. Verify the interval covered before interpreting silence as an uneventful period.

<a id="c38"></a>

### C38 · Tell the session about an edit · register_edit

Record changed paths so a continuing investigation can reconsider previous evidence.

**Inputs and scope** — Identify the project and paths already edited. Decide whether to request reindexing along with notification.

**How to read the result** — The guide distinguishes invalidating search results from refreshing the index. The visible edit list establishes receipt of the notification. It cannot certify a later source read.

**Observed** — Reporting an edit changed the session's edited-file list. [Publisher · User guide · L744](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L744)

**Practical check** — Change a value without changing the declaration name. Check activity with [C31](#c31), then read the value with [C16](#c16) before and after a targeted refresh.

<a id="workflow-7"></a>

## Editing and refactoring

**Can I change this without breaking a consumer?** Rename the definition and inspect the proposed import edit. Keep the local alias intact and avoid the unrelated namesake.

<a id="c55"></a>

### C55 · Check a proposed name · check_rename_safe

Look for conflicts before renaming a declaration.

**Inputs and scope** — Supply the selected declaration and proposed replacement name. Preserve the current file and consumer list for inspection.

**How to read the result** — The release note describes searching the defining file and its importers for a conflicting declaration. The useful result is the location of each conflict and the scope actually checked.

**Observed** — A proposed new name showed no collision across the files checked. [Publisher · Release notes · L34876](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34876)

**Practical check** — Try an occupied name in a consumer and a free one. Check aliases and related scopes manually. A collision-free name leaves the completeness of the edits open.

<a id="c56"></a>

### C56 · Check a proposed deletion · check_delete_safe

Identify outside uses that could break if a declaration disappeared.

**Inputs and scope** — Select the declaration being considered for removal. Check whether runtime inputs and entry-point information exist.

**How to read the result** — The advertised decision combines import consumers, references, unused-code signals, observed execution and possible entry roles. Inspect the blockers behind the recommendation. A single genuine dependent can outweigh an empty caller list.

**Observed** — Deletion advice identified a dependent file. [Publisher · Overview · L175](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/README.md?plain=1#L175)

**Practical check** — Compare a public entry function with a private unused helper. Require an explanation of external consumers and unresolved aliases before treating either as dispensable.

<a id="c57"></a>

### C57 · Check an interface edit · check_edit_safe

Look for dependent uses that may need changes when a function’s signature changes.

**Inputs and scope** — Choose a change target and distinguish an internal implementation change from a public signature change.

**How to read the result** — The assessment draws on caller exposure, complexity, test indicators and traffic. A signature-sensitive consumer can survive a body edit yet require coordination when arguments change.

**Observed** — Edit advice flagged the external use as sensitive to signature changes. [Publisher · Overview · L175](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/README.md?plain=1#L175)

**Practical check** — Read the consumer’s actual call and the relevant test. Identify separately what might fail at the interface and what might change in the returned result.

<a id="c59"></a>

### C59 · Plan a refactor · plan_refactoring

Inspect proposed changes to declarations and consumers before editing any source.

**Inputs and scope** — Select the target and operation. A rename needs a destination name, a move needs a destination location and a signature change needs the intended new contract.

**How to read the result** — The publisher describes proposed replacements coordinated across declarations, imports and uses, including potential new files. A proposal exposes intended changes without proving that they apply or compile.

**Observed** — Rename planning preserved the local alias and changed the imported name. [Publisher · Capabilities · L55](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L55) · [Capabilities · L55](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L55)

**Practical check** — For an aliased import, change the exported name and preserve the local binding. Verify untouched namesakes, references at the destination and absence of conflicting edits.

<a id="c61"></a>

### C61 · Find extraction opportunities · get_extraction_candidates

Identify complex functions worth reviewing for a possible split.

**Inputs and scope** — Choose a file and set lower bounds for complexity and caller count.

**How to read the result** — The advertised shortlist focuses on functions whose branching and reuse might justify extraction. Raising either minimum can remove otherwise interesting candidates.

**Limited** — A one-line function produced no extraction suggestions. [Publisher · User guide · L728](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L728)

**Practical check** — Compare a complex single-use function with a frequently called simple helper. Inspect captured state and dependency direction before proposing a shared destination.

<a id="workflow-8"></a>

## Change history and migration

**What changed between these two versions?** Change a function body without changing its name or signature. Verify both revision endpoints and distinguish presence from equivalent behavior.

<a id="c43"></a>

### C43 · Compare declarations across projects · get_symbol_diff

Separate added, removed and changed definitions between two indexed versions.

**Inputs and scope** — Select two indexed states. Record which is the baseline and which is the candidate, including their checkout identities.

**How to read the result** — Compare the declaration populations to distinguish additions, removals and changed matches. The comparison uses the supplied snapshots. It does not need to reconstruct the intervening commits.

**Observed** — Cross-index changes identified a new declaration and a changed function. [Publisher · User guide · L735](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L735) · [Technical specification · L679](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L679)

**Practical check** — Change a body while preserving its name and add a second declaration. Reverse the comparison. The addition should become a removal and the body difference should remain visible.

<a id="c50"></a>

### C50 · Trace the origin of a definition · get_symbol_provenance

Connect a declaration to its introduction and subsequent version history.

**Inputs and scope** — Choose a declaration with accessible Git history. Resolve namesakes and record the revision where the investigation starts.

**How to read the result** — The advertised history links revisions and authors to the declaration and categorizes apparent intent such as creation, repair or refactoring. Classification is an interpretation of change evidence.

**Observed** — The origin of the price function matched the initial commit. [Publisher · Capabilities · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L39)

**Practical check** — Verify the earliest cited revision and one later edit against their actual changes. A file’s first commit may predate the selected function.

<a id="c51"></a>

### C51 · Review a proposed change set · get_pr_risk_profile

Focus review on risk and affected definitions across a specific pair of revisions.

**Inputs and scope** — Establish the intended base and proposed tip before requesting a review of a change.

**How to read the result** — The publisher combines downstream exposure, branching, prior changes, missing test evidence and change volume. An incorrect revision interval undermines every component derived from the change set.

**Limited** — A change-risk request ignored the supplied base and compared the tip with itself. [Publisher · Capabilities · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L39) · [Capabilities · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L39)

**Practical check** — Verify both returned endpoints and the changed files. Reject a comparison of the tip with itself when a known edit separates the intended commits. Cross-check with [C78](#c78).

<a id="c63"></a>

### C63 · Inspect change frequency · get_churn_rate

Use commit history to identify files that change repeatedly.

**Inputs and scope** — Choose a file or declaration and fix the history window. The release note gives a default of 90 days.

**How to read the result** — The report distinguishes commits, distinct authors, first and last observed changes and a weekly rate. A shorter window can exclude the creation event and earlier contributors.

**Observed** — File history counted both commits to the example. [Publisher · Release notes · L34867](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34867)

**Practical check** — Compare file activity with the selected function’s history. Verify one commit that changed another function only before attributing all file churn to the target.

<a id="c64"></a>

### C64 · Review delivery history · get_delivery_metrics

Distinguish changes that persisted from changes followed by rework or reversal.

**Inputs and scope** — Select a Git history interval and record how much later history is available to observe rework.

**How to read the result** — The publisher classifies non-merge changes by whether they persist, are reverted or are touched again within a follow-up interval. Recent changes have had less time to accumulate contrary evidence.

**Observed** — The delivery summary classified both commits. Durability over time was untested. [Publisher · Capabilities · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L39)

**Practical check** — Contrast an explicit revert with a later extension to the same file. Inspect the actual changes before interpreting repeated work as wasted effort.

<a id="c65"></a>

### C65 · Check migration coverage · get_parity_map

Identify declarations that appear to have counterparts in another project and those still missing.

**Inputs and scope** — Choose the original and destination projects or subtrees. State which side defines the migration obligation.

**How to read the result** — The release note distinguishes matched, diverged, missing but referenced, unmatched without known consumers and destination-only declarations. Similar signatures and callees can suggest a renamed counterpart. Presence totals alone can obscure changed behavior.

**Observed** — Presence estimates counted all original declarations despite a changed body. [Publisher · Release notes · L27856](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L27856)

**Practical check** — Preserve a name and alter its return value, then rename a second function without changing its behavior. Check both pairings and outcomes separately. Review unmatched entry points before dropping them.

<a id="c78"></a>

### C78 · Locate changes between revisions · get_changed_symbols

Map a revision range to changed files and declarations for a focused review.

**Inputs and scope** — Use a locally indexed Git project and establish both revision endpoints. The published defaults run from the indexed revision to the current tip.

**How to read the result** — The report assigns changes to declarations. An unchanged body digest can support a rename inference. Optional downstream expansion adds consumers. A moved file needs comparison against its earlier path.

**Limited** — A revision comparison used identical endpoints and flagged the ignored option. [Publisher · User guide · L731](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L731) · [Technical specification · L578](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L578)

**Practical check** — Check the effective revisions before reading the classifications. Change only a body, then move the file separately. An ignored revision option invalidates the intended comparison.

<a id="workflow-9"></a>

## Design and maintainability

**Where should a reviewer spend time?** Compare a known cycle with an acyclic control. If no rules or history are available, require an explicit limitation before interpreting a clean report.

<a id="c33"></a>

### C33 · Assess a file before editing · get_file_risk

Combine incoming use, test indicators and history to focus review within one file.

**Inputs and scope** — Choose one file with indexed functions. Check whether history and recognizable tests are available.

**How to read the result** — The release note defines a health scale from zero to 100. Higher means healthier. Branching varies by function, while incoming imports, recent file changes and a test importing the file can affect several rows together.

**Observed** — File risk included incoming use, change history and test indicators. [Publisher · Release notes · L33026](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L33026)

**Practical check** — Compare two functions in the same file. A shared test indicator cannot establish that the specific branch being changed is exercised.

<a id="c34"></a>

### C34 · Compare health reports · diff_health_radar

Identify which dimensions changed between two assessments and which cannot be compared.

**Inputs and scope** — Supply the component measurements from two project health reports in chronological order.

**How to read the result** — This compares supplied reports without rescanning the project. Individual dimensions can move in opposite directions while the composite appears stable. A change of grade requires grades on both sides. The release note lists improvements and regressions only for movements exceeding three points. A smaller difference can still appear in the individual measurements.

**Observed** — Comparing a health report with itself supplied per-dimension changes. [Publisher · Release notes · L33123](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L33123)

**Practical check** — Compare a report to itself first. Expect zero change on comparable numeric axes. Preserve missing grades as unknown and check that periods and coverage agree before interpreting movement.

<a id="c52"></a>

### C52 · Identify dependency loops · get_dependency_cycles

Locate files that depend on each other through a circular path.

**Inputs and scope** — Use a project whose imports are represented in the index.

**How to read the result** — Look for a directed path that returns to its starting file. Two files sharing one dependency form a fork, which by itself cannot close a cycle.

**Limited** — No cycle appeared in the acyclic example. [Publisher · User guide · L727](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L727)

**Practical check** — Compare a simple chain with the same chain plus a return import. Verify each reported edge and distinguish a graph cycle from an observed runtime failure.

<a id="c53"></a>

### C53 · Measure module coupling · get_coupling_metrics

Separate dependencies a module needs from consumers that rely on it.

**Inputs and scope** — Supply the actual module path. The study succeeded with a file where a directory label failed.

**How to read the result** — Incoming coupling counts dependents and outgoing coupling counts dependencies. The instability measure describes how heavily the module depends outward relative to its total connections. A completely isolated module needs separate interpretation.

**Observed** — Module coupling distinguished one incoming dependency from zero outgoing ones. [Publisher · User guide · L726](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L726)

**Practical check** — Compare a leaf imported by checkout with checkout itself. Confirm the directions with [C42](#c42) and flag missing edges before interpreting an extreme score.

<a id="c54"></a>

### C54 · Check architecture rules · get_layer_violations

Test actual dependency directions against explicitly allowed boundaries.

**Inputs and scope** — First establish the project’s layer definitions, membership and allowed dependency direction.

**How to read the result** — The checker evaluates recognized imports against the declared policy. A dependency can be legal in one direction and prohibited in the other. Without rules the study had no policy to test.

**Limited** — No layering rules were active. An empty report cannot establish compliance. [Publisher · Configuration · L632](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CONFIGURATION.md?plain=1#L632)

**Practical check** — Use one allowed edge and one forbidden reverse edge. Require both endpoints to belong to known layers before accepting a clean report.

<a id="c62"></a>

### C62 · Inspect function complexity · get_symbol_complexity

Examine branching, nesting, length and parameters to understand one function’s review burden.

**Inputs and scope** — Select one indexed function or method. Verify that the reported span covers its implementation.

**How to read the result** — Read independent measures of decision paths, deepest nesting, argument count and length. A long sequence of straight-line operations can differ sharply from a short nested decision tree.

**Observed** — Complexity reporting distinguished branching, nesting, arguments and length. [Publisher · Release notes · L34866](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34866)

**Practical check** — Compare equivalent decisions written as early returns and nested alternatives. Record which measures move and whether the language recognizes each branch.

<a id="c67"></a>

### C67 · Assess structural concentration · get_architecture_metrics

See whether project size or dependency traffic is concentrated in a few modules.

**Inputs and scope** — Choose a project with an import graph and record which paths were indexed.

**How to read the result** — The published analysis uses Gini coefficients to distinguish even distributions from concentration of declarations, bytes, incoming use and outgoing dependencies. Dependency levels and longest chains describe depth. A large file can have little influence.

**Observed** — Architecture metrics distinguished file size distribution from dependency concentration. [Publisher · Release notes · L27802](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L27802)

**Practical check** — Compare a large isolated file with a tiny widely imported file. Check which measure each dominates and inspect the actual chain behind any reported depth.

<a id="c68"></a>

### C68 · Locate maintenance hotspots · get_hotspots

Find places where complexity and frequent edits may combine to raise maintenance cost.

**Inputs and scope** — Choose a project with Git history, a recent period and the number of results to inspect.

**How to read the result** — The catalog describes multiplying branching complexity by the logarithm of one plus the recent commit count. Frequent change raises the ranking with diminishing returns. Missing history undermines the comparison.

**Limited** — History-free inputs gave no hotspots and reported missing context. [Publisher · User guide · L725](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L725)

**Practical check** — Compare a frequently edited branch-heavy function with a complex untouched one. Confirm the period and underlying commits before using the shortlist to allocate review effort.

<a id="c69"></a>

### C69 · Summarize repository health · get_repo_health

Bring several indicators together to highlight areas for follow-up review.

**Inputs and scope** — Select a project and time window. Check history, graph coverage and the availability of test information.

**How to read the result** — The report combines project size, complexity, apparent unused code, frequent risky changes, dependency cycles and instability. The summary can aggregate measures with different denominators and missing inputs.

**Observed** — The project health summary flagged one unstable module. [Publisher · Release notes · L34869](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34869)

**Practical check** — Trace one flagged module back to [C53](#c53) and one hotspot to [C68](#c68). Keep missing history visible when comparing reports with [C34](#c34).

<a id="c72"></a>

### C72 · Rank important definitions · get_symbol_importance

Use relationships between symbols to identify likely starting points in an unfamiliar project.

**Inputs and scope** — Choose a project or narrower scope, ranking method and list length.

**How to read the result** — Incoming degree counts direct connections. PageRank also reflects the standing of the nodes providing those connections. Both concern import topology. They say little about actual request volume.

**Observed** — A graph-based importance ordering was produced. Its usefulness remains ungraded. [Publisher · User guide · L729](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L729) · [Technical specification · L534](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L534)

**Practical check** — Compare a utility used by many isolated files with a supplier used by one central module. Inspect the graph before treating a top result as a runtime bottleneck.

<a id="c82"></a>

### C82 · Discover structural groups · get_tectonic_map

Group related files to see boundaries that folder names alone may hide.

**Inputs and scope** — Choose an indexed project and note whether change history is available.

**How to read the result** — The publisher combines imports, shared references and files changing together to infer groups. A file can align with another group despite its directory. A central connector can link otherwise distinct groups.

**Observed** — Structural grouping anchored a group at checkout. [Publisher · Capabilities · L25](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L25)

**Practical check** — Inspect the concrete links joining two files. Repeat after excluding a mechanical change affecting many files. A suggested grouping alone cannot establish team ownership.

<a id="c85"></a>

### C85 · Visualize a graph · render_diagram

Turn a dependency result into a diagram description for review or documentation.

**Inputs and scope** — Start from an existing graph result. Choose a size bound and presentation suited to paths, hierarchy or risk.

**How to read the result** — The renderer identifies the graph type and emits a diagram description with a legend and counts. Under a node limit, pruning can remove peripheral nodes. The picture inherits upstream omissions.

**Observed** — A dependency graph could be turned into a flowchart description. [Publisher · Release notes · L34282](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34282)

**Practical check** — Check a known edge’s direction and compare retained and removed counts with the underlying graph. A missing node in the picture may still exist in the original result.

<a id="workflow-10"></a>

## Unused code and tests

**What might be safe to remove?** Add an entry point with no importers and a test-only caller. An empty caller list does not prove a function is unused.

<a id="c60"></a>

### C60 · Review unused-code evidence · get_dead_code_v2

Weigh several signs of reachability and surface uncertainty when evidence is weak.

**Inputs and scope** — Choose the project, confidence threshold and whether tests belong in the candidate population.

**How to read the result** — The conservative assessment weighs reachability from recognized roots, caller evidence, references and framework roles. Weak evidence can leave no candidates even when the import-only view lists several.

**Limited** — A conservative unused-symbol assessment found no candidates and warned of weak signals. [Publisher · User guide · L746](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L746)

**Practical check** — Compare [C75](#c75) on the same scope. Inspect a framework entry point and a disconnected helper separately. Record missing signals alongside the candidate count.

<a id="c66"></a>

### C66 · Survey decorators · get_decorator_census

Find how annotations are distributed across functions, classes and methods.

**Inputs and scope** — Select the project whose annotated declarations should be inventoried.

**How to read the result** — The census aggregates recognized decorators, annotations or attributes attached to indexed declarations. The resulting frequency describes indexed uses of a marker. Dynamically registered behavior can escape that view.

**Observed** — Decorator reporting identified the single static method. [Publisher · Release notes · L27829](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L27829)

**Practical check** — Compare a decorated method with an otherwise identical plain method. Open the reported owner and verify that the annotation belongs to it.

<a id="c70"></a>

### C70 · Find gaps in test reach · get_untested_symbols

Find definitions that the available test relationships do not reach.

**Inputs and scope** — Choose a project containing recognizable tests and indexed production declarations.

**How to read the result** — The publisher uses test-file recognition and import reachability to locate declarations without a visible route from tests. A route can exist even when no assertion ever exercises the target.

**Limited** — All five declarations lacked test reachability in the test-free folder. [Publisher · Capabilities · L25](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L25) · [Capabilities · L25](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L25)

**Practical check** — Compare an imported but uncalled helper, a directly tested helper and an isolated helper. Keep static reachability separate from executed lines and asserted outcomes.

<a id="c75"></a>

### C75 · Screen for unused code · find_dead_code

Generate an initial list of files or declarations with little visible incoming use.

**Inputs and scope** — Choose individual declarations or whole files. Specify extra entry paths for unconventional frameworks and set a confidence floor.

**How to read the result** — The specification starts from recognized roots and importer evidence. The default 0.8 threshold can omit cases whose only consumers are themselves suspected dead. A file qualifies only when all its declarations qualify.

**Observed** — A separate unused-code view flagged four declarations without importers. [Publisher · User guide · L730](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L730) · [Technical specification · L555](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L555)

**Practical check** — Inspect an unimported startup function and a file mixing a used and unused helper. Compare with [C60](#c60), then revise the root set before treating a candidate as removable.

<a id="workflow-11"></a>

## Runtime and request paths

**Which paths actually ran?** Contrast missing runtime input with a known observed request. Successful ingestion and live route tracing remain unverified in this study.

<a id="c06"></a>

### C06 · Import execution evidence · import_runtime_signal

Associate an application’s own runtime observations with its indexed declarations.

**Inputs and scope** — Select an existing project and supply an authorized execution record. Keep the project revision and collection interval with that input.

**How to read the result** — The release note describes mapping OpenTelemetry spans by path, line and function, then reporting mapped and unresolved items, reasons and redaction counts. The study stopped before ingestion. Duplicate handling and mapping accuracy remain unknown.

**Permission only** — Loading runtime observations required consent. [Publisher · Release notes · L32460](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32460)

**Practical check** — Use a permitted record with one known location and one unmappable location. Reconcile both using [C07](#c07) before interpreting [C08](#c08) or [C09](#c09).

<a id="c07"></a>

### C07 · Check execution coverage · get_runtime_coverage

Separate declarations seen running from those known only through static inspection.

**Inputs and scope** — Choose the project or narrow the request to a file after importing observations.

**How to read the result** — Separate declarations with evidence from those without it. Inspect unmatched execution locations separately. They sit outside the successful mapping count and can explain apparent gaps.

**Limited** — With no execution input, every declaration remained unconfirmed. [Publisher · Release notes · L32388](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32388)

**Practical check** — Compare the reported denominator with the file outline. A file with ten declarations and one observed declaration offers evidence for that one only.

<a id="c08"></a>

### C08 · Find frequently executed code · find_hot_paths

Prioritize functions that appear often in recorded execution data.

**Inputs and scope** — Select a project with mapped executions and a result limit. The release note describes a default of 20 and an optional case-insensitive name fragment.

**How to read the result** — Order declarations by accumulated hits. Timing percentiles describe typical and slower observations, while source and recency indicate which runs contributed. A high count and high latency answer different questions.

**Limited** — There were no frequently executed paths to display. [Publisher · Release notes · L32394](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32394)

**Practical check** — Contrast a frequent cheap operation with a rare slow one. Inspect the time distribution before choosing a performance investigation. A ranked declaration alone gives no complete call sequence.

<a id="c09"></a>

### C09 · Find inactive paths · find_unused_paths

Look for previously observed code that has gone quiet over a chosen period.

**Inputs and scope** — Choose a project and observation window. Establish that relevant traffic was actually collected.

**How to read the result** — The advertised filter looks for absent or old hits. A declaration used before the window can qualify even though it has executed in the past. The release note describes a 90-day default, exclusion of tests and entry files by default and suppression of all candidates when execution data is entirely absent.

**Limited** — No unused paths were reported either. Silence cannot prove usage. [Publisher · Release notes · L32400](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32400)

**Practical check** — Move the window across a known execution and check whether the classification changes. Missing instrumentation, seasonal use and genuinely unused code can look alike.

<a id="c10"></a>

### C10 · Review data removal · get_redaction_log

Check which categories of sensitive information were removed from imported observations.

**Inputs and scope** — Select the project after an authorized import in which redaction was enabled.

**How to read the result** — The report aggregates redactions by pattern. Counts indicate which rules fired. They cannot establish that every sensitive value was detected or that each match represents a different person.

**Limited** — No redactions appeared in a session without imported observations. [Publisher · Release notes · L32257](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32257)

**Practical check** — Use synthetic markers from two categories. Reconcile the rule counts with the known markers and distinguish zero imports from a processed record with zero matches.

<a id="c83"></a>

### C83 · Trace an application flow · get_signal_chains

Start at a recognized entry point and follow a request through related code.

**Inputs and scope** — Choose all recognizable entry points, a category such as HTTP or scheduled work, or a particular declaration to locate in the paths.

**How to read the result** — Discovery starts at recognized handlers and follows outgoing calls toward leaves. A focused lookup asks which chains contain the chosen declaration. An isolated result can reflect an unrecognized entry or missing call edge.

**Limited** — No request chain was reported without recognizable entry points. [Publisher · Capabilities · L25](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L25) · [Release notes · L34287](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34287)

**Practical check** — Start at a known handler and trace a helper, then ask for chains containing the helper. Reconcile both directions. Static paths cannot establish that a request actually ran.

<a id="c84"></a>

### C84 · Assess one endpoint · get_endpoint_impact

Choose a route or handler and investigate the code that may be affected by changing it.

**Inputs and scope** — Identify an HTTP method and route together or select the handler declaration directly.

**How to read the result** — The guide groups results by matched handler with importing files, callers and associated templates. Caller depth defaults to two. The closest entries are shown first and a limit can hide part of the total.

**Limited** — The route query reported no matching endpoint. [Publisher · User guide · L723](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L723)

**Practical check** — Compare two methods sharing the same path. If route discovery fails, try the known handler. Preserve the distinction between no handler found and a known handler with no visible consumers.

<a id="workflow-12"></a>

## Projects and workspaces

**Where are the boundaries between packages?** Compare two unrelated folders with two projects that share a contract. Check package metadata before interpreting an empty map.

<a id="c80"></a>

### C80 · Map dependencies between projects · get_cross_repo_map

See how separately indexed repositories use each other’s packages.

**Inputs and scope** — Use the inventory of indexed projects or focus on a single project. Establish recognizable package identities first.

**How to read the result** — The map links packages to their suppliers and consumers across roots. Two copies of the same code do not necessarily declare a dependency on each other.

**Observed** — Project mapping listed two roots with no declared package dependencies. [Publisher · Release notes · L34939](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34939)

**Practical check** — Compare two unrelated copies with a consumer that explicitly depends on the supplier package. Check direction and unresolved external packages before claiming isolation.

<a id="c81"></a>

### C81 · Find shared expectations · get_group_contracts

Look across projects for recurring conventions or contracts that changes should respect.

**Inputs and scope** — Choose the participating projects together. Include both producers and consumers of the suspected shared API.

**How to read the result** — The advertised analysis ranks shared declarations and distinguishes established contracts, exposed internals, apparently abandoned contracts and version disagreements. Historical stability and available usage evidence can inform the classification.

**Limited** — No shared contract was reported for the two local copies. [Publisher · Capabilities · L7](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L7)

**Practical check** — Compare one intentionally shared API with two unrelated same-name helpers. Verify an actual cross-project consumer and both versions before accepting a compatibility warning.

<a id="c86"></a>

### C86 · Identify project infrastructure · get_project_intel

Survey deployment and configuration signals that help explain how a project is operated.

**Inputs and scope** — Select the project root or narrow the request to a workspace member. Check that relevant configuration files were included.

**How to read the result** — The published categories cover build tasks, package scripts, containers, deployment manifests, automation and environment templates. The inventory describes declared configuration. Actual deployment state requires separate evidence.

**Limited** — Project discovery reported empty infrastructure categories in the tiny folder. [Publisher · Release notes · L34277](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34277)

**Practical check** — Compare a root build declaration with a member-specific one. Check which path contributed each result before attributing a project-wide setting to one member.

<a id="c87"></a>

### C87 · Discover workspaces · list_workspaces

Find package boundaries and workspace managers inside a multi-package repository.

**Inputs and scope** — Choose the indexed monorepo root. Identify the expected workspace manager and membership declarations.

**How to read the result** — The advertised result identifies detected workspace organization and member paths. These paths can scope later project inspection. An undetected manager leaves membership uncertain.

**Limited** — No workspace manager was detected in the base folder. [Publisher · Release notes · L31380](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L31380)

**Practical check** — Compare a declared member with a neighboring folder outside the declared set. Use the returned member path in [C86](#c86) and verify the resulting scope.

<a id="workflow-13"></a>

## Diagnostics and tuning

**Why is the agent struggling to find evidence?** Repeat a failed search, inspect the recorded scope and separate a missing baseline from a measured failure. Validate provider costs in a separate trial.

<a id="c27"></a>

### C27 · Review session activity · get_session_stats

Inspect the amount of work performed and the service’s own usage estimates.

**Inputs and scope** — Read the current session’s accounting after a known group of operations.

**How to read the result** — The figures describe activity and estimated response costs or avoided reading under the tool’s comparison assumptions. Counts may reflect repeated requests. The session boundary matters.

**Observed** — Session accounting reported call and response estimates. Billing was not checked. [Publisher · User guide · L752](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L752) · [Technical specification · L694](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L694)

**Practical check** — Record before and after the same lookup twice. Keep estimated response volume separate from client prompts, provider caching, billed tokens and correctness.

<a id="c28"></a>

### C28 · Diagnose slow operations · analyze_perf

Break response times down by operation to decide where to investigate latency.

**Inputs and scope** — The default period is the current session. Longer windows require recorded telemetry. Restrict the report to one operation or compare the slowest operations, with 20 entries by default.

**How to read the result** — The slowest list uses the 95th percentile. Per-operation reports distinguish median latency, slow-tail latency, worst cases, errors and cache outcomes. A fast aggregate can hide an expensive action or frequent early failures.

**Observed** — Performance reporting separated operations and their observed timings. [Publisher · User guide · L753](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L753) · [Technical specification · L702](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L702)

**Practical check** — Check the sample count and error rate first. Compare the same action on the same input under comparable cache conditions before drawing a speed conclusion.

<a id="c29"></a>

### C29 · Check semantic search stability · check_embedding_drift

Compare current embedding behavior with a saved baseline to detect drift.

**Inputs and scope** — Establish a reference with a known embedding provider and model before checking a later configuration.

**How to read the result** — The documented check embeds a fixed panel of 16 strings again. The largest cosine distance from its reference triggers concern above the configured limit, initially 0.05. Replacing the baseline changes future comparisons.

**Limited** — Drift assessment needed a preexisting reference sample. [Publisher · User guide · L755](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L755) · [Technical specification · L738](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L738)

**Practical check** — Preserve the old baseline until a model change is understood. Missing baseline, unchanged vectors and changed vectors are three distinct outcomes. Retrieval quality still needs a task check.

<a id="c30"></a>

### C30 · Adjust search preferences · tune_weights

Use prior retrieval feedback to adapt ranking for a particular project.

**Inputs and scope** — Select the project explicitly and prefer a preview before authorizing a persistent change.

**How to read the result** — The published tuner compares mean confidence with and without semantic retrieval. The documented default requires 50 events. A gap above 0.05 in magnitude can move the semantic contribution by 0.05 within 0.1–0.8. Explicit query choices can bypass the learned default.

**Permission only** — Learning search preferences required consent. [Publisher · User guide · L754](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L754) · [Technical specification · L718](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md?plain=1#L718)

**Practical check** — Inspect eligibility and proposed direction first. Compare known answers on held-out tasks. A confidence increase alone cannot establish more accurate retrieval.

<a id="c39"></a>

### C39 · Check the summary provider · test_summarizer

Test whether the configured description service can answer before requesting bulk summaries.

**Inputs and scope** — Establish that the diagnostic is enabled and a summarization provider is configured. Running it can contact that provider.

**How to read the result** — The advertised probe sends one request and reports provider identity, elapsed time and success or failure information. Discovery of the action does not establish that the current configuration permits it.

**Advertised** — Provider connectivity for summaries was outside the offline study. [Publisher · Release notes · L34959](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34959)

**Practical check** — Distinguish a hidden diagnostic, missing configuration, failed request and usable response. Even success leaves summary accuracy on project material untested.

<a id="c40"></a>

### C40 · Review agent instructions · audit_agent_config

Look for redundant or outdated project instructions that may waste an agent’s context.

**Inputs and scope** — Choose the project or working directory whose agent instructions should be reviewed.

**How to read the result** — The guide describes checking instruction size, repetition, stale references and rules applied too broadly. A report depends on which files the tool actually discovers.

**Limited** — The configuration review found no agent files in the clean workspace. [Publisher · User guide · L685](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L685)

**Practical check** — Include a known active reference and a deliberately obsolete one. Confirm the file was read and check the intended scope before removing repeated instructions.

<a id="c41"></a>

### C41 · Investigate repeated misses · suggest_corrections

Use recorded retrieval activity to suggest corrections when searches repeatedly fail.

**Inputs and scope** — Use a project with recorded search activity, including unsuccessful attempts and subsequent reformulations.

**How to read the result** — The publisher describes looking for repeated retrieval difficulty and prioritizing suggested corrections. A follow-up can indicate a failed search or simply a new question. No correction was established on empty history.

**Limited** — Guidance about unsuccessful retrieval lacked activity data. [Publisher · Capabilities · L70](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L70)


**Practical check** — Compare a typo followed by a correction with two intentional refinements. Require the suggestion to identify the relevant attempts before accepting the diagnosis.