//! Reverse BFS over a single request's bounded hierarchy scan and snapshots.
use super::*;

#[path = "call_impact/frontier.rs"]
mod frontier;
#[path = "call_impact/syntax.rs"]
mod syntax;
pub(crate) use syntax::Session;

#[path = "change_impact.rs"]
pub(crate) mod change_impact;

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    lookup_with_session(root, args, mcp, None)
}

pub(crate) fn lookup_with_session(
    root: &Path,
    args: &Value,
    mcp: bool,
    session: Option<&mut Session>,
) -> Result<Value, String> {
    lookup_with_visit_allowance(
        root,
        args,
        mcp,
        session,
        #[cfg(test)]
        None,
    )
}

fn lookup_with_visit_allowance(
    root: &Path,
    args: &Value,
    mcp: bool,
    session: Option<&mut Session>,
    #[cfg(test)] visit_allowance: Option<usize>,
) -> Result<Value, String> {
    let object = args.as_object().ok_or("expected arguments object")?;
    if object.keys().any(|k| {
        ![
            "repo",
            "symbol_id",
            "max_depth",
            "max_result_bytes",
            "unlimited_ast_visits",
        ]
        .contains(&k.as_str())
    }) {
        return Err("unknown call impact argument".into());
    }
    let repo = args["repo"]
        .as_str()
        .filter(|s| s.len() <= 4096)
        .ok_or("expected repo")?;
    if !repository_matches(root, repo) {
        return Err("repo must identify the active checkout".into());
    }
    let target = args["symbol_id"]
        .as_str()
        .filter(|s| !s.is_empty() && s.len() <= 1024)
        .ok_or("expected symbol_id")?;
    let depth = args
        .get("max_depth")
        .map(|v| {
            v.as_u64()
                .filter(|n| (1..=2).contains(n))
                .ok_or("max_depth must be 1–2")
        })
        .transpose()?
        .unwrap_or(2) as usize;
    let unlimited = args
        .get("unlimited_ast_visits")
        .map(|v| v.as_bool().ok_or("unlimited_ast_visits must be a boolean"))
        .transpose()?
        .unwrap_or(false);
    let bytes = args
        .get("max_result_bytes")
        .map(|v| {
            v.as_u64()
                .and_then(|n| u32::try_from(n).ok())
                .filter(|n| *n >= crate::response::MIN_RESULT_BYTES)
                .ok_or("invalid max_result_bytes")
        })
        .transpose()?
        .unwrap_or(16384)
        .min(1024 * 1024) as usize;
    let mut paths = walker::discover(root).map_err(|e| format!("discover impact sources: {e}"))?;
    paths.retain(|p| source_extension(p));
    paths.sort();
    let mut value = empty(depth);
    if paths.len() > 2000 {
        partial(&mut value, "impact analysis exceeds 2000 eligible files");
        return Ok(bound_impact(value, bytes, mcp, unlimited));
    }
    let unrepresentable = retain_json_paths(&mut paths);
    let mut query = Query {
        root,
        paths,
        files: BTreeMap::new(),
        unavailable: BTreeSet::new(),
        budget: ScanBudget::public(),
        bytes: 0,
    };
    if unlimited {
        query.budget.visits = None;
    }
    #[cfg(test)]
    if let Some(visits) = visit_allowance.filter(|_| !unlimited) {
        query.budget.visits = Some(visits);
    }
    query.budget.follow_packages = true;
    // Resolve the target before unrelated files can consume the shared budget.
    let mut package_proofs = BTreeMap::new();
    let selected = query.selection(target, ImportMode::Impact)?;
    let stopped_on_target = query.budget.stopped.is_some();
    if let Some(selected) = selected {
        let index = validated_routes(&mut query, &selected, depth, session);
        let mut source_bytes = 0;
        value = routes_with_size(
            &query,
            selected.clone(),
            depth,
            &index,
            &mut package_proofs,
            &mut source_bytes,
        );
        let function = query.files[&selected.path]
            .functions
            .iter()
            .find(|f| f.span.start == selected.start && f.span.end == selected.end)
            .expect("selected function");
        let sites = callbacks::collect(
            root,
            &query.files,
            &selected.path,
            function,
            &mut query.budget,
            0,
            source_bytes,
        )?;
        if sites.omitted && value["coverage"] != "partial" {
            partial(
                &mut value,
                "some callback evidence is unavailable or exceeds source limits",
            );
        }
        value["anonymous_sites"] = Value::Array(sites.rows);
        value["anonymous_sites_omitted"] = json!(sites.omitted);
    } else {
        partial(
            &mut value,
            "target is absent, ambiguous, unsupported or unavailable",
        );
    }
    if let Some(reason) = query.budget.stopped {
        partial(&mut value, reason);
        value["stopped_at"] = json!(if stopped_on_target {
            "target"
        } else {
            "callers"
        });
    } else if !query.unavailable.is_empty() || unrepresentable > 0 {
        partial(
            &mut value,
            "some source files are unavailable or unsupported",
        );
    }
    if !query.current()
        || package_proofs
            .values()
            .any(|package| !package.still_current(query.root))
    {
        // None of the previously verified routes can be published after a race.
        value = empty(depth);
        partial(&mut value, "source changed during impact lookup; retry");
    }
    if unrepresentable > 0 {
        value["skipped_non_utf8_paths"] = json!(unrepresentable);
    }
    let (skipped, skipped_omitted) = coverage::paths(query.unavailable.iter());
    let (unresolved, unresolved_omitted) = coverage::unresolved(&query.files);
    value["skipped_files"] = json!(skipped);
    value["unresolved_import_files"] = json!(unresolved);
    value["diagnostic_paths_omitted"] = json!(skipped_omitted || unresolved_omitted);
    Ok(bound_impact(value, bytes, mcp, unlimited))
}

