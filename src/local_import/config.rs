use serde_json::Value;
use std::path::{Path, PathBuf};

pub(crate) fn target_path(importer: &Path, specifier: &str) -> Option<PathBuf> {
    if !specifier.starts_with("./") && !specifier.starts_with("../") {
        return None;
    }
    let mut path = importer.parent()?.to_path_buf();
    let mut saw_name = false;
    for component in specifier.strip_prefix("./").unwrap_or(specifier).split('/') {
        match component {
            ".." if !saw_name && path.pop() => {}
            name if !name.is_empty() && !name.starts_with('.') => {
                path.push(name);
                saw_name = true;
            }
            _ => return None,
        }
    }
    if !saw_name {
        return None;
    }
    Some(path)
}

pub(crate) fn config_allows_resolution(
    importer: &Path,
    workspace_specifier: Option<&str>,
    workspace_needs_compiler_mode: bool,
    mut read: impl FnMut(&Path) -> Result<Option<String>, ()>,
) -> bool {
    let mut directory = importer.parent();
    let mut config = None;
    while let Some(dir) = directory {
        let path = dir.join("tsconfig.json");
        match read(&path) {
            Ok(Some(source)) => {
                config = Some((path, source));
                break;
            }
            Ok(None) => (),
            Err(()) => return false,
        }
        directory = dir.parent();
    }
    let mut seen = Vec::new();
    let mut explicit_bundler_resolution = false;
    let mut module_defaults_to_bundler = None;
    while let Some((path, source)) = config {
        if seen.len() == 16 || seen.contains(&path) {
            return false;
        }
        seen.push(path.clone());
        let Ok(value) = serde_json::from_str::<Value>(&source) else {
            return false;
        };
        let Some(object) = value.as_object() else {
            return false;
        };
        if object.contains_key("references") {
            return false;
        }
        if let Some(options) = object.get("compilerOptions") {
            let Some(options) = options.as_object() else {
                return false;
            };
            if workspace_needs_compiler_mode {
                // Validate explicit modes below. The closest module setting
                // supplies the default when no resolution mode was configured.
                explicit_bundler_resolution |= options.contains_key("moduleResolution");
                if module_defaults_to_bundler.is_none() {
                    module_defaults_to_bundler = options.get("module").map(|mode| {
                        mode.as_str()
                            .is_some_and(|mode| mode.eq_ignore_ascii_case("preserve"))
                    });
                }
            }
            if [
                "moduleSuffixes",
                "rootDirs",
                "customConditions",
                "allowArbitraryExtensions",
                "rewriteRelativeImportExtensions",
            ]
            .iter()
            .any(|key| options.contains_key(*key))
                || workspace_specifier.is_some_and(|specifier| {
                    options.contains_key("baseUrl")
                        || options
                            .get("resolvePackageJsonExports")
                            .is_some_and(|value| value.as_bool() != Some(true))
                        || options.get("paths").is_some_and(|paths| {
                            paths.as_object().is_none_or(|paths| {
                                paths.keys().any(|pattern| match pattern.split_once('*') {
                                    None => pattern == specifier,
                                    Some((prefix, suffix)) => {
                                        suffix.contains('*')
                                            || specifier
                                                .strip_prefix(prefix)
                                                .is_some_and(|rest| rest.ends_with(suffix))
                                    }
                                })
                            })
                        })
                })
                || options.get("moduleResolution").is_some_and(|v| {
                    !v.as_str()
                        .is_some_and(|s| s.eq_ignore_ascii_case("bundler"))
                })
            {
                return false;
            }
        }
        config = match object.get("extends") {
            None => None,
            Some(Value::String(base)) if base.starts_with("./") || base.starts_with("../") => {
                let Some(mut next) = target_path(&path, base) else {
                    return false;
                };
                if next.extension().is_none() {
                    next.set_extension("json");
                }
                let Ok(Some(source)) = read(&next) else {
                    return false;
                };
                Some((next, source))
            }
            _ => return false,
        };
    }
    !workspace_needs_compiler_mode
        || explicit_bundler_resolution
        || module_defaults_to_bundler == Some(true)
}
