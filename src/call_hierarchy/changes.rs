//! Compare verified call edges before and after a local edit.

use super::{Edge, File, Function, analysis::analyze_snapshot, source_extension};
use crate::{committed_source, local_import, response, search};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::{Component, Path, PathBuf},
};

fn valid_path(path: &Path) -> bool {
    !path.as_os_str().is_empty()
        && path
            .components()
            .all(|component| matches!(component, Component::Normal(_)))
        && source_extension(path)
}

fn selected<'a>(file: &'a File, name: &str) -> Result<&'a super::Function, String> {
    let mut matches = file
        .functions
        .iter()
        .filter(|function| function.top_level && function.has_name(&file.source, name));
    match (matches.next(), matches.next()) {
        (Some(function), None) if function.supported => Ok(function),
        (Some(_), None) => Err("entry binding is unresolved".into()),
        _ => Err("entry is absent or ambiguous".into()),
    }
}

fn verified_target<'a>(edge: &'a Edge, path: &Path) -> Option<&'a super::Target> {
    edge.target.as_deref().filter(|target| {
        edge.role != "unsupported"
            && target.path.as_ref() == path
            && target.top_level
            && target.declaration.is_some()
    })
}

fn reachable<'a>(file: &'a File, entry: &'a super::Function, path: &Path) -> Vec<&'a Edge> {
    let mut by_caller: BTreeMap<_, Vec<_>> = BTreeMap::new();
    for edge in &file.edges {
        by_caller
            .entry(edge.caller.span.start)
            .or_default()
            .push(edge);
    }
    let mut seen = BTreeSet::new();
    let mut pending = vec![entry.span.start];
    while let Some(caller) = pending.pop() {
        if seen.insert(caller) {
            for edge in by_caller.get(&caller).into_iter().flatten() {
                if let Some(span) =
                    verified_target(edge, path).and_then(|target| target.declaration)
                {
                    pending.push(span.start);
                }
            }
        }
    }
    file.edges
        .iter()
        .filter(|edge| seen.contains(&edge.caller.span.start))
        .collect()
}

fn evidence(file: &File, path: &Path, edge: &Edge, version: &str, identity: &str) -> Value {
    let target = verified_target(edge, path).expect("only verified changes are emitted");
    json!({
        "version": version,
        "source_identity": identity,
        "caller": edge.caller.name,
        "role": edge.role,
        "target": target.name,
        "call_site": local_import::endpoint(path, &file.source, edge.call),
        "destination": local_import::endpoint(path, &file.source, target.declaration.expect("verified declaration")),
    })
}

type ObservedFile = Result<Option<String>, ()>;

fn live_read(root: &Path, path: &Path) -> ObservedFile {
    match root.join(path).symlink_metadata() {
        Ok(_) => search::read_source(root, path).map(Some).ok_or(()),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(_) => Err(()),
    }
}

struct Snapshot<'a> {
    root: &'a Path,
    revision: Option<&'a str>,
    observed: BTreeMap<PathBuf, ObservedFile>,
    destination: Option<PathBuf>,
    observed_package: Option<local_import::PackageTarget>,
}

impl<'a> Snapshot<'a> {
    fn new(root: &'a Path, revision: Option<&'a str>) -> Self {
        Self {
            root,
            revision,
            observed: BTreeMap::new(),
            destination: None,
            observed_package: None,
        }
    }

    fn read(&mut self, path: &Path) -> ObservedFile {
        if let Some(revision) = self.revision {
            return committed_source::read_at(self.root, revision, path).map_err(|_| ());
        }
        let result = live_read(self.root, path);
        self.observed.insert(path.to_owned(), result.clone());
        result
    }

    fn destination(
        &mut self,
        importer: &Path,
        target: &Path,
        name: &str,
        workspace_specifier: Option<&str>,
    ) -> Option<Value> {
        if !local_import::config_allows_resolution(importer, workspace_specifier, |path| {
            self.read(path)
        }) || crate::declarations::Dialect::from_path(importer)?.is_typescript()
            && super::typescript_substitutes(target)
                .iter()
                .any(|ext| self.read(&target.with_extension(ext)) != Ok(None))
            || !self.revision.map_or_else(
                || crate::walker::eligible_path(self.root, target),
                |revision| committed_source::eligible_at(self.root, revision, target),
            )
        {
            return None;
        }
        let source = self.read(target).ok()??;
        let file = analyze_snapshot(self.root, target, source).ok()??;
        let declaration = selected(&file, name).ok()?;
        if !declaration.exported {
            return None;
        }
        if self.revision.is_none() {
            self.destination = Some(target.to_owned());
        }
        Some(json!({
            "source": local_import::endpoint(target, &file.source, declaration.span),
            "identity": local_import::source_identity(self.root, target, &file.source),
        }))
    }