fn empty(depth: usize) -> Value {
    json!({"status":"complete", "coverage":"supported_subset", "max_depth":depth,
        "callers":[]})
}

fn partial(value: &mut Value, reason: &str) {
    value["status"] = json!("incomplete");
    value["coverage"] = json!("partial");
    value["reason"] = json!(reason);
}

// Traverse with declaration keys and edge indices. Materialize bounded excerpts
// from retained snapshots as complete rows; no per-caller rescans.
struct Incoming {
    caller: Key,
    edge: usize,
}

struct ReverseIndex {
    incoming: BTreeMap<Key, Vec<Incoming>>,
    unresolved: usize,
}

#[derive(PartialEq, Eq, PartialOrd, Ord)]
enum Selector {
    Local(Span),
    Export(String),
}

// The checkout is fixed for one request. Forwarding can change an edge's
// destination, so key by the resolved module and selector, never by the edge.
type Destinations = BTreeMap<(Rc<Path>, Selector), Option<Span>>;

fn reverse_index(query: &Query<'_>, allows: impl FnMut(&Path, &Target) -> bool) -> ReverseIndex {
    index_with_destinations(query, allows, &mut Destinations::new())
}

fn index_with_destinations(
    query: &Query<'_>,
    mut allows: impl FnMut(&Path, &Target) -> bool,
    destinations: &mut Destinations,
) -> ReverseIndex {
    let mut incoming: BTreeMap<Key, Vec<Incoming>> = BTreeMap::new();
    let mut unresolved = 0;
    for (path, file) in &query.files {
        unresolved += file.unresolved_imports;
        for (index, edge) in file.edges.iter().enumerate() {
            let Some(target) = &edge.target else {
                unresolved += 1;
                continue;
            };
            if !allows(path, target) {
                unresolved += 1;
                continue;
            }
            let Some(destination) = query.files.get(target.path.as_ref()) else {
                unresolved += 1;
                continue;
            };
            // Deferred providers may still be materialized before the final
            // pass. Only a checked snapshot can supply a stable negative.
            if destination.deferred {
                unresolved += 1;
                continue;
            }
            let selector = target
                .declaration
                .map_or_else(|| Selector::Export(target.name.clone()), Selector::Local);
            let resolved = destinations
                .entry((Rc::clone(&target.path), selector))
                .or_insert_with(|| {
                    destination
                        .unique_destination(target.declaration, &target.name)
                        .map(|f| f.span)
                });
            let Some(span) = *resolved else {
                unresolved += 1;
                continue;
            };
            if !file
                .functions
                .iter()
                .any(|f| f.supported && f.span == edge.caller.span)
            {
                unresolved += 1;
                continue;
            }
            let key = Key {
                path: target.path.as_ref().to_owned(),
                start: span.start,
                end: span.end,
            };
            incoming.entry(key).or_default().push(Incoming {
                caller: Key {
                    path: path.clone(),
                    start: edge.caller.span.start,
                    end: edge.caller.span.end,
                },
                edge: index,
            });
        }
    }
    for edges in incoming.values_mut() {
        edges.sort_by(|a, b| {
            (
                &a.caller,
                query.files[&a.caller.path].edges[a.edge].call.start,
            )
                .cmp(&(
                    &b.caller,
                    query.files[&b.caller.path].edges[b.edge].call.start,
                ))
        });
    }
    ReverseIndex {
        incoming,
        unresolved,
    }
}

