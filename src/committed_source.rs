//! Read one bounded, regular source blob from the active checkout's pinned HEAD.

use std::{
    path::{Component, Path},
    process::Command,
};

const MAX_SOURCE: usize = 512 * 1024;

fn git(root: &Path, args: &[&str]) -> Result<Vec<u8>, String> {
    let output = Command::new("git")
        .arg("-C")
        .arg(root)
        .env_remove("GIT_DIR")
        .env_remove("GIT_COMMON_DIR")
        .env_remove("GIT_WORK_TREE")
        .env_remove("GIT_OBJECT_DIRECTORY")
        .env_remove("GIT_ALTERNATE_OBJECT_DIRECTORIES")
        .env("GIT_NO_REPLACE_OBJECTS", "1")
        .env("GIT_NO_LAZY_FETCH", "1")
        .args(args)
        .output()
        .map_err(|error| format!("git: {error}"))?;
    if output.status.success() {
        Ok(output.stdout)
    } else {
        Err("committed source is unavailable".into())
    }
}

fn pin(root: &Path) -> Result<String, String> {
    let top = git(root, &["rev-parse", "--show-toplevel"])?;
    if std::str::from_utf8(top.strip_suffix(b"\n").unwrap_or(&top))
        .ok()
        .map(Path::new)
        != Some(root)
    {
        return Err("root must identify the active Git checkout".into());
    }
    let revision = String::from_utf8(git(root, &["rev-parse", "--verify", "HEAD^{commit}"])?)
        .map_err(|_| "invalid committed revision")?
        .trim()
        .to_owned();
    Ok(revision)
}

pub(crate) fn read(root: &Path, path: &Path) -> Result<(String, String), String> {
    if path.as_os_str().is_empty()
        || path
            .components()
            .any(|c| !matches!(c, Component::Normal(_)))
    {
        return Err("path must be checkout-relative".into());
    }
    let revision = pin(root)?;
    let source = read_at(root, &revision, path)?
        .ok_or("committed source is missing or is not a regular file")?;
    Ok((revision, source))
}

pub(crate) fn read_at(root: &Path, revision: &str, path: &Path) -> Result<Option<String>, String> {
    if path.as_os_str().is_empty()
        || path.to_str().is_none()
        || path
            .components()
            .any(|c| !matches!(c, Component::Normal(_)))
    {
        return Err("path must be checkout-relative".into());
    }
    let literal = format!(":(literal){}", path.display());
    let info = git(
        root,
        &["ls-tree", "--full-tree", "-z", revision, "--", &literal],
    )?;
    if info.is_empty() {
        return Ok(None);
    }
    let header = info.split(|byte| *byte == b'\t').next().unwrap_or_default();
    let mut fields = std::str::from_utf8(header)
        .map_err(|_| "invalid committed source")?
        .split_whitespace();
    if !matches!(fields.next(), Some("100644" | "100755")) || fields.next() != Some("blob") {
        return Err("committed source is missing or is not a regular file".into());
    }
    let object = fields.next().ok_or("invalid committed file object")?;
    let length = String::from_utf8(git(root, &["cat-file", "-s", object])?)
        .map_err(|_| "invalid committed file size")?
        .trim()
        .parse::<usize>()
        .map_err(|_| "invalid committed file size")?;
    if length > MAX_SOURCE {
        return Err("committed source exceeds the source bound".into());
    }
    let bytes = git(root, &["cat-file", "blob", object])?;
    if bytes.len() != length || bytes.contains(&0) {
        return Err("committed source is invalid".into());
    }
    String::from_utf8(bytes)
        .map(Some)
        .map_err(|_| "committed source is not UTF-8".into())
}
