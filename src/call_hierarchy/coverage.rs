use super::*;

// Diagnostic paths are relative discovered paths, sorted by the scan. Bound
// both count and bytes so optional metadata cannot dominate the response.
pub(super) fn paths<'a>(paths: impl Iterator<Item = &'a PathBuf>) -> (Vec<&'a PathBuf>, bool) {
    let mut result = Vec::new();
    let mut bytes = 0;
    let mut omitted = false;
    for path in paths {
        let size = path.as_os_str().len();
        if result.len() >= 32 || bytes + size > 4096 {
            omitted = true;
            continue;
        }
        bytes += size;
        result.push(path);
    }
    (result, omitted)
}

pub(super) fn unresolved(files: &BTreeMap<PathBuf, File>) -> (Vec<&PathBuf>, bool) {
    paths(
        files
            .iter()
            .filter(|(_, file)| file.unresolved_imports > 0)
            .map(|(path, _)| path),
    )
}

pub(crate) fn omit_examples(value: &mut Value) {
    for key in ["unresolved_import_files", "skipped_files"] {
        if value[key].as_array().is_some_and(|paths| !paths.is_empty()) {
            value[key] = json!([]);
            value["diagnostic_paths_omitted"] = json!(true);
        }
    }
}

// Compact results already carry budget_truncated. Keep the more specific
// marker whenever it fits alongside the original cause and required fields.
pub(crate) fn mark_compact_omission(value: &mut Value, budget: usize, mcp: bool) {
    value["diagnostic_paths_omitted"] = json!(true);
    if crate::response::rendered_len(value, mcp) > budget {
        let original = value["next_step"].take();
        value["next_step"] = json!("search --include");
        if crate::response::rendered_len(value, mcp) > budget {
            if let Some(fields) = value.as_object_mut() {
                fields.remove("diagnostic_paths_omitted");
            }
            value["next_step"] = original;
        }
    }
}
