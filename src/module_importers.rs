//! Verified direct importers of one current ESM module.
use crate::{declarations, local_import, response, search, walker};
use serde_json::{Value, json};
use std::path::{Component, Path};
use tree_sitter::{Node, Tree};

const MAX_FILES: usize = 2000;
const MAX_SOURCE_BYTES: usize = 16 * 1024 * 1024;
const MAX_ROWS: usize = 1000;
const MAX_ROW_BYTES: usize = 512 * 1024;
const MAX_PACKAGE_LOOKUPS: usize = 4096;
const LIMITS: &[&str] = &[
    "Static named imports in eligible ESM JS, TS and TSX files; no default-only, namespace-only, dynamic or re-export resolution",
    "Bounded checkout walk; 512 KiB per file, 2000 eligible files, 16 MiB total source and 4096 workspace export lookups",
    "At most 1000 complete rows and 512 KiB retained row bytes; byte limits retain a deterministic path/source-ordered prefix",
];

fn typescript_module(path: &Path) -> bool {
    matches!(
        path.extension().and_then(|ext| ext.to_str()),
        Some("ts" | "tsx")
    )
}

fn workspace_module(path: &Path) -> bool {
    matches!(
        path.extension().and_then(|ext| ext.to_str()),
        Some("js" | "mjs")
    )
}

fn import_tree(path: &Path, source: &str) -> Option<Tree> {
    if typescript_module(path) {
        return local_import::import_tree(path, source).ok();
    }
    declarations::parse_javascript(source, declarations::Dialect::from_path(path)?)
}

fn named_import(statement: Node<'_>) -> bool {
    statement
        .named_children(&mut statement.walk())
        .find(|child| child.kind() == "import_clause")
        .and_then(|clause| {
            clause
                .named_children(&mut clause.walk())
                .find(|child| child.kind() == "named_imports")
        })
        .is_some_and(|named| {
            named
                .named_children(&mut named.walk())
                .any(|child| child.kind() == "import_specifier")
        })
}

struct Importers {
    rows: Vec<Value>,
    bytes: usize,
    omitted: bool,
}

