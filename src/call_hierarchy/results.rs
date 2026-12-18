//! Format verified relationships from one bounded scan. Recheck sources before returning.
use super::*;

impl ResolvedTarget<'_> {
    fn symbol(&self) -> Value {
        json!({"id": self.request.symbol_id, "name": self.request.name, "file": self.request.target_path})
    }

    fn endpoint(&self) -> Value {
        local_import::endpoint(
            self.request.target_path,
            &self.file.source,
            self.function.span,
        )
    }

    fn matches(&self, destination: &Target) -> bool {
        destination.path.as_ref() == self.request.target_path
            && destination.name == self.name
            && (!destination.via_import || self.function.exported)
            && destination
                .declaration
                .is_none_or(|span| span == self.function.span)
    }
}

// References report additional reasons for partial coverage in their own response.
fn add_scan_coverage(value: &mut Value, budget: &ScanBudget, unrepresentable_paths: usize) {
    if let Some(reason) = budget.stopped {
        value["coverage"] = json!("partial");
        value["coverage_reason"] = json!(reason);
        value["next_step"] = json!(crate::semantic_references::PARTIAL_GUIDANCE);
    }
    if unrepresentable_paths > 0 {
        value["skipped_non_utf8_paths"] = json!(unrepresentable_paths);
    }
}

pub(super) fn references(
    root: &Path,
    scan: &LookupScan,
    resolved: ResolvedTarget<'_>,
    budget: &ScanBudget,
) -> Result<Value, String> {
    let files = &scan.files;
    let (unresolved_import_files, unresolved_omitted) = coverage::unresolved(files);
    let (skipped_files, skipped_omitted) = coverage::paths(scan.skipped.iter());
    let mut rows = Vec::new();
    let mut bytes = 0;
    let mut truncated = false;
    let mut package_evidence = PackageExportEvidence::default();
    'files: for (path, file) in files {
        for reference in &file.references {
            let destination = &reference.target;
            if !resolved.matches(destination) {
                continue;
            }
            let mut row = json!({
                "site": local_import::endpoint(path, &file.source, reference.site),
                "kind": if destination.via_import { "imported" } else { "local" },
            });
            // Bound copying of import statements before constructing a row.
            if let Some(span) = destination.import {
                if span.size() as usize > 256 * 1024 {
                    truncated = true;
                    break 'files;
                }
                row["import"] = local_import::endpoint(path, &file.source, span);
            }
            if let Some((module, span)) = &destination.reexport {
                let Some(intermediate) = files.get(module.as_ref()) else {
                    continue;
                };
                if span.size() as usize > 256 * 1024 {
                    truncated = true;
                    break 'files;
                }
                row["reexport"] = local_import::endpoint(module, &intermediate.source, *span);
            }
            if let Some(package) = &destination.package {
                let Some(span) = package_evidence.span(root, destination, package) else {
                    return Err("package export changed during reference lookup; retry".into());
                };
                row["package_export"] = package.evidence(span);
            }
            bytes += crate::response::outline_row_bytes(&row, true) + 1;
            if rows.len() >= 1000 || bytes > 512 * 1024 {
                truncated = true;
                break 'files;
            }
            rows.push(row);
        }
    }
    if !sources_current(root, files) {
        return Err("source changed during reference lookup; retry".into());
    }
    let partial = truncated
        || budget.stopped.is_some()
        || !scan.skipped.is_empty()
        || scan.unrepresentable_paths > 0
        || !unresolved_import_files.is_empty()
        || unresolved_omitted;
    Ok(json!({
        "status": "resolved", "symbol": resolved.symbol(),
        "source": resolved.endpoint(),
        "reference_count": rows.len(), "references": rows,
        "coverage": if partial { "partial" } else { "supported_subset" },
        "coverage_reason": budget.stopped,
        "references_omitted": truncated,
        "unresolved_import_files": unresolved_import_files,
        "skipped_files": skipped_files, "skipped_non_utf8_paths": scan.unrepresentable_paths,
        "diagnostic_paths_omitted": skipped_omitted || unresolved_omitted,
        "limits": crate::semantic_references::LIMITS,
    }))
}