fn frontier_names<'a>(
    files: &'a BTreeMap<PathBuf, File>,
    frontier: &'a BTreeSet<Key>,
) -> impl Iterator<Item = (&'a Path, &'a str)> {
    frontier.iter().map(|key| {
        let file = &files[&key.path];
        let function = file
            .functions
            .iter()
            .find(|f| f.span.start == key.start && f.span.end == key.end)
            .expect("retained frontier function");
        let name = function
            .decoded_name
            .as_deref()
            .unwrap_or_else(|| function.spelling.source_text(&file.source));
        (key.path.as_path(), name)
    })
}

// A second-hop caller may import a different name. At each depth only
// resolve forwarding statements for an actual call into this frontier.
fn forward_imports(query: &mut Query<'_>, frontier: &BTreeSet<Key>) {
    if frontier.is_empty() {
        return;
    }
    let mut callbacks = std::mem::take(&mut query.budget.callbacks);
    let imports: HashSet<_> = query
        .files
        .values()
        .flat_map(|file| &file.edges)
        .filter_map(|edge| edge.target.as_deref())
        .chain(callbacks.sites.iter().map(|site| site.target.as_ref()))
        .filter(|t| t.via_import && t.package.is_none() && t.reexport.is_none())
        .map(|t| (t.path.as_ref(), t.name.as_str()))
        .collect();
    if imports.is_empty() {
        query.budget.callbacks = callbacks;
        return;
    }
    let modules: HashSet<_> = imports.iter().map(|(path, _)| *path).collect();
    let names: HashSet<_> = frontier_names(&query.files, frontier).collect();
    let (hops, reason) = reexports::Hops::build(
        query.root,
        query.files.iter().map(|(p, f)| (p, f.source.as_str())),
        |module| modules.contains(module) && !query.files[module].deferred,
        |module, exported, path, name| {
            imports.contains(&(module, exported)) && names.contains(&(path, name))
        },
        &mut query.budget,
    );
    let named = query.files.iter_mut().flat_map(|(path, file)| {
        file.edges
            .iter_mut()
            .filter_map(move |edge| Some((path.as_path(), edge.target.as_mut()?)))
    });
    let anonymous = callbacks
        .sites
        .iter_mut()
        .map(|site| (site.importer.as_ref(), &mut site.target));
    for (path, target) in named.chain(anonymous) {
        if target.via_import
            && target.package.is_none()
            && target.reexport.is_none()
            && let Some(hop) = hops.get(&target.path, &target.name)
            && hop.module.as_ref() != path
            && hop.path.as_ref() != path
        {
            let target = Rc::make_mut(target);
            target.reexport = Some((Rc::clone(&hop.module), hop.span));
            target.path = Rc::clone(&hop.path);
            target.name.clone_from(&hop.name);
        }
    }
    query.budget.callbacks = callbacks;
    if let Some(reason) = reason {
        query.budget.stopped.get_or_insert(reason);
    }
}

