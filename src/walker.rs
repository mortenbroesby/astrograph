use ignore::{WalkBuilder, WalkState};
use std::io;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

fn source_walk(root: &Path) -> WalkBuilder {
    let mut builder = WalkBuilder::new(root);
    builder
        .current_dir(root)
        .add_custom_ignore_filename(".rgignore");
    builder
}

/// Check a known file with the same ignore rules as discovery.
pub(crate) fn eligible_path(root: &Path, path: &Path) -> bool {
    let target = root.join(path);
    let branch = target.clone();
    source_walk(root)
        .filter_entry(move |entry| branch.starts_with(entry.path()))
        .build()
        .filter_map(Result::ok)
        .any(|entry| entry.path() == target && entry.file_type().is_some_and(|kind| kind.is_file()))
}

/// Bounded, deterministic subtree discovery with the checkout's ignore rules.
/// The bound includes directory and error entries, not just eligible files.
pub(crate) fn outline_paths(root: &Path, path: &Path) -> Option<(Vec<PathBuf>, bool)> {
    const MAX_ENTRIES: usize = 4096;
    let target = root.join(path);
    let branch = target.clone();
    let mut builder = source_walk(root);
    builder.filter_entry(move |entry| {
        branch.starts_with(entry.path()) || entry.path().starts_with(&branch)
    });
    let mut found = false;
    let mut partial = false;
    let mut paths = Vec::new();
    for (visited, entry) in builder.build().take(MAX_ENTRIES).enumerate() {
        // A capped traversal has no stable first page in filesystem iteration
        // order. Withhold the subset and report that the scope was too broad.
        if visited + 1 == MAX_ENTRIES {
            return found.then_some((Vec::new(), true));
        }
        let entry = match entry {
            Ok(entry) => entry,
            Err(_) => {
                partial = true;
                continue;
            }
        };
        if entry.path() == target && entry.file_type().is_some_and(|kind| kind.is_dir()) {
            found = true;
        }
        if entry.path().starts_with(&target) && entry.file_type().is_some_and(|kind| kind.is_file())
        {
            paths.push(entry.path().strip_prefix(root).ok()?.to_owned());
        }
    }
    // Sort only the bounded set, after traversal.
    paths.sort_by(|a, b| a.as_os_str().cmp(b.as_os_str()));
    found.then_some((paths, partial))
}

/// Enumerate regular files under a canonical checkout, honoring ripgrep's ignore files.
pub(crate) fn discover(root: &Path) -> io::Result<Vec<PathBuf>> {
    let mut builder = source_walk(root);
    builder.threads(4);
    let result = Mutex::new(Ok(Vec::new()));
    builder.build_parallel().run(|| {
        Box::new(|entry| {
            let path = match entry {
                Ok(file) if file.file_type().is_some_and(|kind| kind.is_file()) => file
                    .path()
                    .strip_prefix(root)
                    .map(Path::to_owned)
                    .map_err(io::Error::other),
                Ok(_) => return WalkState::Continue,
                Err(error) => Err(io::Error::other(error)),
            };
            let mut result = result.lock().expect("walker worker panicked");
            match (path, result.as_mut()) {
                (Ok(path), Ok(paths)) => {
                    paths.push(path);
                    WalkState::Continue
                }
                (Err(error), Ok(_)) => {
                    *result = Err(error);
                    WalkState::Quit
                }
                (_, Err(_)) => WalkState::Quit,
            }
        })
    });
    result.into_inner().expect("walker worker panicked")
}

pub(crate) fn discover_bounded(
    root: &Path,
    max_entries: usize,
) -> io::Result<(Vec<PathBuf>, bool)> {
    let mut paths = Vec::new();
    let mut partial = false;
    for (visited, entry) in source_walk(root).build().take(max_entries).enumerate() {
        if visited + 1 == max_entries {
            partial = true;
            break;
        }
        let entry = match entry {
            Ok(entry) => entry,
            Err(_) => {
                partial = true;
                continue;
            }
        };
        if entry.file_type().is_some_and(|kind| kind.is_file()) {
            paths.push(
                entry
                    .path()
                    .strip_prefix(root)
                    .map(Path::to_owned)
                    .map_err(io::Error::other)?,
            );
        }
    }
    paths.sort_unstable();
    Ok((paths, partial))
}

#[cfg(test)]
mod tests {
    use super::discover;
    use std::{fs, io, path::PathBuf};

    #[test]
    fn applies_per_directory_ignore_rules() -> io::Result<()> {
        let root = std::env::temp_dir().join(format!("astrograph-walker-{}", std::process::id()));
        fs::create_dir(&root)?;
        let root = root.canonicalize()?;
        fs::create_dir(root.join(".git"))?;
        fs::create_dir(root.join("app"))?;
        fs::write(root.join(".gitignore"), "*.tmp\n")?;
        fs::write(root.join("app/.ignore"), "internal.ts\n")?;
        fs::write(root.join(".rgignore"), "legacy.ts\n")?;
        for file in [
            "old.tmp",
            ".hidden.ts",
            "app/internal.ts",
            "legacy.ts",
            "app/view.tsx",
        ] {
            fs::write(root.join(file), "")?;
        }
        let found = discover(&root)?;
        fs::remove_dir_all(&root)?;
        assert_eq!(found, [PathBuf::from("app/view.tsx")]);
        assert!(discover(&root).is_err());
        Ok(())
    }
}
