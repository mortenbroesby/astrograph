//! Verified literal exports of packages belonging to this checkout.

use crate::{committed_source, search, source_range::ByteSpan};
use globset::{GlobBuilder, GlobSet, GlobSetBuilder};
use serde::de::IgnoredAny;
use serde_json::Value;
use std::{
    io::ErrorKind,
    path::{Component, Path, PathBuf},
};

const MAX_MANIFEST: usize = 16 * 1024;
const MAX_ANCESTORS: usize = 32;
const MAX_WORKSPACE_MEMBERS: usize = 128;

#[derive(Clone, PartialEq, Eq)]
pub(crate) struct PackageTarget {
    pub path: PathBuf,
    pub manifest: PathBuf,
    pub manifest_source: String,
    pub export_span: ByteSpan,
    installed: bool,
    importer: PathBuf,
    specifier: String,
}

impl PackageTarget {
    pub(crate) fn has_workspaces(root: &Path) -> bool {
        read_manifest(root, Path::new("package.json"))
            .is_some_and(|(_, value)| value.get("workspaces").is_some_and(Value::is_array))
    }

    pub(crate) fn evidence(&self, span: ByteSpan) -> Value {
        let mut endpoint = super::endpoint(&self.manifest, &self.manifest_source, span);
        if matches!(
            self.path.extension().and_then(|e| e.to_str()),
            Some("ts" | "tsx")
        ) {
            endpoint["resolution"] = Value::from(if self.installed {
                "installed_workspace"
            } else {
                "source_workspace"
            });
        }
        endpoint
    }

    pub(crate) fn repeated_export_span(&self) -> ByteSpan {
        repeated_export_span(&self.manifest_source).unwrap_or(self.export_span)
    }

    pub(crate) fn still_current(&self, root: &Path) -> bool {
        package_target(root, &self.importer, &self.specifier).as_ref() == Some(self)
    }

    pub(crate) fn matches(&self, importer: &Path, specifier: &str) -> bool {
        self.importer == importer && self.specifier == specifier
    }
}

// The manifest has already been validated. Track top-level punctuation here
// and let serde decode each key and skip each complete value.
fn repeated_export_span(source: &str) -> Option<ByteSpan> {
    fn trim(source: &str) -> &str {
        source.trim_start_matches([' ', '\t', '\r', '\n'])
    }

    let mut rest = trim(trim(source).strip_prefix('{')?);
    let mut span = None;
    loop {
        let mut keys = serde_json::Deserializer::from_str(rest).into_iter::<String>();
        let key = keys.next()?.ok()?;
        let value = trim(trim(&rest[keys.byte_offset()..]).strip_prefix(':')?);
        let mut values = serde_json::Deserializer::from_str(value).into_iter::<IgnoredAny>();
        values.next()?.ok()?;
        rest = trim(&value[values.byte_offset()..]);

        if key == "exports" {
            if span.is_some() || !value.starts_with('{') {
                return None;
            }
            let start = source.len() - value.len();
            span = Some(ByteSpan::new(
                start.try_into().ok()?,
                (start + values.byte_offset()).try_into().ok()?,
            ));
        }
        if rest.starts_with('}') {
            return span;
        }
        rest = trim(rest.strip_prefix(',')?);
    }
}

fn package_parts(specifier: &str) -> Option<(&str, &str)> {
    fn segment(value: &str) -> bool {
        !value.is_empty()
            && !value.starts_with('.')
            && value
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_' | b'.'))
    }
    let (first, rest) = specifier.split_once('/')?;
    let (package, subpath) = if let Some(scope) = first.strip_prefix('@') {
        let (name, subpath) = rest.split_once('/')?;
        if !segment(scope) || !segment(name) {
            return None;
        }
        (&specifier[..first.len() + 1 + name.len()], subpath)
    } else {
        if !segment(first) {
            return None;
        }
        (first, rest)
    };
    (subpath.len() <= 512 && subpath.split('/').all(segment)).then_some((package, subpath))
}

pub(crate) fn supported_package_subpath(specifier: &str) -> bool {
    package_parts(specifier).is_some()
}

fn read_manifest(root: &Path, path: &Path) -> Option<(String, Value)> {
    let metadata = root.join(path).symlink_metadata().ok()?;
    if !metadata.is_file() || metadata.len() > MAX_MANIFEST as u64 {
        return None;
    }
    let source = search::read_source(root, path)?;
    if source.len() > MAX_MANIFEST {
        return None;
    }
    let value = serde_json::from_str(&source).ok()?;
    Some((source, value))
}