// A file without calls can still supply an imported declaration. Check all
// requested destinations so unrelated valid edges do not inflate unresolved
// counts. Forwarding only redirects to the already analyzed frontier.
fn materialize_destinations(query: &mut Query<'_>) {
    let destinations: BTreeSet<_> = query
        .files
        .values()
        .flat_map(|file| &file.edges)
        .filter_map(|edge| edge.target.as_ref())
        .filter(|target| {
            query
                .files
                .get(target.path.as_ref())
                .is_some_and(|file| file.deferred)
        })
        .map(|target| Rc::clone(&target.path))
        .collect();
    for path in destinations {
        if query.budget.stopped.is_some() {
            break;
        }
        // Keep the original snapshot for currentness checks if analysis fails.
        let source = query.files[path.as_ref()].source.clone();
        query.analyze_source(&path, source, ImportMode::Impact, Demand::Calls);
    }
}

// The scan identifies possible bindings. Spend the shared configuration budget
// only on incoming edges that could be traversed, before accepting their callers.
fn validated_routes(
    query: &mut Query<'_>,
    selected: &Key,
    depth: usize,
    session: Option<&mut Session>,
) -> ReverseIndex {
    let mut destinations = Destinations::new();
    let mut candidates = frontier::Candidates::discover(query, session);
    let mut frontier = BTreeSet::from([selected.clone()]);
    for level in 0..depth {
        if let Err(reason) = candidates.expand(query, &frontier) {
            query.budget.stopped.get_or_insert(reason);
            break;
        }
        forward_imports(query, &frontier);
        if level + 1 == depth {
            break;
        }
        let incoming = index_with_destinations(query, |_, _| true, &mut destinations).incoming;
        frontier = frontier
            .iter()
            .flat_map(|key| incoming.get(key).into_iter().flatten())
            .map(|edge| edge.caller.clone())
            .filter(|key| key != selected)
            .collect();
        if frontier.is_empty() {
            break;
        }
    }
    candidates.finish(query);
    let mut index = index_with_destinations(query, |_, _| true, &mut destinations);
    let mut seen = BTreeSet::from([selected.clone()]);
    let mut queue = VecDeque::from([(selected.clone(), 0)]);
    while let Some((key, level)) = queue.pop_front() {
        let Some(edges) = index.incoming.get_mut(&key) else {
            continue;
        };
        edges.retain(|edge| {
            let path = &edge.caller.path;
            let target = query.files[path].edges[edge.edge].target.as_ref();
            if target.is_some_and(|t| t.via_import) {
                match query.budget.config_allows(query.root, path) {
                    Ok(true) => {}
                    result => {
                        if let Err(reason) = result {
                            query.budget.stopped.get_or_insert(reason);
                        }
                        index.unresolved += 1;
                        return false;
                    }
                }
            }
            if level + 1 < depth && seen.insert(edge.caller.clone()) {
                queue.push_back((edge.caller.clone(), level + 1));
            }
            true
        });
    }
    index
}

fn collect_routes(
    query: &Query<'_>,
    selected: Key,
    depth: usize,
    index: &ReverseIndex,
    package_proofs: &mut BTreeMap<
        *const local_import::PackageTarget,
        Rc<local_import::PackageTarget>,
    >,
) -> Value {
    routes_with_size(query, selected, depth, index, package_proofs, &mut 0)
}