impl Importers {
    fn push(
        &mut self,
        importer: &Path,
        source: &str,
        token: Node<'_>,
        package: Option<&local_import::PackageTarget>,
    ) {
        if self.omitted {
            return;
        }
        let range = token.byte_range();
        if self.rows.len() == MAX_ROWS || range.len() > MAX_ROW_BYTES - self.bytes {
            self.omitted = true;
            return;
        }
        let Some(specifier) = local_import::endpoint_range(importer, source, range) else {
            self.omitted = true;
            return;
        };
        let mut row = json!({"specifier":specifier, "status":"resolved"});
        if let Some(package) = package {
            row["package_export"] = local_import::endpoint(
                &package.manifest,
                &package.manifest_source,
                package.export_span,
            );
        }
        let size = row.to_string().len();
        if size > MAX_ROW_BYTES - self.bytes {
            self.omitted = true;
            return;
        }
        self.bytes += size;
        self.rows.push(row);
    }
}

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    let args = args
        .as_object()
        .ok_or("expected module importer arguments")?;
    if args
        .keys()
        .any(|key| !matches!(key.as_str(), "path" | "max_result_bytes"))
    {
        return Err("unknown module importer argument".into());
    }
    let budget = args
        .get("max_result_bytes")
        .map(|value| {
            value
                .as_u64()
                .and_then(|n| u32::try_from(n).ok())
                .filter(|&n| n >= response::MIN_RESULT_BYTES)
                .ok_or("invalid max_result_bytes")
        })
        .transpose()?
        .unwrap_or(16384)
        .min(1024 * 1024) as usize;
    let target = args
        .get("path")
        .and_then(Value::as_str)
        .filter(|p| crate::mcp::valid_source_argument(p))
        .map(Path::new)
        .filter(|p| {
            p.components()
                .all(|component| matches!(component, Component::Normal(_)))
        })
        .filter(|path| typescript_module(path) || workspace_module(path))
        .ok_or("expected a checkout-relative ESM module path")?;
    if !walker::eligible_path(root, target) {
        return Err("module path is not eligible".into());
    }
    let target_source = search::read_source(root, target).ok_or("module source is unavailable")?;
    import_tree(target, &target_source).ok_or("invalid module source")?;
    let workspace_target = workspace_module(target);
    let target_stem = target.with_extension("");
    let (mut paths, partial_walk) =
        walker::outline_paths(root, Path::new("")).ok_or("cannot discover module importers")?;
    paths.retain(|path| typescript_module(path) || (workspace_target && workspace_module(path)));
    let mut skipped = Vec::new();
    let mut unresolved = Vec::new();
    let mut partial = partial_walk || paths.len() > MAX_FILES;
    let extensionless_unique = unique_module(root, target);
    let mut rows = Importers {
        rows: Vec::new(),
        bytes: 0,
        omitted: false,
    };
    let mut accepted_sources = Vec::new();
    let mut accepted_packages = Vec::new();
    let mut package_lookups = 0;
    let mut total = 0;
    let mut skipped_non_utf8 = 0;
    let mut accepted_extensionless = false;
    for importer in paths.iter().take(MAX_FILES) {
        if importer.to_str().is_none() {
            partial = true;
            skipped_non_utf8 += 1;
            continue;
        }
        let Some(source) = search::read_source(root, importer) else {
            partial = true;
            skipped.push(importer);
            continue;
        };
        total += source.len();
        if total > MAX_SOURCE_BYTES {
            partial = true;
            break;
        }
        let Some(tree) = import_tree(importer, &source) else {
            partial = true;
            skipped.push(importer);
            continue;
        };
        let before = rows.rows.len();
        let mut uncertain = false;
        let mut resolved = [None; 2];
        for statement in tree
            .root_node()
            .named_children(&mut tree.root_node().walk())
        {
            if statement.kind() != "import_statement" {
                continue;
            }
            let Some(token) = statement.child_by_field_name("source") else {
                continue;
            };
            let Some(specifier) = declarations::module_specifier(&source[token.byte_range()])
            else {
                continue;
            };
            let mut extensionless = false;
            let package = if let Some(base) = local_import::target_path(importer, &specifier) {
                extensionless = base.extension().is_none();
                if base != target && (!extensionless || base != target_stem) {
                    continue;
                }
                if !named_import(statement) {
                    uncertain = true;
                    continue;
                }
                let verified = *resolved[usize::from(extensionless)].get_or_insert_with(|| {
                    local_import::resolve_module_file(root, importer, base, |path| {
                        paths
                            .binary_search_by(|listed| listed.as_os_str().cmp(path.as_os_str()))
                            .is_ok()
                    })
                    .as_deref()
                        == Some(target)
                });
                if (extensionless && !extensionless_unique) || !verified {
                    uncertain = true;
                    continue;
                }
                None
            } else if workspace_target && local_import::supported_package_subpath(&specifier) {
                if package_lookups == MAX_PACKAGE_LOOKUPS {
                    uncertain = true;
                    continue;
                }
                package_lookups += 1;
                let Some(package) = local_import::package_target(root, importer, &specifier) else {
                    uncertain = true;
                    continue;
                };
                if package.path != target {
                    continue;
                }
                if !named_import(statement) {
                    uncertain = true;
                    continue;
                }
                Some(package)
            } else {
                continue;
            };
            let previous = rows.rows.len();
            rows.push(importer, &source, token, package.as_ref());
            if let Some(package) = package
                && rows.rows.len() > previous
            {
                accepted_packages.push(package);
            }
            accepted_extensionless |= extensionless && rows.rows.len() > previous;
        }
        if uncertain {
            partial = true;
            unresolved.push(importer);
        }
        if rows.rows.len() > before {
            accepted_sources.push((importer, blake3::hash(source.as_bytes())));
        }
    }

    if search::read_source(root, target).as_deref() != Some(&target_source)
        || (accepted_extensionless && !unique_module(root, target))
        || accepted_sources.iter().any(|(path, digest)| {
            !local_import::config_allows_lookup(root, path)
                || search::read_source(root, path)
                    .is_none_or(|current| blake3::hash(current.as_bytes()) != *digest)
        })
        || accepted_packages
            .iter()
            .any(|package| !package.still_current(root))
    {
        return Err("source changed during module importer lookup; retry".into());
    }
    Ok(bound(
        json!({
            "status":"resolved", "target":target,
            "coverage":if partial || rows.omitted { "partial" } else { "supported_subset" },
            "importer_count":rows.rows.len(), "importers":rows.rows, "importers_omitted":rows.omitted,
            "unresolved_import_files":unresolved, "skipped_files":skipped,
            "skipped_non_utf8_paths":skipped_non_utf8, "limits":LIMITS
        }),
        budget,
        mcp,
    ))
}