pub(super) fn callees(
    root: &Path,
    scan: &LookupScan,
    resolved: ResolvedTarget<'_>,
    budget: &ScanBudget,
) -> Result<Value, String> {
    let files = &scan.files;
    let mut callees = Vec::new();
    let mut package_evidence = PackageExportEvidence::default();
    let mut destination_identities = BTreeMap::new();
    let mut site_bytes = 0;
    for edge in &resolved.file.edges {
        if edge.caller.span != resolved.function.span {
            continue;
        }
        site_bytes += (edge.call.end - edge.call.start) as usize;
        if callees.len() >= MAX_CALLEE_SITES || site_bytes > 256 * 1024 {
            return Err(
                "callee output exceeds 1000 call sites or 256 KiB call expression bytes".into(),
            );
        }
        let mut row = json!({
            "call_site": local_import::endpoint(resolved.request.target_path, &resolved.file.source, edge.call),
            "status": "unresolved",
            "reason": "unsupported call or unresolved binding",
        });
        if let Some(destination) = &edge.target {
            row["reason"] = json!("destination is unavailable, unsupported or ambiguous");
            let module = destination.path.as_ref();
            let route = scan
                .reexports
                .get(&(Rc::clone(&destination.path), destination.name.clone()));
            let (final_path, final_name, hop) = match route {
                Some(Err(())) => {
                    callees.push(row);
                    continue;
                }
                Some(Ok(Some(hop))) => (hop.path.as_path(), hop.name.as_str(), Some(hop)),
                _ => (module, destination.name.as_str(), None),
            };
            if let Some(file) = files.get(final_path) {
                let intermediate = if let Some(hop) = hop {
                    let evidence = files.get(module).filter(|_| {
                        scan.terminal_trees.get(final_path).is_some_and(|tree| {
                            local_import::is_direct_reexport_destination(
                                tree,
                                &file.source,
                                &hop.name,
                            )
                        })
                    });
                    let Some(intermediate) = evidence else {
                        callees.push(row);
                        continue;
                    };
                    Some(local_import::endpoint(
                        module,
                        &intermediate.source,
                        hop.span,
                    ))
                } else {
                    None
                };
                if let Some(function) = file.unique_destination(destination.declaration, final_name)
                {
                    row["status"] = json!("resolved");
                    row.as_object_mut()
                        .expect("row is an object")
                        .remove("reason");
                    row["destination"] =
                        local_import::endpoint(final_path, &file.source, function.span);
                    let selected_name = function
                        .decoded_name
                        .as_deref()
                        .unwrap_or_else(|| function.spelling.source_text(&file.source));
                    if let Some(selection) = declaration_selection(
                        root,
                        final_path,
                        &file.source,
                        selected_name,
                        function.span,
                        &mut destination_identities,
                    ) {
                        row["selection"] = json!(selection);
                    }
                    if let Some(package) = &destination.package {
                        let Some(span) = package_evidence.span(root, destination, package) else {
                            return Err("package export changed during callee lookup; retry".into());
                        };
                        site_bytes += span.size() as usize;
                        if site_bytes > 256 * 1024 {
                            return Err(
                                "callee output exceeds 256 KiB call and package evidence".into()
                            );
                        }
                        row["package_export"] = package.evidence(span);
                    }
                    if let Some(intermediate) = intermediate {
                        row["reexport"] = intermediate;
                    }
                }
            }
        }
        callees.push(row);
    }
    if !sources_current(root, files) {
        return Err("source changed during callee lookup; retry".into());
    }
    let mut value = json!({
        "symbol": resolved.symbol(),
        "source": resolved.endpoint(),
        "repo": resolved.request.repo, "direction": "callees", "depth": 1, "depth_reached": 1,
        "call_count": callees.len(), "callees": callees,
        "coverage": "supported_subset", "limits": LIMITS, "skipped_files": scan.skipped,
    });
    add_scan_coverage(&mut value, budget, scan.unrepresentable_paths);
    if value.to_string().len() > 1024 * 1024
        && (!omit_callee_selections(&mut value) || value.to_string().len() > 1024 * 1024)
    {
        return Err("callee JSON result exceeds 1 MiB".into());
    }
    Ok(value)
}