fn routes_with_size(
    query: &Query<'_>,
    selected: Key,
    depth: usize,
    index: &ReverseIndex,
    package_proofs: &mut BTreeMap<
        *const local_import::PackageTarget,
        Rc<local_import::PackageTarget>,
    >,
    source_bytes: &mut usize,
) -> Value {
    let mut value = empty(depth);
    let unresolved = index.unresolved;
    let incoming_edges = &index.incoming;
    if unresolved > 0 {
        partial(&mut value, "unsupported or unavailable call relationships");
    }
    value["unresolved_relationships"] = json!(unresolved);
    *source_bytes = (selected.end - selected.start) as usize;
    if *source_bytes > 256 * 1024 {
        partial(&mut value, "impact source evidence exceeds 256 KiB");
        return value;
    }
    value["target"] = query.endpoint(&selected);
    let mut seen = BTreeSet::from([selected.clone()]);
    // Parent points toward the selected declaration; edge belongs to this node.
    let mut nodes = vec![Node {
        key: selected,
        depth: 0,
        parent: None,
    }];
    let mut queue = VecDeque::from([0]);
    let mut routes = Vec::new();
    while let Some(index) = queue.pop_front() {
        if nodes[index].depth == depth {
            continue;
        }
        for edge in incoming_edges.get(&nodes[index].key).into_iter().flatten() {
            if !seen.insert(edge.caller.clone()) {
                continue;
            }
            let next = nodes.len();
            nodes.push(Node {
                key: edge.caller.clone(),
                depth: nodes[index].depth + 1,
                parent: Some((index, edge.edge)),
            });
            queue.push_back(next);
            let mut route = Vec::new();
            let mut cursor = next;
            let mut route_bytes = 0;
            while let Some((parent, edge_index)) = nodes[cursor].parent {
                let source = &nodes[cursor].key;
                let destination = &nodes[parent].key;
                let file = &query.files[&source.path];
                let call = file.edges[edge_index].call;
                let package = file.edges[edge_index]
                    .target
                    .as_ref()
                    .and_then(|target| target.package.as_ref());
                route_bytes += (source.end - source.start) as usize
                    + (destination.end - destination.start) as usize
                    + call.size() as usize;
                if let Some(package) = package {
                    route_bytes += package.export_span.size() as usize;
                }
                let forwarded = file.edges[edge_index].target.as_ref().and_then(|target| {
                    let (module, span) = target.reexport.as_ref()?;
                    Some((module, *span, target.import?))
                });
                if let Some((_, span, import)) = forwarded {
                    route_bytes += span.size() as usize + import.size() as usize;
                }
                if *source_bytes + route_bytes > 256 * 1024 {
                    partial(&mut value, "impact source evidence exceeds 256 KiB");
                    value["callers"] = json!(routes);
                    return value;
                }
                let mut hop = json!({"source_id":query.id(source), "destination_id":query.id(destination),
                    "source":query.endpoint(source), "call_site":local_import::endpoint(&source.path, &file.source, call),
                    "destination":query.endpoint(destination)});
                if let Some((module, span, import)) = forwarded {
                    hop["import"] = local_import::endpoint(&source.path, &file.source, import);
                    hop["reexport"] =
                        local_import::endpoint(module, &query.files[module.as_ref()].source, span);
                }
                if let Some(package) = package {
                    package_proofs.insert(Rc::as_ptr(package), Rc::clone(package));
                    hop["package_export"] = package.evidence(package.export_span);
                }
                route.push(hop);
                cursor = parent;
            }
            *source_bytes += route_bytes;
            routes.push(
                json!({"caller_id":query.id(&nodes[next].key), "status":"verified",
                "hop_count":route.len(), "path":route}),
            );
        }
    }
    value["callers"] = json!(routes);
    value
}