    fn package_is_current(&self) -> bool {
        self.observed_package
            .as_ref()
            .is_none_or(|package| package.still_current(self.root))
    }

    fn is_current(&self) -> bool {
        self.destination
            .as_deref()
            .is_none_or(|path| crate::walker::eligible_path(self.root, path))
            && self
                .observed
                .iter()
                .all(|(path, original)| live_read(self.root, path) == *original)
    }
}

fn external(edge: &Edge, path: &Path) -> bool {
    edge.target.as_deref().is_some_and(|target| {
        target.via_import && (target.snapshot_package.is_some() || target.path.as_ref() != path)
    })
}

struct ComparedEntry<'a> {
    file: &'a File,
    function: &'a Function,
    edges: &'a [&'a Edge],
}

impl<'a> ComparedEntry<'a> {
    fn imports(&self, path: &Path) -> Vec<&'a Edge> {
        self.edges
            .iter()
            .copied()
            .filter(|edge| {
                edge.caller.span.start == self.function.span.start && external(edge, path)
            })
            .collect()
    }
}

fn cross_file_evidence(
    snapshot: &mut Snapshot<'_>,
    path: &Path,
    caller: &File,
    edge: &Edge,
    version: &str,
    package: Option<&local_import::PackageTarget>,
) -> Option<Value> {
    let target = edge.target.as_deref()?;
    let target_path = package.map_or(target.path.as_ref(), |package| package.path.as_path());
    let destination = snapshot.destination(
        path,
        target_path,
        &target.name,
        target.snapshot_package.as_deref(),
    )?;
    let mut value = json!({
        "version": version,
        "source_identity": local_import::source_identity(snapshot.root, path, &caller.source),
        "destination_source_identity": destination["identity"],
        "caller": edge.caller.name,
        "role": edge.role,
        "target": target.name,
        "destination_id": format!("{}::{}#function", target_path.display(), target.name),
        "call_site": local_import::endpoint(path, &caller.source, edge.call),
        "destination": destination["source"],
    });
    if let Some(package) = package {
        value["package_export"] = local_import::endpoint(
            &package.manifest,
            &package.manifest_source,
            package.export_span,
        );
    }
    Some(value)
}

fn cross_file_change(
    path: &Path,
    before: &ComparedEntry<'_>,
    after: &ComparedEntry<'_>,
    historical: &mut Snapshot<'_>,
    live: &mut Snapshot<'_>,
) -> Result<Option<Value>, ()> {
    let old = before.imports(path);
    let new = after.imports(path);
    if old.is_empty() && new.is_empty() {
        return Ok(None);
    }
    let ([old_edge], [new_edge]) = (old.as_slice(), new.as_slice()) else {
        return Err(());
    };
    if old_edge.role == "unsupported"
        || old_edge.role != new_edge.role
        || old_edge.caller.name != new_edge.caller.name
    {
        return Err(());
    }
    let old_specifier = old_edge
        .target
        .as_ref()
        .and_then(|target| target.snapshot_package.as_deref());
    let new_specifier = new_edge
        .target
        .as_ref()
        .and_then(|target| target.snapshot_package.as_deref());
    let (old_package, new_package) = match (old_specifier, new_specifier) {
        (None, None) => (None, None),
        (Some(old), Some(new)) if old == new => {
            let current = local_import::package_target(live.root, path, new).ok_or(())?;
            let committed = local_import::historical_package_target(
                historical.root,
                historical.revision.ok_or(())?,
                path,
                old,
                &current,
            )
            .ok_or(())?;
            (Some(committed), Some(current))
        }
        _ => return Err(()),
    };
    let before_value = cross_file_evidence(
        historical,
        path,
        before.file,
        old_edge,
        "before",
        old_package.as_ref(),
    );
    let after_value = cross_file_evidence(
        live,
        path,
        after.file,
        new_edge,
        "after",
        new_package.as_ref(),
    );
    live.observed_package = new_package;
    let before_value = before_value.ok_or(())?;
    let after_value = after_value.ok_or(())?;
    if before_value["destination_id"] == after_value["destination_id"] {
        return Ok(None);
    }
    if [before, after].iter().any(|entry| {
        entry
            .edges
            .iter()
            .filter(|edge| edge.caller.span.start == entry.function.span.start)
            .any(|edge| edge.target.is_none() || edge.role == "unsupported")
    }) {
        return Err(());
    }
    Ok(Some(
        json!({"kind": "redirected", "before":before_value, "after":after_value}),
    ))
}

