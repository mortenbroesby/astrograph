# Functionality · jCodeMunch MCP 1.108.501

[Start with a task](README.md) · [Evidence and limits](sources.md) · [Astrograph assessment](assessment.md)

The feature description explains the intended use. The study line reports what the observer actually saw. A link gives the pinned publisher reference.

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

### C89 · Change visible tool scope

Choose a smaller or broader discovery setting for the current client.

**Observed** — Three visibility settings retained the same initial six entry points. [Publisher · User guide · L745](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L745)

<a id="c90"></a>

### C90 · Declare the active model

Tell the service which model is being used so supported discovery settings can adapt.

**Observed** — Announcing a synthetic model left the current visibility setting unchanged. [Publisher · Configuration · L573](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CONFIGURATION.md?plain=1#L573)

<a id="c91"></a>

### C91 · Get agent usage guidance

Request the publisher’s current instructions for agents using the service.

**Advertised** — Agent guidance was listed. No vendor instructions were imported into the handoff. [Publisher · User guide · L745](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L745)

<a id="c46"></a>

### C46 · Suggest first searches

Use the indexed project’s contents to propose where an unfamiliar reader could begin.

**Observed** — Exploration suggestions included a breakdown by language and declaration category. [Publisher · User guide · L691](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L691)

<a id="c37"></a>

### C37 · Plan an investigation

Turn a broad question into candidate files, declarations and follow-up reads.

**Observed** — A suggested reading plan listed both price candidates without their bodies. [Publisher · User guide · L741](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L741)

<a id="workflow-2"></a>

## Indexing and scope

**Which checkout am I searching?** Edit a file, restore its timestamp and inspect it again. Require the current value or an explicit refusal. Repeat in two same-named folders.

<a id="c01"></a>

### C01 · Index a remote project

Start from a hosted repository and make its code searchable without preparing a local checkout yourself.

**Permission only** — External repository ingestion requires an explicit change request. [Publisher · User guide · L678](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L678)

<a id="c02"></a>

### C02 · Index a working folder

Choose a checkout and see which files, languages and definitions became available for search.

**Observed** — A local index reported visible files, declarations and reasons for skips. [Publisher · User guide · L679](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L679)

<a id="c03"></a>

### C03 · Fill missing descriptions

Add short explanations to an existing index so a reader can screen candidates before opening source.

**Permission only** — Adding summaries to an existing project required consent. [Publisher · Release notes · L34893](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34893)

<a id="c04"></a>

### C04 · Refresh a single file

After saving one edit, update the affected file without requesting a full project scan.

**Observed** — Refreshing one edited file exposed the new price. [Publisher · User guide · L680](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L680)

<a id="c05"></a>

### C05 · Look inside a dependency

Bring an external package into scope to follow a call beyond the application boundary.

**Permission only** — Bringing in a dependency required consent. [Publisher · Capabilities · L27](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L27)

<a id="c11"></a>

### C11 · List prepared projects

See the available project identities before choosing a search scope.

**Observed** — The project list distinguished the two workspace identities. [Publisher · User guide · L682](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L682)

<a id="c12"></a>

### C12 · Check automatic refresh

Ask whether file monitoring is active and which folders it covers.

**Limited** — Watch status was indeterminate when the service check failed. [Publisher · CLI guide · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CLI-AND-ENV.md?plain=1#L39)

<a id="c13"></a>

### C13 · Identify a checkout

Turn a folder location into a specific indexed project and check that it is available.

**Observed** — Resolving the indexed folder reported it ready to load. [Publisher · User guide · L683](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L683)

<a id="c19"></a>

### C19 · Forget a prepared project

Remove a disposable index so later searches cannot silently reuse it.

**Observed** — Removing a disposable index emptied the listing and the prior selection failed. [Publisher · User guide · L684](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L684)

<a id="c79"></a>

### C79 · Prepare semantic retrieval

Precompute representations of symbols for searches that rely on similarity in meaning.

**Permission only** — Preparing vector representations required consent. [Publisher · User guide · L681](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L681)

<a id="workflow-3"></a>

## Browsing and reading

**What does this file actually contain?** Ask for both the overloads and the implementation. A correct body can still omit the public contract.

<a id="c21"></a>

### C21 · Survey a repository

Get an initial breakdown of files, languages and declarations before choosing a path.

**Observed** — A project summary grouped indexed files and symbols by language and location. [Publisher · User guide · L692](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L692)

<a id="c14"></a>

### C14 · Browse a file tree

Walk through folders and files to narrow a large project to a likely area.

**Observed** — The tree separated the nested source from top-level files. [Publisher · User guide · L693](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L693)

<a id="c15"></a>

### C15 · Outline one file

List declarations, their locations and enclosing types without opening every body.

**Observed** — Outlines retained the Vue declaration even where expansion was empty. [Publisher · User guide · L694](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L694)

<a id="c74"></a>

### C74 · Build a ranked project map

Put likely entry files and their important symbols first when space is limited.

**Observed** — A ranked file map placed the imported domestic module first. [Publisher · Capabilities · L7](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L7)

<a id="c16"></a>

### C16 · Read a declaration

Select a particular symbol and request its implementation, file and line span.

**Observed** — Selection returned excerpts with file and line information, sometimes missing modifiers. [Publisher · User guide · L700](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L700)

<a id="c17"></a>

### C17 · Read a line range

Recover surrounding imports, signatures or code omitted from a symbol excerpt.

**Observed** — A file range recovered overloads and the Vue implementation. [Publisher · User guide · L703](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L703)

<a id="workflow-4"></a>

## Search and filtering

**How do I find code when I know only part of its name?** Search for two functions with the same name. Require explicit paths. For a miss, check whether the file was in scope.

<a id="c18"></a>

### C18 · Search by symbol

Look for named declarations and narrow ambiguous candidates by location or kind.

**Observed** — Partial and mixed-case searches found duplicate declarations. [Publisher · User guide · L709](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L709)

<a id="c20"></a>

### C20 · Search literal text

Locate strings, comments and other occurrences that have no declaration of their own.

**Observed** — Literal search marked a capped result and reported further occurrences. [Publisher · User guide · L710](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L710)

<a id="c25"></a>

### C25 · Find a data column

Search column metadata across supported data models to locate a field by name.

**Limited** — Column search requested metadata absent from a plain TypeScript project. [Publisher · User guide · L711](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L711)

<a id="c71"></a>

### C71 · Search by syntax pattern

Locate a structural pattern, such as deeply nested control flow, regardless of exact wording.

**Limited** — A recognized nesting check found no deep branches. Arbitrary search text was rejected. [Publisher · Capabilities · L43](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L43)

<a id="c88"></a>

### C88 · Combine search constraints

Narrow a set of declarations by multiple characteristics in a single request.

**Observed** — A declaration-kind filter returned functions. A file equality filter yielded no matches even for the known domestic path. [Publisher · Capabilities · L47](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L47)

<a id="c45"></a>

### C45 · Find related declarations

Use a known symbol as a starting point for discovering related candidates.

**Observed** — A related declaration shared a name but served a different price. [Publisher · User guide · L734](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L734)

<a id="c73"></a>

### C73 · Find structurally similar code

Look for clusters of definitions that may be candidates for consolidation.

**Limited** — Structural similarity returned no clusters on the small fixture. [Publisher · Capabilities · L7](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L7)

<a id="workflow-5"></a>

## Relationships and impact

**Who really calls this function?** Compare a direct call, a renamed import, a re-export and a comment. Grade bindings separately from text matches.

<a id="c22"></a>

### C22 · Find importing files

Start from a module and locate files that consume its exports.

**Observed** — Import consumers included an indirect reader via a forwarding file. [Publisher · User guide · L717](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L717)

<a id="c23"></a>

### C23 · Locate references

Start from an identifier and inspect the files and locations associated with its use.

**Observed** — Identifier references included the forwarding module itself. [Publisher · User guide · L718](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L718)

<a id="c24"></a>

### C24 · Check for any use

Ask whether a candidate has visible consumers before investigating a change or removal.

**Observed** — A use check identified the import despite an empty caller view. [Publisher · User guide · L719](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L719)

<a id="c42"></a>

### C42 · Trace file dependencies

Follow imports outward from one file to see which modules it needs.

**Observed** — Forward dependencies from checkout included the domestic module. [Publisher · User guide · L720](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L720)

<a id="c44"></a>

### C44 · Explore inheritance

Find the parents and descendants of a type and distinguish similarly named methods.

**Observed** — The class tree linked the derived class to its parent. [Publisher · User guide · L732](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L732)

<a id="c47"></a>

### C47 · Estimate change reach

Start with a symbol and ask which other parts of the project could be affected.

**Observed** — A name-only impact request stopped at two candidates. [Publisher · User guide · L721](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L721)

<a id="c48"></a>

### C48 · Trace callers and callees

Follow calls into or out of a selected function and inspect the reported sites.

**Observed** — Direct calls were visible where renamed and forwarded calls were missed. [Publisher · User guide · L722](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L722)

<a id="c49"></a>

### C49 · Preview affected locations

Ask which files and symbols a proposed change could disturb before making it.

**Limited** — The impact preview returned no affected locations for the alias example. [Publisher · User guide · L724](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L724)

<a id="c58"></a>

### C58 · Find possible implementations

Identify other definitions that may serve the same role as a selected symbol.

**Observed** — The other price function was suggested by name similarity, without proof of a shared contract. [Publisher · User guide · L733](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L733)

<a id="workflow-6"></a>

## Context and handoff

**Can the next reader answer from this context alone?** Ask which price checkout uses. A complete answer needs the alias, the call and the current value. Capture the missing fact before measuring savings.

<a id="c26"></a>

### C26 · Collect selected source

Choose known symbols and request their supporting context together.

**Observed** — A bundle for one selected symbol contained the domestic price. [Publisher · User guide · L701](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L701)

<a id="c76"></a>

### C76 · Pack relevant excerpts

Fit ranked source snippets into a requested context allowance for a query.

**Observed** — Ranked excerpts exposed source but missed the alias binding. [Publisher · User guide · L702](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L702)

<a id="c77"></a>

### C77 · Assemble a task briefing

Start from a natural-language task and gather orientation and supporting evidence in one response.

**Observed** — Task-oriented context identified the checkout area but omitted the actual price. [Publisher · Capabilities · L17](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L17)

<a id="c31"></a>

### C31 · Resume working context

Recover which searches, reads and edits the current session has recorded.

**Observed** — Working context grouped repeated searches and recorded an explicit edit. [Publisher · User guide · L742](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L742)

<a id="c32"></a>

### C32 · Summarize a session

Produce a concise recap for a reader who needs to pick up the investigation.

**Observed** — A session summary distinguished recent searches from explored files. [Publisher · User guide · L743](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L743)

<a id="c35"></a>

### C35 · Finalize an evidence-backed report

Combine a written conclusion with supporting references for a later reader.

**Permission only** — Writing an audit handoff required consent. [Publisher · Capabilities · L202](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L202)

<a id="c36"></a>

### C36 · Catch up on a project

Get a short orientation when returning and check whether there is an earlier visit to compare.

**Observed** — A first-visit briefing explained the absence of earlier state. [Publisher · CLI guide · L59](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CLI-AND-ENV.md?plain=1#L59)

<a id="c38"></a>

### C38 · Tell the session about an edit

Record changed paths so a continuing investigation can reconsider previous evidence.

**Observed** — Reporting an edit changed the session's edited-file list. [Publisher · User guide · L744](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L744)

<a id="workflow-7"></a>

## Editing and refactoring

**Can I change this without breaking a consumer?** Rename the definition and inspect the proposed import edit. Keep the local alias intact and avoid the unrelated namesake.

<a id="c55"></a>

### C55 · Check a proposed name

Look for conflicts before renaming a declaration.

**Observed** — A proposed new name showed no collision across the files checked. [Publisher · Release notes · L34876](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34876)

<a id="c56"></a>

### C56 · Check a proposed deletion

Identify outside uses that could break if a declaration disappeared.

**Observed** — Deletion advice identified a dependent file. [Publisher · Overview · L175](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/README.md?plain=1#L175)

<a id="c57"></a>

### C57 · Check an interface edit

Look for dependent uses that may need changes when a function’s signature changes.

**Observed** — Edit advice flagged the external use as sensitive to signature changes. [Publisher · Overview · L175](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/README.md?plain=1#L175)

<a id="c59"></a>

### C59 · Plan a refactor

Inspect proposed changes to declarations and consumers before editing any source.

**Observed** — Rename planning preserved the local alias and changed the imported name. [Publisher · Capabilities · L55](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L55)

<a id="c61"></a>

### C61 · Find extraction opportunities

Identify complex functions worth reviewing for a possible split.

**Limited** — A one-line function produced no extraction suggestions. [Publisher · User guide · L728](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L728)

<a id="workflow-8"></a>

## Change history and migration

**What changed between these two versions?** Change a function body without changing its name or signature. Verify both revision endpoints and distinguish presence from equivalent behavior.

<a id="c43"></a>

### C43 · Compare declarations across projects

Separate added, removed and changed definitions between two indexed versions.

**Observed** — Cross-index changes identified a new declaration and a changed function. [Publisher · User guide · L735](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L735)

<a id="c50"></a>

### C50 · Trace the origin of a definition

Connect a declaration to its introduction and subsequent version history.

**Observed** — The origin of the price function matched the initial commit. [Publisher · Capabilities · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L39)

<a id="c51"></a>

### C51 · Review a proposed change set

Focus review on risk and affected definitions across a specific pair of revisions.

**Limited** — A change-risk request ignored the supplied base and compared the tip with itself. [Publisher · Capabilities · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L39)

<a id="c63"></a>

### C63 · Inspect change frequency

Use commit history to identify files that change repeatedly.

**Observed** — File history counted both commits to the example. [Publisher · Release notes · L34867](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34867)

<a id="c64"></a>

### C64 · Review delivery history

Distinguish changes that persisted from changes followed by rework or reversal.

**Observed** — The delivery summary classified both commits. Durability over time was untested. [Publisher · Capabilities · L39](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L39)

<a id="c65"></a>

### C65 · Check migration coverage

Identify declarations that appear to have counterparts in another project and those still missing.

**Observed** — Presence estimates counted all original declarations despite a changed body. [Publisher · Release notes · L27856](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L27856)

<a id="c78"></a>

### C78 · Locate changes between revisions

Map a revision range to changed files and declarations for a focused review.

**Limited** — A revision comparison used identical endpoints and flagged the ignored option. [Publisher · User guide · L731](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L731)

<a id="workflow-9"></a>

## Design and maintainability

**Where should a reviewer spend time?** Compare a known cycle with an acyclic control. If no rules or history are available, require an explicit limitation before interpreting a clean report.

<a id="c33"></a>

### C33 · Assess a file before editing

Combine incoming use, test indicators and history to focus review within one file.

**Observed** — File risk included incoming use, change history and test indicators. [Publisher · Release notes · L33026](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L33026)

<a id="c34"></a>

### C34 · Compare health reports

Identify which dimensions changed between two assessments and which cannot be compared.

**Observed** — Comparing a health report with itself supplied per-dimension changes. [Publisher · Release notes · L33123](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L33123)

<a id="c52"></a>

### C52 · Identify dependency loops

Locate files that depend on each other through a circular path.

**Limited** — No cycle appeared in the acyclic example. [Publisher · User guide · L727](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L727)

<a id="c53"></a>

### C53 · Measure module coupling

Separate dependencies a module needs from consumers that rely on it.

**Observed** — Module coupling distinguished one incoming dependency from zero outgoing ones. [Publisher · User guide · L726](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L726)

<a id="c54"></a>

### C54 · Check architecture rules

Test actual dependency directions against explicitly allowed boundaries.

**Limited** — No layering rules were active. An empty report cannot establish compliance. [Publisher · Configuration · L632](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CONFIGURATION.md?plain=1#L632)

<a id="c62"></a>

### C62 · Inspect function complexity

Examine branching, nesting, length and parameters to understand one function’s review burden.

**Observed** — Complexity reporting distinguished branching, nesting, arguments and length. [Publisher · Release notes · L34866](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34866)

<a id="c67"></a>

### C67 · Assess structural concentration

See whether project size or dependency traffic is concentrated in a few modules.

**Observed** — Architecture metrics distinguished file size distribution from dependency concentration. [Publisher · Release notes · L27802](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L27802)

<a id="c68"></a>

### C68 · Locate maintenance hotspots

Find places where complexity and frequent edits may combine to raise maintenance cost.

**Limited** — History-free inputs gave no hotspots and reported missing context. [Publisher · User guide · L725](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L725)

<a id="c69"></a>

### C69 · Summarize repository health

Bring several indicators together to highlight areas for follow-up review.

**Observed** — The project health summary flagged one unstable module. [Publisher · Release notes · L34869](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34869)

<a id="c72"></a>

### C72 · Rank important definitions

Use relationships between symbols to identify likely starting points in an unfamiliar project.

**Observed** — A graph-based importance ordering was produced. Its usefulness remains ungraded. [Publisher · User guide · L729](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L729)

<a id="c82"></a>

### C82 · Discover structural groups

Group related files to see boundaries that folder names alone may hide.

**Observed** — Structural grouping anchored a group at checkout. [Publisher · Capabilities · L25](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L25)

<a id="c85"></a>

### C85 · Visualize a graph

Turn a dependency result into a diagram description for review or documentation.

**Observed** — A dependency graph could be turned into a flowchart description. [Publisher · Release notes · L34282](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34282)

<a id="workflow-10"></a>

## Unused code and tests

**What might be safe to remove?** Add an entry point with no importers and a test-only caller. An empty caller list does not prove a function is unused.

<a id="c60"></a>

### C60 · Review unused-code evidence

Weigh several signs of reachability and surface uncertainty when evidence is weak.

**Limited** — A conservative unused-symbol assessment found no candidates and warned of weak signals. [Publisher · User guide · L746](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L746)

<a id="c66"></a>

### C66 · Survey decorators

Find how annotations are distributed across functions, classes and methods.

**Observed** — Decorator reporting identified the single static method. [Publisher · Release notes · L27829](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L27829)

<a id="c70"></a>

### C70 · Find gaps in test reach

Find definitions that the available test relationships do not reach.

**Limited** — All five declarations lacked test reachability in the test-free folder. [Publisher · Capabilities · L25](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L25)

<a id="c75"></a>

### C75 · Screen for unused code

Generate an initial list of files or declarations with little visible incoming use.

**Observed** — A separate unused-code view flagged four declarations without importers. [Publisher · User guide · L730](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L730)

<a id="workflow-11"></a>

## Runtime and request paths

**Which paths actually ran?** Contrast missing runtime input with a known observed request. Successful ingestion and live route tracing remain unverified in this study.

<a id="c06"></a>

### C06 · Import execution evidence

Associate an application’s own runtime observations with its indexed declarations.

**Permission only** — Loading runtime observations required consent. [Publisher · Release notes · L32460](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32460)

<a id="c07"></a>

### C07 · Check execution coverage

Separate declarations seen running from those known only through static inspection.

**Limited** — With no execution input, every declaration remained unconfirmed. [Publisher · Release notes · L32388](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32388)

<a id="c08"></a>

### C08 · Find frequently executed code

Prioritize functions that appear often in recorded execution data.

**Limited** — There were no frequently executed paths to display. [Publisher · Release notes · L32394](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32394)

<a id="c09"></a>

### C09 · Find inactive paths

Look for previously observed code that has gone quiet over a chosen period.

**Limited** — No unused paths were reported either. Silence cannot prove usage. [Publisher · Release notes · L32400](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32400)

<a id="c10"></a>

### C10 · Review data removal

Check which categories of sensitive information were removed from imported observations.

**Limited** — No redactions appeared in a session without imported observations. [Publisher · Release notes · L32257](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L32257)

<a id="c83"></a>

### C83 · Trace an application flow

Start at a recognized entry point and follow a request through related code.

**Limited** — No request chain was reported without recognizable entry points. [Publisher · Capabilities · L25](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L25)

<a id="c84"></a>

### C84 · Assess one endpoint

Choose a route or handler and investigate the code that may be affected by changing it.

**Limited** — The route query reported no matching endpoint. [Publisher · User guide · L723](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L723)

<a id="workflow-12"></a>

## Projects and workspaces

**Where are the boundaries between packages?** Compare two unrelated folders with two projects that share a contract. Check package metadata before interpreting an empty map.

<a id="c80"></a>

### C80 · Map dependencies between projects

See how separately indexed repositories use each other’s packages.

**Observed** — Project mapping listed two roots with no declared package dependencies. [Publisher · Release notes · L34939](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34939)

<a id="c81"></a>

### C81 · Find shared expectations

Look across projects for recurring conventions or contracts that changes should respect.

**Limited** — No shared contract was reported for the two local copies. [Publisher · Capabilities · L7](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L7)

<a id="c86"></a>

### C86 · Identify project infrastructure

Survey deployment and configuration signals that help explain how a project is operated.

**Limited** — Project discovery reported empty infrastructure categories in the tiny folder. [Publisher · Release notes · L34277](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34277)

<a id="c87"></a>

### C87 · Discover workspaces

Find package boundaries and workspace managers inside a multi-package repository.

**Limited** — No workspace manager was detected in the base folder. [Publisher · Release notes · L31380](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L31380)

<a id="workflow-13"></a>

## Diagnostics and tuning

**Why is the agent struggling to find evidence?** Repeat a failed search, inspect the recorded scope and separate a missing baseline from a measured failure. Validate provider costs in a separate trial.

<a id="c27"></a>

### C27 · Review session activity

Inspect the amount of work performed and the service’s own usage estimates.

**Observed** — Session accounting reported call and response estimates. Billing was not checked. [Publisher · User guide · L752](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L752)

<a id="c28"></a>

### C28 · Diagnose slow operations

Break response times down by operation to decide where to investigate latency.

**Observed** — Performance reporting separated operations and their observed timings. [Publisher · User guide · L753](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L753)

<a id="c29"></a>

### C29 · Check semantic search stability

Compare current embedding behavior with a saved baseline to detect drift.

**Limited** — Drift assessment needed a preexisting reference sample. [Publisher · User guide · L755](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L755)

<a id="c30"></a>

### C30 · Adjust search preferences

Use prior retrieval feedback to adapt ranking for a particular project.

**Permission only** — Learning search preferences required consent. [Publisher · User guide · L754](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L754)

<a id="c39"></a>

### C39 · Check the summary provider

Test whether the configured description service can answer before requesting bulk summaries.

**Advertised** — Provider connectivity for summaries was outside the offline study. [Publisher · Release notes · L34959](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L34959)

<a id="c40"></a>

### C40 · Review agent instructions

Look for redundant or outdated project instructions that may waste an agent’s context.

**Limited** — The configuration review found no agent files in the clean workspace. [Publisher · User guide · L685](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/USER_GUIDE.md?plain=1#L685)

<a id="c41"></a>

### C41 · Investigate repeated misses

Use recorded retrieval activity to suggest corrections when searches repeatedly fail.

**Limited** — Guidance about unsuccessful retrieval lacked activity data. [Publisher · Capabilities · L70](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CAPABILITIES.md?plain=1#L70)