fn bound_impact(mut value: Value, budget: usize, mcp: bool, unlimited: bool) -> Value {
    let visits = if unlimited {
        "unlimited AST visits"
    } else {
        "16 million AST visits"
    };
    value["limits"] = json!([
        "Supported JS/TS named functions, direct identifier calls, immutable aliases, direct relative named imports, one explicit relative TypeScript named re-export and verified literal local workspace exports; no runtime execution proof",
        "One shortest route per caller, excluding the target; depth 1–2 (default 2); breadth-first order, ties by caller path, declaration span and call offset while walking upstream",
        format!(
            "Shared hierarchy bounds: 512 KiB per file, 2000 eligible files, 16 MiB source, {visits}, 16384 candidate edges, 1 MiB labels, 16 importer config directories, 32768 import directory entries, 64 workspace export lookups"
        ),
        "256 KiB combined route and callback evidence; default 16384 serialized bytes, hard maximum 1 MiB including MCP escaping; limits omit whole routes or anonymous sites",
        "Exact live snapshots reused per request and rechecked before publication; unsupported or unavailable relationships make coverage partial",
    ]);
    let render = |v: &Value| {
        if mcp {
            json!({"content":[{"type":"text","text":v.to_string()}]})
        } else {
            v.clone()
        }
    };
    if value["coverage"] == "partial" {
        value["next_step"] = json!(crate::semantic_references::PARTIAL_GUIDANCE);
    }
    if crate::response::rendered_len(&value, mcp) <= budget {
        return render(&value);
    }

    if value["coverage"] == "partial" {
        value["next_step"] = json!("Use search --include and inspect bindings.");
        // Shorter guidance can fit without omitting any evidence.
        if crate::response::rendered_len(&value, mcp) <= budget {
            return render(&value);
        }
        coverage::omit_examples(&mut value);
        if crate::response::rendered_len(&value, mcp) <= budget {
            return render(&value);
        }
    } else {
        partial(&mut value, "complete impact routes exceed response budget");
        value["next_step"] = json!(crate::semantic_references::BUDGET_GUIDANCE);
    }
    let rows = std::mem::take(
        value["callers"]
            .as_array_mut()
            .expect("impact callers array"),
    );
    let sites = value
        .get_mut("anonymous_sites")
        .and_then(Value::as_array_mut)
        .map(std::mem::take)
        .unwrap_or_default();
    if !sites.is_empty() {
        value["anonymous_sites_omitted"] = json!(true);
    }
    value["budget_truncated"] = json!(true);
    let mut used = crate::response::rendered_len(&value, mcp);
    if used > budget {
        // Preserve the cause of incomplete analysis independently of output omission.
        let mut compact = json!({
            "status":"incomplete", "coverage":"partial", "callers":[],
            "budget_truncated":true, "unlimited_ast_visits":unlimited,
            "reason":value["reason"], "next_step":value["next_step"]
        });
        if let Some(phase) = value.get("stopped_at") {
            compact["stopped_at"] = phase.clone();
        }
        if value["anonymous_sites_omitted"] == true {
            compact["anonymous_sites_omitted"] = json!(true);
            // Keep the cause and an actionable command even at the 320-byte
            // minimum. Only the redundant wording around the cause can shrink.
            compact["next_step"] = json!("search --include");
            if crate::response::rendered_len(&compact, mcp) > budget
                && let Some(cause) = value["reason"]
                    .as_str()
                    .and_then(|r| r.strip_prefix("caller analysis exceeds "))
            {
                compact["reason"] = json!(cause);
            }
        }
        if value["diagnostic_paths_omitted"] == true {
            coverage::mark_compact_omission(&mut compact, budget, mcp);
        }
        return render(&compact);
    }
    value["callers"] = Value::Array(callbacks::prefix(rows, &mut used, budget, mcp));
    if !sites.is_empty() {
        value["anonymous_sites"] = Value::Array(callbacks::prefix(sites, &mut used, budget, mcp));
    }
    render(&value)
}

#[cfg(test)]
mod diagnostics_tests {
    use super::*;

    #[test]
    fn interruption_survives_response_omission() {
        for mcp in [false, true] {
            let mut value = empty(1);
            partial(&mut value, "caller analysis exceeds AST visit budget");
            value["callers"] = json!([{"route": "\\\"".repeat(500)}]);
            let rendered = bound_impact(value, 320, mcp, false);
            let decoded = if mcp {
                serde_json::from_str::<Value>(rendered["content"][0]["text"].as_str().unwrap())
                    .unwrap()
            } else {
                rendered.clone()
            };
            assert!(rendered.to_string().len() <= 320);
            assert!(decoded.to_string().contains("AST visit budget"));
            assert_eq!(decoded["budget_truncated"], true);
        }
    }

    #[test]
    fn compact_callback_omission_preserves_stopped_phase() {
        for reason in [
            CONFIG_LIMIT,
            "caller analysis exceeds AST visit budget",
            "path analysis exceeds 16 MiB source budget",
            "caller label exceeds analysis length limit",
        ] {
            let mut value = empty(1);
            partial(&mut value, reason);
            value["stopped_at"] = json!("callers");
            value["anonymous_sites"] = json!([{"callback":"x".repeat(500)}]);
            let rendered = bound_impact(value, 320, true, false);
            assert!(rendered.to_string().len() <= 320);
            let decoded: Value =
                serde_json::from_str(rendered["content"][0]["text"].as_str().unwrap()).unwrap();
            assert!(reason.ends_with(decoded["reason"].as_str().unwrap()));
            assert!(
                decoded["next_step"]
                    .as_str()
                    .unwrap()
                    .contains("search --include")
            );
            assert_eq!(decoded["stopped_at"], "callers");
            assert_eq!(decoded["anonymous_sites_omitted"], true);
        }
    }