pub(super) fn callers(
    root: &Path,
    scan: &LookupScan,
    resolved: ResolvedTarget<'_>,
    budget: &mut ScanBudget,
) -> Result<Value, String> {
    let files = &scan.files;
    let mut package_evidence = PackageExportEvidence::default();
    let mut callers = BTreeMap::<(PathBuf, u32), Value>::new();
    let mut site_count = 0;
    let mut site_bytes = 0;
    for (path, file) in files {
        for edge in &file.edges {
            let Some(destination) = &edge.target else {
                continue;
            };
            if !resolved.matches(destination) {
                continue;
            }
            site_count += 1;
            site_bytes += (edge.call.end - edge.call.start) as usize;
            if site_count > 1000 || site_bytes > 256 * 1024 {
                return Err(
                    "caller output exceeds 1000 call sites or 256 KiB call expression bytes".into(),
                );
            }
            let mut site = local_import::endpoint(path, &file.source, edge.call);
            if let Some(package) = &destination.package {
                let Some(span) = package_evidence.span(root, destination, package) else {
                    return Err("package export changed during caller lookup; retry".into());
                };
                site_bytes += span.size() as usize;
                if site_bytes > 256 * 1024 {
                    return Err("caller output exceeds 256 KiB call and package evidence".into());
                }
                site["package_export"] = package.evidence(span);
            }
            let caller = callers.entry((path.clone(), edge.caller.span.start)).or_insert_with(|| {
                json!({"id":format!("{}::{}#function",path.display(),edge.caller.name),
                    "name":edge.caller.name,"file":path,"line":file.source[..edge.caller.span.start as usize].bytes().filter(|b| *b == b'\n').count() + 1,
                    "call_lines":[],"call_sites":[],"target":resolved.request.symbol_id})
            });
            let line = site["start_line"].clone();
            if let Some(lines) = caller["call_lines"].as_array_mut()
                && !lines.contains(&line)
            {
                lines.push(line);
            }
            if let Some(sites) = caller["call_sites"].as_array_mut() {
                sites.push(site);
            }
        }
    }
    let sites = callbacks::collect(
        root,
        files,
        resolved.request.target_path,
        resolved.function,
        budget,
        site_count,
        site_bytes,
    )?;
    if !sources_current(root, files) {
        return Err("source changed during caller lookup; retry".into());
    }
    let callers: Vec<_> = callers.into_values().collect();
    let mut symbol = resolved.symbol();
    symbol["line"] = resolved.endpoint()["start_line"].clone();
    let (skipped_files, skipped_omitted) = coverage::paths(scan.skipped.iter());
    let mut value = json!({
        "symbol": symbol, "repo": resolved.request.repo, "direction": "callers",
        "depth": 1, "depth_reached": 1, "caller_count": callers.len(),
        "direct_caller_count": callers.len(), "callers": callers,
        "call_lines_basis": "resolved_binding", "coverage": "supported_subset",
        "limits": LIMITS, "skipped_files": skipped_files,
    });
    add_scan_coverage(&mut value, budget, scan.unrepresentable_paths);
    let (unresolved, unresolved_omitted) = coverage::unresolved(files);
    if !scan.skipped.is_empty()
        || scan.unrepresentable_paths > 0
        || !unresolved.is_empty()
        || unresolved_omitted
    {
        value["coverage"] = json!("partial");
        if budget.stopped.is_none() {
            value["coverage_reason"] =
                json!("some imports or files are unsupported or unavailable");
        }
        value["next_step"] = json!(crate::semantic_references::PARTIAL_GUIDANCE);
    }
    value["unresolved_import_files"] = json!(unresolved);
    value["diagnostic_paths_omitted"] = json!(skipped_omitted || unresolved_omitted);
    if !skipped_files.is_empty() || !unresolved.is_empty() {
        // Size the actual callback collection before its prefix is selected.
        value["anonymous_sites"] = json!(sites.rows);
        value["anonymous_sites_omitted"] = json!(sites.omitted);
        if crate::response::rendered_len(&value, true) > 1024 * 1024 {
            coverage::omit_examples(&mut value);
        }
    }
    sites.add_to_hierarchy(&mut value)?;
    Ok(value)
}
