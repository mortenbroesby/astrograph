//! Compare verified, reachable edges in one file before and after a local edit.

use super::{Edge, File, ScanBudget, analyze_mode, source_extension};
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

fn analyze(root: &Path, path: &Path, source: String) -> Result<File, String> {
    let mut budget = ScanBudget::new();
    analyze_mode(
        root,
        path,
        std::slice::from_ref(&path.to_path_buf()),
        source,
        &mut budget,
        true,
        None,
    )
    .map_err(|reason| reason.to_owned())?
    .ok_or_else(|| "source is invalid or outside the supported JS/TS subset".into())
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
    let before = analyze(root, &path, before_source)?;
    let after = analyze(root, &path, after_source)?;
    let before_entry = selected(&before, entry)?;
    let after_entry = selected(&after, entry)?;
    let before_edges = reachable(&before, before_entry, &path);
    let after_edges = reachable(&after, after_entry, &path);
    let before_identity = local_import::source_identity(root, &path, &before.source);
    let after_identity = local_import::source_identity(root, &path, &after.source);
    let (changes, ambiguous) = different(&before_edges, &after_edges, &path);
    let unresolved = before_edges
        .iter()
        .chain(&after_edges)
        .any(|edge| verified_target(edge, &path).is_none());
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
    let total = changes.len();
    let mut accepted = Vec::new();
    // Reserve room for the omission notice even when the last candidate might fit.
    value["budget_truncated"] = json!(true);
    value["coverage"] = json!("partial");
    let mut used = render(&value, mcp).to_string().len();
    for (kind, old, new) in changes {
        let row = json!({
            "kind":kind,
            "before":old.map(|edge| evidence(&before, &path, edge, "before", &before_identity)),
            "after":new.map(|edge| evidence(&after, &path, edge, "after", &after_identity)),
        });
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
    if search::read_source(root, &path).as_deref() != Some(&after.source) {
        return Err("current source changed during call-chain comparison; retry".into());
    }
    Ok(output)
}