    #[test]
    fn normal_lookup_distinguishes_visit_cutoffs() {
        let fixture = tempfile::tempdir().unwrap();
        let canonical = fixture.path().canonicalize().unwrap();
        let root = canonical.as_path();
        std::fs::write(
            root.join("a.ts"),
            "export function target() {}\nexport function caller() { target() }\nexport function uncalled() {}\n",
        )
        .unwrap();
        std::fs::write(
            root.join("z.ts"),
            format!("function noise() {{ {} }}\n", "noise(); ".repeat(60)),
        )
        .unwrap();
        let args = json!({"repo":root.to_str().unwrap(), "symbol_id":"a.ts::target#function", "max_depth":1});
        for mcp in [false, true] {
            let decode = |v: Value| {
                if mcp {
                    serde_json::from_str::<Value>(v["content"][0]["text"].as_str().unwrap())
                        .unwrap()
                } else {
                    v
                }
            };
            let uncalled_args = json!({"repo":root.to_str().unwrap(), "symbol_id":"a.ts::uncalled#function", "max_depth":1});
            let uncalled = decode(
                lookup_with_visit_allowance(root, &uncalled_args, mcp, None, Some(100_000))
                    .unwrap(),
            );
            assert_eq!(uncalled["status"], "complete");
            assert_eq!(uncalled["coverage"], "supported_subset");
            assert_eq!(uncalled["callers"], json!([]));
            let complete =
                decode(lookup_with_visit_allowance(root, &args, mcp, None, Some(100_000)).unwrap());
            assert_eq!(complete["callers"][0]["caller_id"], "a.ts::caller#function");
            assert_eq!(complete["status"], "complete");
            let hop = &complete["callers"][0]["path"][0];
            assert_eq!(hop["source_id"], "a.ts::caller#function");
            assert_eq!(hop["destination_id"], args["symbol_id"]);
            assert_eq!(
                hop["call_site"],
                json!({
                    "path":"a.ts","start_byte":55,"end_byte":63,"start_line":2,
                    "end_line":2,"excerpt":"target()"
                })
            );
            let mut empty = false;
            let mut retained = None;
            for visits in 1..1000 {
                let value = decode(
                    lookup_with_visit_allowance(root, &args, mcp, None, Some(visits)).unwrap(),
                );
                if value["reason"]
                    .as_str()
                    .is_some_and(|r| r.contains("AST visit budget"))
                {
                    assert_eq!(value["status"], "incomplete");
                    assert_eq!(value["coverage"], "partial");
                    assert!(value["next_step"].as_str().unwrap().contains("--include"));
                    if value["callers"] == json!([]) {
                        assert_eq!(value["stopped_at"], "target");
                        empty = true;
                    }
                    if value["callers"] == complete["callers"] {
                        assert_eq!(value["stopped_at"], "callers");
                        retained = Some(value);
                    }
                }
                if empty && retained.is_some() {
                    break;
                }
            }
            assert!(
                empty && retained.is_some(),
                "empty={empty}, retained={retained:?}"
            );
            for source in [complete.clone(), retained.unwrap()] {
                let mut first_fit = None;
                for budget in 320..=source.to_string().len() * 3 {
                    let rendered = bound_impact(source.clone(), budget, mcp, false);
                    assert!(rendered.to_string().len() <= budget);
                    let value = decode(rendered);
                    assert!(
                        value["callers"] == json!([]) || value["callers"] == complete["callers"]
                    );
                    assert_eq!(value["stopped_at"], source["stopped_at"]);
                    if source["coverage"] == "partial" {
                        assert!(
                            value["reason"]
                                .as_str()
                                .unwrap()
                                .contains("AST visit budget")
                        );
                    }
                    if value["callers"] == complete["callers"] {
                        assert!(value.get("budget_truncated").is_none());
                        first_fit = Some(budget);
                        break;
                    }
                    assert_eq!(value["budget_truncated"], true);
                }
                assert!(first_fit.is_some());
            }
        }
    }
}