type EdgeKey<'a> = (&'a str, &'static str, &'a str);
type Change<'a> = (&'static str, Option<&'a Edge>, Option<&'a Edge>);

fn by_edge<'a>(edges: &[&'a Edge], path: &Path) -> BTreeMap<EdgeKey<'a>, Vec<&'a Edge>> {
    let mut keyed: BTreeMap<_, Vec<_>> = BTreeMap::new();
    for edge in edges {
        if let Some(target) = verified_target(edge, path) {
            keyed
                .entry((edge.caller.name.as_str(), edge.role, target.name.as_str()))
                .or_default()
                .push(*edge);
        }
    }
    keyed
}

fn returns_by_caller<'a>(edges: &[&'a Edge]) -> BTreeMap<&'a str, usize> {
    let mut counts = BTreeMap::new();
    for edge in edges {
        if edge.role == "return" {
            *counts.entry(edge.caller.name.as_str()).or_insert(0) += 1;
        }
    }
    counts
}

fn different<'a>(before: &[&'a Edge], after: &[&'a Edge], path: &Path) -> (Vec<Change<'a>>, bool) {
    let mut after_keyed = by_edge(after, path);
    let mut removed = Vec::new();
    let mut ambiguous = false;
    for (key, mut old) in by_edge(before, path) {
        if let Some(new) = after_keyed.remove(&key) {
            // Equal multiplicity means the relationship is unchanged. With
            // unequal multiplicity, neither side identifies which occurrence
            // changed, so withhold those site-specific claims.
            ambiguous |= old.len() != new.len();
        } else {
            removed.append(&mut old);
        }
    }
    removed.sort_by_key(|edge| edge.call.start);

    let before_returns = returns_by_caller(before);
    let after_returns = returns_by_caller(after);
    let mut added: Vec<_> = after_keyed.into_values().flatten().collect();
    added.sort_by_key(|edge| edge.call.start);
    let added_returns: BTreeMap<_, _> = added
        .iter()
        .enumerate()
        .filter(|(_, edge)| edge.role == "return")
        .map(|(index, edge)| (edge.caller.name.as_str(), index))
        .collect();
    let mut paired = BTreeSet::new();
    let mut changes = Vec::new();
    for edge in removed {
        let caller = edge.caller.name.as_str();
        if edge.role == "return"
            && let Some(&next) = added_returns.get(caller)
        {
            if before_returns.get(caller) == Some(&1) && after_returns.get(caller) == Some(&1) {
                paired.insert(next);
                changes.push(("redirected", Some(edge), Some(added[next])));
                continue;
            }
            ambiguous = true;
        }
        changes.push(("removed", Some(edge), None));
    }
    for (index, edge) in added.into_iter().enumerate() {
        if !paired.contains(&index) {
            changes.push(("added", None, Some(edge)));
        }
    }
    (changes, ambiguous)
}