fn real_directory(path: &Path) -> Result<bool, ()> {
    match path.symlink_metadata() {
        Ok(metadata) if metadata.is_dir() => Ok(true),
        Ok(_) => Err(()),
        Err(error) if error.kind() == ErrorKind::NotFound => Ok(false),
        Err(_) => Err(()),
    }
}

// Inspect the closest package scope independently of module lookup. Node can
// choose a package's own export even if a node_modules entry is closer.
fn package_scope(root: &Path, directory: &Path) -> Result<Option<PathBuf>, ()> {
    for parent in directory.ancestors().take(MAX_ANCESTORS) {
        let manifest = parent.join("package.json");
        match root.join(&manifest).symlink_metadata() {
            Ok(metadata) if metadata.is_file() => return Ok(Some(manifest)),
            Ok(_) => return Err(()),
            Err(error) if error.kind() == ErrorKind::NotFound => {}
            Err(_) => return Err(()),
        }
        if parent.as_os_str().is_empty() {
            return Ok(None);
        }
    }
    Err(())
}

fn installed_link(root: &Path, directory: &Path, name: &str) -> Result<Option<PathBuf>, ()> {
    for parent in directory.ancestors().take(MAX_ANCESTORS) {
        let modules = root.join(parent).join("node_modules");
        if !real_directory(&modules)? {
            continue;
        }
        if let Some((scope, _)) = name.split_once('/')
            && !real_directory(&modules.join(scope))?
        {
            continue;
        }
        let link = modules.join(name);
        match link.symlink_metadata() {
            Ok(metadata) if metadata.is_symlink() => {
                return link.canonicalize().map(Some).map_err(|_| ());
            }
            Ok(_) => return Err(()),
            Err(error) if error.kind() == ErrorKind::NotFound => {}
            Err(_) => return Err(()),
        }
    }
    if directory.ancestors().count() > MAX_ANCESTORS {
        return Err(());
    }
    Ok(None)
}

fn workspace_patterns(value: &Value) -> Option<GlobSet> {
    let members = value.get("workspaces")?.as_array()?;
    if members.len() > MAX_WORKSPACE_MEMBERS {
        return None;
    }
    let mut patterns = GlobSetBuilder::new();
    for member in members {
        let pattern = member.as_str()?;
        if pattern.is_empty()
            || pattern.len() > 512
            || pattern.starts_with(['/', '!'])
            || pattern.contains('\\')
            || pattern.split('/').any(|part| part == "..")
        {
            return None;
        }
        patterns.add(
            GlobBuilder::new(pattern.trim_start_matches("./"))
                .literal_separator(true)
                .build()
                .ok()?,
        );
    }
    patterns.build().ok()
}

// Enumerate only literal members and a single trailing /*. An unsupported
// pattern could hide another member with the same name, so abandon the proof.
fn source_member(root: &Path, workspace: &Value, name: &str) -> Option<PathBuf> {
    let mut members = std::collections::BTreeSet::new();
    let mut remaining = MAX_WORKSPACE_MEMBERS;
    for pattern in workspace.get("workspaces")?.as_array()? {
        let pattern = pattern.as_str()?;
        let pattern = pattern.strip_prefix("./").unwrap_or(pattern);
        let prefix = pattern.strip_suffix("/*");
        let directory = prefix.unwrap_or(pattern);
        if directory.split('/').any(|part| {
            part.is_empty()
                || part.starts_with('.')
                || part == "node_modules"
                || part.contains(['*', '?', '[', ']', '{', '}'])
        }) {
            return None;
        }
        let base = root.join(directory);
        if base.canonicalize().ok()? != base || !real_directory(&base).ok()? {
            return None;
        }
        if prefix.is_some() {
            for entry in base.read_dir().ok()? {
                remaining = remaining.checked_sub(1)?;
                let entry = entry.ok()?;
                let kind = entry.file_type().ok()?;
                if kind.is_symlink() {
                    return None;
                }
                if kind.is_dir() {
                    if entry.file_name() == "node_modules" {
                        return None;
                    }
                    members.insert(Path::new(directory).join(entry.file_name()));
                }
            }
        } else {
            members.insert(PathBuf::from(directory));
        }
    }
    let mut found = None;
    for member in members {
        let manifest = member.join("package.json");
        if root
            .join(&manifest)
            .symlink_metadata()
            .is_err_and(|e| e.kind() == ErrorKind::NotFound)
        {
            continue;
        }
        let (_, value) = read_manifest(root, &manifest)?;
        if value.get("name").and_then(Value::as_str) == Some(name) {
            if found.is_some() {
                return None;
            }
            found = Some(member);
        }
    }
    found
}

