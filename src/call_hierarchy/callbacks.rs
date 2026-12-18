//! Anonymous boundaries are source evidence only. They never enter the graph.
use super::*;

#[derive(Default)]
pub(super) struct Candidates {
    pub(super) sites: Vec<Site>,
    pub(super) omitted: bool,
}

pub(super) struct Site {
    pub(super) importer: Rc<Path>,
    pub(super) boundary: Span,
    pub(super) call: Span,
    pub(super) target: Rc<Target>,
}

pub(super) struct Evidence {
    pub(super) rows: Vec<Value>,
    pub(super) omitted: bool,
}

pub(super) fn collect(
    root: &Path,
    files: &BTreeMap<PathBuf, File>,
    path: &Path,
    selected: &Function,
    budget: &mut ScanBudget,
    named_sites: usize,
    mut bytes: usize,
) -> Result<Evidence, &'static str> {
    let mut candidates = std::mem::take(&mut budget.callbacks);
    candidates
        .sites
        .sort_by(|a, b| (&a.importer, a.call.start).cmp(&(&b.importer, b.call.start)));
    let mut evidence = Evidence {
        rows: Vec::new(),
        omitted: candidates.omitted,
    };
    let mut packages = PackageExportEvidence::default();
    let source = &files[path].source;
    let name = selected
        .decoded_name
        .as_deref()
        .unwrap_or_else(|| selected.spelling.source_text(source));
    let mut lookup: Option<(&Path, local_import::EndpointLookup)> = None;
    for site in &candidates.sites {
        let importer = site.importer.as_ref();
        let file = &files[importer];
        let target = &site.target;
        if !selected.supported
            || target.path.as_ref() != path
            || target.name != name
            || target.declaration.is_some_and(|span| span != selected.span)
            || (target.via_import && !selected.exported)
        {
            continue;
        }
        // Impact defers importer validation until a candidate matches.
        if target.via_import {
            match budget.config_allows(root, importer) {
                Ok(true) => {}
                result => {
                    if let Err(reason) = result {
                        budget.stopped.get_or_insert(reason);
                    }
                    evidence.omitted = true;
                    continue;
                }
            }
        }
        let package = if let Some(package) = &target.package {
            let span = packages
                .span(root, target, package)
                .ok_or("package export changed during callback lookup; retry")?;
            bytes += span.size() as usize;
            Some((package, span))
        } else {
            None
        };
        let forwarded = target.reexport.as_ref().zip(target.import);
        if let Some(((_, span), import)) = forwarded {
            bytes += span.size() as usize + import.size() as usize;
        }
        bytes += site.call.size() as usize + site.boundary.size() as usize;
        if named_sites + evidence.rows.len() >= 1000 || bytes > 256 * 1024 {
            evidence.omitted = true;
            return Ok(evidence);
        }
        if lookup.as_ref().is_some_and(|(path, _)| *path != importer) {
            lookup = None;
        }
        let (_, lookup) = lookup.get_or_insert_with(|| {
            (
                importer,
                local_import::EndpointLookup::new(importer, &file.source),
            )
        });
        let mut row = json!({
            "call_site": lookup.endpoint(site.call),
            "callback": lookup.endpoint(site.boundary),
        });
        if let Some((package, span)) = package {
            row["package_export"] = package.evidence(span);
        }
        if let Some(((module, span), import)) = forwarded {
            row["import"] = lookup.endpoint(import);
            row["reexport"] = local_import::endpoint(module, &files[module.as_ref()].source, *span);
        }
        evidence.rows.push(row);
    }
    Ok(evidence)
}

// Account for the comma between adjacent rows and the MCP string envelope.
// Once a row fails to fit, subsequent collections also stay empty.
pub(super) fn prefix(rows: Vec<Value>, used: &mut usize, limit: usize, mcp: bool) -> Vec<Value> {
    let mut kept = Vec::new();
    for row in rows {
        *used += crate::response::outline_row_bytes(&row, mcp) + usize::from(!kept.is_empty());
        if *used > limit {
            break;
        }
        kept.push(row);
    }
    kept
}

impl Evidence {
    pub(super) fn add_to_hierarchy(self, value: &mut Value) -> Result<(), &'static str> {
        const LIMIT: usize = 1024 * 1024;
        let size = |v: &Value| crate::response::rendered_len(v, true);
        value["anonymous_sites"] = json!([]);
        value["anonymous_sites_omitted"] = json!(self.omitted);
        if self.omitted {
            value["coverage"] = json!("partial");
        }
        let mut used = size(value);
        let count = self.rows.len();
        let rows = prefix(self.rows, &mut used, LIMIT, true);
        if rows.len() < count {
            value["coverage"] = json!("partial");
            value["anonymous_sites_omitted"] = json!(true);
        }
        value["anonymous_sites"] = Value::Array(rows);
        if used > LIMIT && size(value) > LIMIT {
            return Err("caller JSON result exceeds 1 MiB");
        }
        Ok(())
    }
}