fn unique_module(root: &Path, target: &Path) -> bool {
    let mut entries_left = 4096usize;
    local_import::check_unique_filename(&root.join(target), || {
        entries_left = entries_left.checked_sub(1).ok_or("directory entry bound")?;
        Ok(())
    })
    .unwrap_or(false)
}

fn bound(mut value: Value, budget: usize, mcp: bool) -> Value {
    let render = |data: &Value| {
        if mcp {
            json!({"content":[{"type":"text","text":data.to_string()}]})
        } else {
            data.clone()
        }
    };
    let full = render(&value);
    if full.to_string().len() <= budget {
        return full;
    }
    let rows = std::mem::take(value["importers"].as_array_mut().expect("importer rows"));
    value["coverage"] = json!("partial");
    value["importers_omitted"] = json!(true);
    value["budget_truncated"] = json!(true);
    value["importer_count"] = json!(0);
    let mut used = render(&value).to_string().len();
    if used > budget {
        return render(
            &json!({"status":"resolved", "coverage":"partial", "importers":[],
            "importer_count":0, "importers_omitted":true, "budget_truncated":true}),
        );
    }
    let mut prefix = Vec::new();
    for row in rows {
        let count = prefix.len() + 1;
        let next = used
            + response::outline_row_bytes(&row, mcp)
            + usize::from(!prefix.is_empty())
            + count.to_string().len()
            - prefix.len().max(1).to_string().len();
        if next > budget {
            break;
        }
        used = next;
        prefix.push(row);
    }
    value["importer_count"] = json!(prefix.len());
    value["importers"] = json!(prefix);
    render(&value)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn finds_unused_named_import_and_rejects_decoy() -> Result<(), Box<dyn std::error::Error>> {
        let root = std::env::temp_dir().join(format!(
            "astrograph-module-importers-{}",
            std::process::id()
        ));
        std::fs::create_dir_all(root.join("billing"))?;
        std::fs::create_dir_all(root.join("clients"))?;
        std::fs::create_dir_all(root.join("examples"))?;
        std::fs::write(
            root.join("billing/pricing.ts"),
            "export function price() { return 1; }\nexport function tax() { return 2; }\n",
        )?;
        std::fs::write(
            root.join("examples/pricing.ts"),
            "export function price() { return 1; }\nexport function tax() { return 2; }\n",
        )?;
        std::fs::write(
            root.join("clients/checkout.ts"),
            "import { price as subtotal } from \"../billing/pricing\";\nsubtotal();\n",
        )?;
        std::fs::write(
            root.join("clients/staged.ts"),
            "import { tax } from \"../billing/pricing\";\nexport const pending = true;\n",
        )?;
        let value = lookup(
            &root.canonicalize()?,
            &json!({"path":"billing/pricing.ts"}),
            false,
        )?;
        assert_eq!(value["importer_count"], 2);
        assert_eq!(
            value["importers"][1]["specifier"]["excerpt"],
            "\"../billing/pricing\""
        );
        std::fs::write(
            root.join("clients/staged.ts"),
            "import { tax } from \"../examples/pricing\";\nexport const pending = true;\n",
        )?;
        let value = lookup(
            &root.canonicalize()?,
            &json!({"path":"billing/pricing.ts"}),
            false,
        )?;
        assert_eq!(value["importer_count"], 1);
        std::fs::remove_dir_all(root)?;
        Ok(())
    }
}
