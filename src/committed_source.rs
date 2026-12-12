//! Read one bounded, regular source blob from the active checkout's pinned HEAD.

use ignore::gitignore::{Gitignore, GitignoreBuilder};
use std::{
    io::Read,
    path::{Component, Path, PathBuf},
    process::{Command, Stdio},
};

const MAX_SOURCE: usize = 512 * 1024;

fn git_command(root: &Path) -> Command {
    let mut command = Command::new("git");
    command
        .arg("-C")
        .arg(root)
        .args(["-c", "core.fsmonitor=false"])
        .env_remove("GIT_DIR")
        .env_remove("GIT_COMMON_DIR")
        .env_remove("GIT_WORK_TREE")
        .env_remove("GIT_INDEX_FILE")
        .env_remove("GIT_OBJECT_DIRECTORY")
        .env_remove("GIT_ALTERNATE_OBJECT_DIRECTORIES")
        .env("GIT_OPTIONAL_LOCKS", "0")
        .env("GIT_NO_REPLACE_OBJECTS", "1")
        .env("GIT_NO_LAZY_FETCH", "1");
    command
}

fn git(root: &Path, args: &[&str]) -> Result<Vec<u8>, String> {
    let output = git_command(root)
        .args(args)
        .output()
        .map_err(|error| format!("git: {error}"))?;
    if output.status.success() {
        Ok(output.stdout)
    } else {
        Err("committed source is unavailable".into())
    }
}

pub(crate) fn paths_at(root: &Path, revision: &str) -> Option<String> {
    git_paths(
        root,
        &[
            "ls-tree",
            "-r",
            "--full-tree",
            "--name-only",
            "-z",
            revision,
        ],
    )
}

pub(crate) fn git_paths(root: &Path, args: &[&str]) -> Option<String> {
    const MAX_PATH_BYTES: u64 = 1024 * 1024;
    let mut child = git_command(root)
        .args(args)
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .ok()?;
    let mut bytes = Vec::new();
    let result = child
        .stdout
        .take()
        .expect("piped git stdout")
        .take(MAX_PATH_BYTES + 1)
        .read_to_end(&mut bytes);
    if result.is_err() || bytes.len() as u64 > MAX_PATH_BYTES {
        let _ = child.kill();
        let _ = child.wait();
        return None;
    }
    child.wait().ok()?.success().then_some(())?;
    String::from_utf8(bytes).ok()
}

pub(crate) fn revision(root: &Path) -> Result<String, String> {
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
    let revision = revision(root)?;
    let source = read_at(root, &revision, path)?
        .ok_or("committed source is missing or is not a regular file")?;
    Ok((revision, source))
}

pub(crate) fn read_at(root: &Path, revision: &str, path: &Path) -> Result<Option<String>, String> {
    read_at_bounded(root, revision, path, MAX_SOURCE)
}

pub(crate) fn read_at_bounded(
    root: &Path,
    revision: &str,
    path: &Path,
    limit: usize,
) -> Result<Option<String>, String> {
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
    if length > limit {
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

// The historical side uses only repository-owned ignore files from the
// pinned commit. Check the directory prefixes as traversal would, since a
// whitelist below an excluded directory cannot make that directory visible.
pub(crate) fn eligible_at(root: &Path, revision: &str, path: &Path) -> bool {
    fn check(root: &Path, revision: &str, path: &Path) -> Result<bool, String> {
        const IGNORE_FILES: [&str; 3] = [".rgignore", ".ignore", ".gitignore"];
        let components: Vec<_> = path.components().collect();
        if components.is_empty() || components.len() > 32 {
            return Ok(false);
        }
        let mut rules: [Vec<(PathBuf, Gitignore)>; 3] = Default::default();
        let mut current = PathBuf::new();
        let mut ignore_bytes_left = 2 * 1024 * 1024;
        for (index, component) in components.iter().enumerate() {
            let Component::Normal(name) = component else {
                return Ok(false);
            };
            if name.to_str().is_none_or(|name| name.starts_with('.')) {
                return Ok(false);
            }
            for (file, group) in IGNORE_FILES.iter().zip(&mut rules) {
                let rule_path = current.join(file);
                let Some(source) = read_at(root, revision, &rule_path)? else {
                    continue;
                };
                let Some(remaining) = usize::checked_sub(ignore_bytes_left, source.len()) else {
                    return Ok(false);
                };
                ignore_bytes_left = remaining;
                let mut builder = GitignoreBuilder::new("");
                for line in source.trim_start_matches('\u{feff}').lines() {
                    builder
                        .add_line(None, line)
                        .map_err(|error| error.to_string())?;
                }
                let matcher = builder.build().map_err(|error| error.to_string())?;
                group.push((current.clone(), matcher));
            }
            current.push(name);
            let is_dir = index + 1 < components.len();
            let ignored = rules.iter().find_map(|group| {
                group.iter().rev().find_map(|(directory, matcher)| {
                    let relative = current.strip_prefix(directory).ok()?;
                    let rule = matcher.matched(relative, is_dir);
                    (!rule.is_none()).then(|| rule.is_ignore())
                })
            });
            if ignored == Some(true) {
                return Ok(false);
            }
        }
        Ok(true)
    }

    check(root, revision, path).unwrap_or(false)
}
