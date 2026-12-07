//! Verified literal exports of installed packages belonging to this checkout.

use crate::{search, source_range::ByteSpan};
use serde_json::Value;
use std::{
    io::ErrorKind,
    path::{Component, Path, PathBuf},
};

const MAX_MANIFEST: usize = 16 * 1024;
const MAX_ANCESTORS: usize = 32;

#[derive(Clone, PartialEq, Eq)]
pub(crate) struct PackageTarget {
    pub path: PathBuf,
    pub manifest: PathBuf,
    pub manifest_source: String,
    pub export_span: ByteSpan,
    importer: PathBuf,
    specifier: String,
}

impl PackageTarget {
    pub(crate) fn still_current(&self, root: &Path) -> bool {
        package_target(root, &self.importer, &self.specifier).as_ref() == Some(self)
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

fn installed_link(root: &Path, directory: &Path, name: &str) -> Option<PathBuf> {
    for parent in directory.ancestors().take(MAX_ANCESTORS) {
        let modules = root.join(parent).join("node_modules");
        if !real_directory(&modules).ok()? {
            continue;
        }
        if let Some((scope, _)) = name.split_once('/')
            && !real_directory(&modules.join(scope)).ok()?
        {
            continue;
        }
        let link = modules.join(name);
        match link.symlink_metadata() {
            Ok(metadata) if metadata.is_symlink() => return link.canonicalize().ok(),
            Ok(_) => return None,
            Err(error) if error.kind() == ErrorKind::NotFound => {}
            Err(_) => return None,
        }
    }
    None
}

fn workspace_member(root: &Path, package: &Path) -> Option<bool> {
    let (_, root_manifest) = read_manifest(root, Path::new("package.json"))?;
    let members = root_manifest.get("workspaces")?.as_array()?;
    if members.len() > 128 {
        return None;
    }
    let mut matched = false;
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
        let matcher = globset::GlobBuilder::new(pattern.trim_start_matches("./"))
            .literal_separator(true)
            .build()
            .ok()?
            .compile_matcher();
        matched |= matcher.is_match(package);
    }
    Some(matched)
}

pub(crate) fn package_target(
    root: &Path,
    importer: &Path,
    specifier: &str,
) -> Option<PackageTarget> {
    let (name, subpath) = package_parts(specifier)?;
    let parent = importer.parent()?;
    if let Some(scope) = package_scope(root, parent).ok()? {
        let (_, owner) = read_manifest(root, &scope)?;
        if owner.get("name").and_then(Value::as_str) == Some(name) {
            return None;
        }
    }
    let package_dir = installed_link(root, parent, name)?;
    let package = package_dir.strip_prefix(root).ok()?;
    if package.as_os_str().is_empty() || !workspace_member(root, package)? {
        return None;
    }
    let manifest = package.join("package.json");
    let (manifest_source, value) = read_manifest(root, &manifest)?;
    if value.get("name").and_then(Value::as_str) != Some(name) {
        return None;
    }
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
    if target.is_empty()
        || target.contains(['\\', '%'])
        || target
            .split('/')
            .any(|part| part.is_empty() || part.starts_with('.') || part == "node_modules")
        || !Path::new(target)
            .components()
            .all(|part| matches!(part, Component::Normal(_)))
    {
        return None;
    }
    let path = package.join(target);
    let joined = root.join(&path);
    if joined.canonicalize().ok()? != joined || !joined.symlink_metadata().ok()?.is_file() {
        return None;
    }
    match path.extension().and_then(|ext| ext.to_str()) {
        Some("mjs") => {}
        Some("js")
            if value.get("type").and_then(Value::as_str) == Some("module")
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
        importer: importer.to_owned(),
        specifier: specifier.to_owned(),
    })
}
