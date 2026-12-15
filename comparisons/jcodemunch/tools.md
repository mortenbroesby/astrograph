# Tool lookup · jCodeMunch MCP 1.108.501

[Start with a task](README.md) · [Browse by workflow](functionality.md) · [Evidence and limits](sources.md)

Find the name shown in a client below. Follow it to the input choices, decision rules, results, limitations and a proposed practical check. Names identify public operations for research. The study IDs provide stable links across editions.

Select a public name for the tool description or a study ID for the corresponding [Astrograph comparison](capabilities.md).

## How a request reaches an action

The first connection showed six controls. Three also appear in the alphabetical list below as C89–C91. The other three mediate access to the catalog. See [discovery evidence](scenarios.md#d1) and the publisher’s [description of dispatch](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CHANGELOG.md?plain=1#L3431).

| Public control | What the developer supplies | How to read the response |
| --- | --- | --- |
| menu | Optional search words and a limit on choices | Browses actions, their purposes, required information and change flags. A short filtered page can omit the right tool. A broad request returned 91 actions. |
| route | A task in ordinary language and a choice about execution | With execution disabled, the result is advice. A vague task led back to browsing. Asking who calls a function suggested call traversal. The suggested inputs still needed real project and declaration identities. |
| order | A chosen action, its inputs and an explicit decision about changes | Dispatches the action. A refusal can occur before validation of its inputs. Check the returned outcome and effective options before interpreting any data. |
| [set_tool_tier](functionality.md#c89) | Visibility preference | Check both the reported setting and the actual list the client sees. |
| [announce_model](functionality.md#c90) | Active model identity | Adaptation depends on configuration. |
| [jcodemunch_guide](functionality.md#c91) | A request for version-specific guidance | Listed in discovery. Its content was outside this study. |

In [D2](scenarios.md#d2), browsing with words about callers put three other actions ahead of the desired operation. Task routing did suggest the intended action. In [D3](scenarios.md#d3), refusing a write left the project list empty. These outcomes distinguish choosing, authorizing and completing an action.

<a id="choices"></a>

## Choosing between similar results

| Question | Start with | What still needs checking |
| --- | --- | --- |
| Where is the definition? | [Declaration search](functionality.md#c18) | [Text](functionality.md#c20) includes mentions. [Source](functionality.md#c16) gives the selected body. [Lines](functionality.md#c17) can recover surrounding syntax. |
| Who depends on it? | [File consumers](functionality.md#c22) or [name references](functionality.md#c23) | [Callers](functionality.md#c48) require invocation evidence. [Impact](functionality.md#c49) inherits gaps in those paths. |
| How much should I read? | [Map](functionality.md#c74) for orientation, [bundle](functionality.md#c26) for a known target | [Ranked excerpts](functionality.md#c76) optimize selection for a query. [Task context](functionality.md#c77) combines stages. Check the decisive fact in either answer. |
| Did the change take effect? | [Edit registration](functionality.md#c38) and [file refresh](functionality.md#c04) | Compare a fresh lookup and a retained selection against current text. [Snapshot comparison](functionality.md#c43) and [revision comparison](functionality.md#c78) have different baselines. |
| Is the function unused? | [Import reachability](functionality.md#c75) and [combined assessment](functionality.md#c60) | [Runtime silence](functionality.md#c09) needs a collection window. [Test reachability](functionality.md#c70) addresses a different population. |
| Is the proposed change safe? | [Collision](functionality.md#c55), [edit](functionality.md#c57) or [deletion](functionality.md#c56) checks | [Planning](functionality.md#c59) supplies proposed edits. Verify every binding and run independent checks before drawing a conclusion. |

## Alphabetical action index

The change column records the catalog flag in the observed session. Thirteen actions carried that flag. A dash means no flag was shown. It provides no guarantee about provider traffic, incidental state, cost or authorization. The evidence column describes the study, not the strength of the publisher’s claims.

| Public name | Developer task | Change flag | Evidence |
| --- | --- | --- | --- |
| [analyze_perf](functionality.md#c28) | [C28](capabilities.md#c28) · Diagnose slow operations | — | Observed |
| [announce_model](functionality.md#c90) | [C90](capabilities.md#c90) · Declare the active model | Yes | Observed |
| [assemble_task_context](functionality.md#c77) | [C77](capabilities.md#c77) · Assemble a task briefing | — | Observed |
| [audit_agent_config](functionality.md#c40) | [C40](capabilities.md#c40) · Review agent instructions | — | Limited |
| [check_delete_safe](functionality.md#c56) | [C56](capabilities.md#c56) · Check a proposed deletion | — | Observed |
| [check_edit_safe](functionality.md#c57) | [C57](capabilities.md#c57) · Check an interface edit | — | Observed |
| [check_embedding_drift](functionality.md#c29) | [C29](capabilities.md#c29) · Check semantic search stability | — | Limited |
| [check_references](functionality.md#c24) | [C24](capabilities.md#c24) · Check for any use | — | Observed |
| [check_rename_safe](functionality.md#c55) | [C55](capabilities.md#c55) · Check a proposed name | — | Observed |
| [diff_health_radar](functionality.md#c34) | [C34](capabilities.md#c34) · Compare health reports | — | Observed |
| [digest](functionality.md#c36) | [C36](capabilities.md#c36) · Catch up on a project | — | Observed |
| [embed_repo](functionality.md#c79) | [C79](capabilities.md#c79) · Prepare semantic retrieval | Yes | Permission only |
| [finalize_handoff](functionality.md#c35) | [C35](capabilities.md#c35) · Finalize an evidence-backed report | Yes | Permission only |
| [find_dead_code](functionality.md#c75) | [C75](capabilities.md#c75) · Screen for unused code | — | Observed |
| [find_hot_paths](functionality.md#c08) | [C08](capabilities.md#c08) · Find frequently executed code | — | Limited |
| [find_implementations](functionality.md#c58) | [C58](capabilities.md#c58) · Find possible implementations | — | Observed |
| [find_importers](functionality.md#c22) | [C22](capabilities.md#c22) · Find importing files | — | Observed |
| [find_references](functionality.md#c23) | [C23](capabilities.md#c23) · Locate references | — | Observed |
| [find_similar_symbols](functionality.md#c73) | [C73](capabilities.md#c73) · Find structurally similar code | — | Limited |
| [find_unused_paths](functionality.md#c09) | [C09](capabilities.md#c09) · Find inactive paths | — | Limited |
| [get_architecture_metrics](functionality.md#c67) | [C67](capabilities.md#c67) · Assess structural concentration | — | Observed |
| [get_blast_radius](functionality.md#c47) | [C47](capabilities.md#c47) · Estimate change reach | — | Observed |
| [get_call_hierarchy](functionality.md#c48) | [C48](capabilities.md#c48) · Trace callers and callees | — | Observed |
| [get_changed_symbols](functionality.md#c78) | [C78](capabilities.md#c78) · Locate changes between revisions | — | Limited |
| [get_churn_rate](functionality.md#c63) | [C63](capabilities.md#c63) · Inspect change frequency | — | Observed |
| [get_class_hierarchy](functionality.md#c44) | [C44](capabilities.md#c44) · Explore inheritance | — | Observed |
| [get_context_bundle](functionality.md#c26) | [C26](capabilities.md#c26) · Collect selected source | — | Observed |
| [get_coupling_metrics](functionality.md#c53) | [C53](capabilities.md#c53) · Measure module coupling | — | Observed |
| [get_cross_repo_map](functionality.md#c80) | [C80](capabilities.md#c80) · Map dependencies between projects | — | Observed |
| [get_dead_code_v2](functionality.md#c60) | [C60](capabilities.md#c60) · Review unused-code evidence | — | Limited |
| [get_decorator_census](functionality.md#c66) | [C66](capabilities.md#c66) · Survey decorators | — | Observed |
| [get_delivery_metrics](functionality.md#c64) | [C64](capabilities.md#c64) · Review delivery history | — | Observed |
| [get_dependency_cycles](functionality.md#c52) | [C52](capabilities.md#c52) · Identify dependency loops | — | Limited |
| [get_dependency_graph](functionality.md#c42) | [C42](capabilities.md#c42) · Trace file dependencies | — | Observed |
| [get_endpoint_impact](functionality.md#c84) | [C84](capabilities.md#c84) · Assess one endpoint | — | Limited |
| [get_extraction_candidates](functionality.md#c61) | [C61](capabilities.md#c61) · Find extraction opportunities | — | Limited |
| [get_file_content](functionality.md#c17) | [C17](capabilities.md#c17) · Read a line range | — | Observed |
| [get_file_outline](functionality.md#c15) | [C15](capabilities.md#c15) · Outline one file | — | Observed |
| [get_file_risk](functionality.md#c33) | [C33](capabilities.md#c33) · Assess a file before editing | — | Observed |
| [get_file_tree](functionality.md#c14) | [C14](capabilities.md#c14) · Browse a file tree | — | Observed |
| [get_group_contracts](functionality.md#c81) | [C81](capabilities.md#c81) · Find shared expectations | — | Limited |
| [get_hotspots](functionality.md#c68) | [C68](capabilities.md#c68) · Locate maintenance hotspots | — | Limited |
| [get_impact_preview](functionality.md#c49) | [C49](capabilities.md#c49) · Preview affected locations | — | Limited |
| [get_layer_violations](functionality.md#c54) | [C54](capabilities.md#c54) · Check architecture rules | — | Limited |
| [get_parity_map](functionality.md#c65) | [C65](capabilities.md#c65) · Check migration coverage | — | Observed |
| [get_pr_risk_profile](functionality.md#c51) | [C51](capabilities.md#c51) · Review a proposed change set | — | Limited |
| [get_project_intel](functionality.md#c86) | [C86](capabilities.md#c86) · Identify project infrastructure | — | Limited |
| [get_ranked_context](functionality.md#c76) | [C76](capabilities.md#c76) · Pack relevant excerpts | — | Observed |
| [get_redaction_log](functionality.md#c10) | [C10](capabilities.md#c10) · Review data removal | — | Limited |
| [get_related_symbols](functionality.md#c45) | [C45](capabilities.md#c45) · Find related declarations | — | Observed |
| [get_repo_health](functionality.md#c69) | [C69](capabilities.md#c69) · Summarize repository health | — | Observed |
| [get_repo_map](functionality.md#c74) | [C74](capabilities.md#c74) · Build a ranked project map | — | Observed |
| [get_repo_outline](functionality.md#c21) | [C21](capabilities.md#c21) · Survey a repository | — | Observed |
| [get_runtime_coverage](functionality.md#c07) | [C07](capabilities.md#c07) · Check execution coverage | — | Limited |
| [get_session_context](functionality.md#c31) | [C31](capabilities.md#c31) · Resume working context | — | Observed |
| [get_session_snapshot](functionality.md#c32) | [C32](capabilities.md#c32) · Summarize a session | — | Observed |
| [get_session_stats](functionality.md#c27) | [C27](capabilities.md#c27) · Review session activity | — | Observed |
| [get_signal_chains](functionality.md#c83) | [C83](capabilities.md#c83) · Trace an application flow | — | Limited |
| [get_symbol_complexity](functionality.md#c62) | [C62](capabilities.md#c62) · Inspect function complexity | — | Observed |
| [get_symbol_diff](functionality.md#c43) | [C43](capabilities.md#c43) · Compare declarations across projects | — | Observed |
| [get_symbol_importance](functionality.md#c72) | [C72](capabilities.md#c72) · Rank important definitions | — | Observed |
| [get_symbol_provenance](functionality.md#c50) | [C50](capabilities.md#c50) · Trace the origin of a definition | — | Observed |
| [get_symbol_source](functionality.md#c16) | [C16](capabilities.md#c16) · Read a declaration | — | Observed |
| [get_tectonic_map](functionality.md#c82) | [C82](capabilities.md#c82) · Discover structural groups | — | Observed |
| [get_untested_symbols](functionality.md#c70) | [C70](capabilities.md#c70) · Find gaps in test reach | — | Limited |
| [get_watch_status](functionality.md#c12) | [C12](capabilities.md#c12) · Check automatic refresh | — | Limited |
| [import_runtime_signal](functionality.md#c06) | [C06](capabilities.md#c06) · Import execution evidence | Yes | Permission only |
| [index_dependency](functionality.md#c05) | [C05](capabilities.md#c05) · Look inside a dependency | Yes | Permission only |
| [index_file](functionality.md#c04) | [C04](capabilities.md#c04) · Refresh a single file | Yes | Observed |
| [index_folder](functionality.md#c02) | [C02](capabilities.md#c02) · Index a working folder | Yes | Observed |
| [index_repo](functionality.md#c01) | [C01](capabilities.md#c01) · Index a remote project | Yes | Permission only |
| [invalidate_cache](functionality.md#c19) | [C19](capabilities.md#c19) · Forget a prepared project | Yes | Observed |
| [jcodemunch_guide](functionality.md#c91) | [C91](capabilities.md#c91) · Get agent usage guidance | — | Advertised |
| [list_repos](functionality.md#c11) | [C11](capabilities.md#c11) · List prepared projects | — | Observed |
| [list_workspaces](functionality.md#c87) | [C87](capabilities.md#c87) · Discover workspaces | — | Limited |
| [plan_refactoring](functionality.md#c59) | [C59](capabilities.md#c59) · Plan a refactor | — | Observed |
| [plan_turn](functionality.md#c37) | [C37](capabilities.md#c37) · Plan an investigation | — | Observed |
| [register_edit](functionality.md#c38) | [C38](capabilities.md#c38) · Tell the session about an edit | Yes | Observed |
| [render_diagram](functionality.md#c85) | [C85](capabilities.md#c85) · Visualize a graph | — | Observed |
| [resolve_repo](functionality.md#c13) | [C13](capabilities.md#c13) · Identify a checkout | — | Observed |
| [search_ast](functionality.md#c71) | [C71](capabilities.md#c71) · Search by syntax pattern | — | Limited |
| [search_columns](functionality.md#c25) | [C25](capabilities.md#c25) · Find a data column | — | Limited |
| [search_symbols](functionality.md#c18) | [C18](capabilities.md#c18) · Search by symbol | — | Observed |
| [search_text](functionality.md#c20) | [C20](capabilities.md#c20) · Search literal text | — | Observed |
| [set_tool_tier](functionality.md#c89) | [C89](capabilities.md#c89) · Change visible tool scope | Yes | Observed |
| [suggest_corrections](functionality.md#c41) | [C41](capabilities.md#c41) · Investigate repeated misses | — | Limited |
| [suggest_queries](functionality.md#c46) | [C46](capabilities.md#c46) · Suggest first searches | — | Observed |
| [summarize_repo](functionality.md#c03) | [C03](capabilities.md#c03) · Fill missing descriptions | Yes | Permission only |
| [test_summarizer](functionality.md#c39) | [C39](capabilities.md#c39) · Check the summary provider | — | Advertised |
| [tune_weights](functionality.md#c30) | [C30](capabilities.md#c30) · Adjust search preferences | Yes | Permission only |
| [winnow_symbols](functionality.md#c88) | [C88](capabilities.md#c88) · Combine search constraints | — | Observed |