fn config_allows_export(root: &Path, importer: &Path, specifier: &str) -> bool {
    // Without a tsconfig, the declared workspace can still establish a source binding.
    let mut has_config = false;
    let allowed = super::config_allows_resolution(importer, Some(specifier), |path| {
        match root.join(path).symlink_metadata() {
            Err(error) if error.kind() == ErrorKind::NotFound => Ok(None),
            metadata => {
                has_config = true;
                metadata.map_err(|_| ())?;
                search::read_source(root, path).map(Some).ok_or(())
            }
        }
    });
    !has_config || allowed
}

pub(crate) fn package_target(
    root: &Path,
    importer: &Path,
    specifier: &str,
) -> Option<PackageTarget> {
    let (name, subpath) = package_parts(specifier)?;
    let parent = importer.parent()?;
    let scope = package_scope(root, parent).ok()??;
    let (_, owner) = read_manifest(root, &scope)?;
    if owner.get("name").and_then(Value::as_str) == Some(name) {
        return None;
    }
    let installed = installed_link(root, parent, name).ok()?;
    let (_, root_manifest) = read_manifest(root, Path::new("package.json"))?;
    let patterns = workspace_patterns(&root_manifest)?;
    let dependency = owner
        .get("dependencies")
        .and_then(|deps| deps.get(name))
        .and_then(Value::as_str);
    let owner_dir = scope.parent()?;
    let declared = (owner_dir.as_os_str().is_empty() || patterns.is_match(owner_dir))
        && matches!(dependency, Some("*" | "workspace:*"))
        && owner.get("optionalDependencies").is_none_or(|deps| {
            deps.as_object()
                .is_some_and(|deps| !deps.contains_key(name))
        });
    let package = match &installed {
        Some(dir) => dir.strip_prefix(root).ok()?.to_owned(),
        None if declared => source_member(root, &root_manifest, name)?,
        None => return None,
    };
    if package.as_os_str().is_empty() || !patterns.is_match(&package) {
        return None;
    }
    let manifest = package.join("package.json");
    let (manifest_source, value) = read_manifest(root, &manifest)?;
    if value.get("name").and_then(Value::as_str) != Some(name) {
        return None;
    }
    let target = export_target(&value, subpath)?;
    let path = package.join(&target);
    let joined = root.join(&path);
    if joined.canonicalize().ok()? != joined || !joined.symlink_metadata().ok()?.is_file() {
        return None;
    }
    match path.extension().and_then(|ext| ext.to_str()) {
        Some("ts" | "tsx")
            if declared
                && config_allows_export(root, importer, specifier)
                && !target.ends_with(".d.ts")
                && (installed.is_none()
                    || source_member(root, &root_manifest, name)? == package)
                && package_scope(root, path.parent()?).ok()?.as_deref()
                    == Some(manifest.as_path()) => {}
        Some("mjs") if installed.is_some() => {}
        Some("js")
            if installed.is_some()
                && value.get("type").and_then(Value::as_str) == Some("module")
                && package_scope(root, path.parent()?).ok()?.as_deref()
                    == Some(manifest.as_path()) => {}
        _ => return None,
    }
    let export_span = ByteSpan::new(0, manifest_source.trim_end().len().try_into().ok()?);
    Some(PackageTarget {
        path,
        manifest,
        manifest_source,
        export_span,
        installed: installed.is_some(),
        importer: importer.to_owned(),
        specifier: specifier.to_owned(),
    })
}

fn export_target(value: &Value, subpath: &str) -> Option<String> {
    let exports = value.get("exports")?.as_object()?;
    if exports
        .keys()
        .any(|key| key.contains('*') || !key.starts_with('.'))
    {
        return None;
    }
    let target = exports
        .get(&format!("./{subpath}"))?
        .as_str()?
        .strip_prefix("./")?;
    (!target.is_empty()
        && !target.contains(['\\', '%'])
        && !target
            .split('/')
            .any(|part| part.is_empty() || part.starts_with('.') || part == "node_modules")
        && Path::new(target)
            .components()
            .all(|part| matches!(part, Component::Normal(_))))
    .then(|| target.to_owned())
}