fn render(value: &Value, mcp: bool) -> Value {
    if mcp {
        json!({"content":[{"type":"text","text":value.to_string()}]})
    } else {
        value.clone()
    }
}

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    let object = args.as_object().ok_or("expected arguments object")?;
    if object
        .keys()
        .any(|key| !["repo", "path", "entry", "max_result_bytes"].contains(&key.as_str()))
    {
        return Err("unknown call-chain comparison argument".into());
    }
    let repo = args
        .get("repo")
        .and_then(Value::as_str)
        .ok_or("expected repo")?;
    if Path::new(repo).canonicalize().ok().as_deref() != Some(root) {
        return Err("repo must identify the active checkout".into());
    }
    let path = PathBuf::from(
        args.get("path")
            .and_then(Value::as_str)
            .filter(|path| crate::mcp::valid_source_argument(path))
            .ok_or("expected path")?,
    );
    let budget = match args.get("max_result_bytes") {
        None => 16_384,
        Some(value) => value
            .as_u64()
            .and_then(|n| u32::try_from(n).ok())
            .filter(|&n| n >= response::MIN_RESULT_BYTES)
            .ok_or("invalid max_result_bytes")?,
    }
    .min(1024 * 1024) as usize;
    if !valid_path(&path) {
        return Err("path must be a checkout-relative JS/TS file".into());
    }
    let entry = args
        .get("entry")
        .and_then(Value::as_str)
        .filter(|name| !name.is_empty() && name.chars().count() <= 512)
        .ok_or("expected entry")?;
    let (revision, before_source) = committed_source::read(root, &path)?;
    let after_source = search::read_source(root, &path)
        .ok_or("current source is missing, invalid or unsupported")?;
    let mut historical = Snapshot::new(root, Some(&revision));
    let mut live = Snapshot::new(root, None);
    let before = analyze_snapshot(root, &path, before_source)?
        .ok_or("source is invalid or outside the supported JS/TS subset")?;
    let after = analyze_snapshot(root, &path, after_source)?
        .ok_or("source is invalid or outside the supported JS/TS subset")?;
    let before_entry = selected(&before, entry)?;
    let after_entry = selected(&after, entry)?;
    let before_edges = reachable(&before, before_entry, &path);
    let after_edges = reachable(&after, after_entry, &path);
    let before_identity = local_import::source_identity(root, &path, &before.source);
    let after_identity = local_import::source_identity(root, &path, &after.source);
    let (changes, ambiguous) = different(&before_edges, &after_edges, &path);
    let before_context = ComparedEntry {
        file: &before,
        function: before_entry,
        edges: &before_edges,
    };
    let after_context = ComparedEntry {
        file: &after,
        function: after_entry,
        edges: &after_edges,
    };
    let cross_change = cross_file_change(
        &path,
        &before_context,
        &after_context,
        &mut historical,
        &mut live,
    );
    let package_current = live.package_is_current();
    let cross_change = if package_current {
        cross_change
    } else {
        Err(())
    };
    let unresolved = cross_change.is_err()
        || [&before_context, &after_context].iter().any(|entry| {
            entry.edges.iter().any(|edge| {
                if external(edge, &path) {
                    edge.caller.span.start != entry.function.span.start
                } else {
                    verified_target(edge, &path).is_none()
                }
            })
        });
    let mut value = json!({
        "status":"resolved", "path":path, "entry":entry, "before_revision":revision,
        "before_source_identity":before_identity, "after_source_identity":after_identity,
        "changes":[], "change_count":0,
        "coverage":if unresolved || ambiguous { "partial" } else { "supported_subset" },
    });
    if unresolved {
        value["unresolved_calls"] = json!(true);
    }
    if ambiguous {
        value["ambiguous_pairing"] = json!(true);
    }
    let cross_row = cross_change.ok().flatten();
    let total = changes.len() + usize::from(cross_row.is_some());
    let rows = changes
        .into_iter()
        .map(|(kind, old, new)| {
            json!({
                "kind":kind,
                "before":old.map(|edge| evidence(&before, &path, edge, "before", &before_identity)),
                "after":new.map(|edge| evidence(&after, &path, edge, "after", &after_identity)),
            })
        })
        .chain(cross_row);
    let mut accepted = Vec::new();
    // Reserve room for the omission notice even when the last candidate might fit.
    value["budget_truncated"] = json!(true);
    value["coverage"] = json!("partial");
    let mut used = render(&value, mcp).to_string().len();
    for row in rows {
        let count = accepted.len() + 1;
        used += response::outline_row_bytes(&row, mcp)
            + usize::from(count > 1)
            + count.to_string().len()
            - accepted.len().max(1).to_string().len();
        if used > budget {
            break;
        }
        accepted.push(row);
    }
    if accepted.len() == total {
        value
            .as_object_mut()
            .expect("comparison metadata")
            .remove("budget_truncated");
        if !unresolved && !ambiguous {
            value["coverage"] = json!("supported_subset");
        }
    }
    value["change_count"] = json!(accepted.len());
    value["changes"] = json!(accepted);
    let mut output = render(&value, mcp);
    if output.to_string().len() > budget {
        output = render(
            &json!({"status":"resolved", "coverage":"partial", "changes":[],
            "change_count":0, "budget_truncated":true}),
            mcp,
        );
    }
    if search::read_source(root, &path).as_deref() != Some(&after.source)
        || !live.is_current()
        || package_current && !live.package_is_current()
    {
        return Err("current source changed during call-chain comparison; retry".into());
    }
    Ok(output)
}
