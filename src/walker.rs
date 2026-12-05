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