fn historical_package_scope(
    root: &Path,
    revision: &str,
    directory: &Path,
) -> Option<Option<(PathBuf, Value)>> {
    for parent in directory.ancestors().take(MAX_ANCESTORS) {
        let manifest = parent.join("package.json");
        if let Some(source) =
            committed_source::read_at_bounded(root, revision, &manifest, MAX_MANIFEST).ok()?
        {
            return Some(Some((manifest, serde_json::from_str(&source).ok()?)));
        }
        if parent.as_os_str().is_empty() {
            return Some(None);
        }
    }
    None
}

fn unique_historical_member(
    root: &Path,
    revision: &str,
    package_manifest: &Path,
    importer_directory: &Path,
    name: &str,
    patterns: &GlobSet,
) -> Option<bool> {
    let tracked = committed_source::paths_at(root, revision)?;
    let checkout_links: Vec<_> = importer_directory
        .ancestors()
        .take(MAX_ANCESTORS)
        .map(|parent| parent.join("node_modules").join(name))
        .collect();
    let mut other_members = 0;
    for raw in tracked.split_terminator('\0') {
        let path = Path::new(raw);
        if checkout_links
            .iter()
            .any(|link| path.starts_with(link) || link.starts_with(path))
        {
            return Some(false);
        }
        if path == package_manifest
            || path.file_name()? != "package.json"
            || !patterns.is_match(path.parent()?)
        {
            continue;
        }
        other_members += 1;
        if other_members >= MAX_WORKSPACE_MEMBERS {
            return None;
        }
        let source =
            committed_source::read_at_bounded(root, revision, path, MAX_MANIFEST).ok()??;
        let member: Value = serde_json::from_str(&source).ok()?;
        if member.get("name").and_then(Value::as_str) == Some(name) {
            return Some(false);
        }
    }
    Some(true)
}

pub(crate) fn historical_package_target(
    root: &Path,
    revision: &str,
    importer: &Path,
    specifier: &str,
    current: &PackageTarget,
) -> Option<PackageTarget> {
    let (name, subpath) = package_parts(specifier)?;
    if !current.installed || !current.matches(importer, specifier) {
        return None;
    }
    let importer_directory = importer.parent()?;
    if let Some((_, owner)) = historical_package_scope(root, revision, importer_directory)?
        && owner.get("name").and_then(Value::as_str) == Some(name)
    {
        return None;
    }
    let package = current.manifest.parent()?;
    let root_source =
        committed_source::read_at_bounded(root, revision, Path::new("package.json"), MAX_MANIFEST)
            .ok()??;
    let root_value: Value = serde_json::from_str(&root_source).ok()?;
    let patterns = workspace_patterns(&root_value)?;
    if !patterns.is_match(package)
        || !unique_historical_member(
            root,
            revision,
            &current.manifest,
            importer_directory,
            name,
            &patterns,
        )?
    {
        return None;
    }
    let manifest_source =
        committed_source::read_at_bounded(root, revision, &current.manifest, MAX_MANIFEST)
            .ok()??;
    let value: Value = serde_json::from_str(&manifest_source).ok()?;
    if value.get("name").and_then(Value::as_str) != Some(name) {
        return None;
    }
    let path = package.join(export_target(&value, subpath)?);
    match path.extension().and_then(|ext| ext.to_str()) {
        Some("mjs") => {}
        Some("js")
            if value.get("type").and_then(Value::as_str) == Some("module")
                && historical_package_scope(root, revision, path.parent()?)?
                    .is_some_and(|(scope, _)| scope == current.manifest) => {}
        _ => return None,
    }
    let export_span = ByteSpan::new(0, manifest_source.trim_end().len().try_into().ok()?);
    Some(PackageTarget {
        path,
        installed: true,
        manifest: current.manifest.clone(),
        manifest_source,
        export_span,
        importer: importer.to_owned(),
        specifier: specifier.to_owned(),
    })
}

#[cfg(test)]
mod repeated_evidence_tests {
    use super::*;

    #[test]
    fn repeated_span_selects_top_level_bytes_and_rejects_ambiguity() {
        let source = "{\r\n  \"description\": \"é\",\r\n  \"decoy\": {\"exports\": {\".\": \"./x.js\"}},\r\n  \"ex\\u0070orts\": {\".\": \"./x.js\"},\r\n  \"private\": true\r\n}";
        let span = repeated_export_span(source).unwrap();
        let expected = source.rfind("{\".\": \"./x.js\"}").unwrap();
        assert_eq!(
            span,
            ByteSpan::new(
                expected as u32,
                (expected + "{\".\": \"./x.js\"}".len()) as u32
            )
        );
        assert!(repeated_export_span(r#"{"exports":{},"ex\u0070orts":{}}"#).is_none());
    }
}
