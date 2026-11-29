use ignore::WalkBuilder;
use std::io;
use std::path::{Path, PathBuf};

/// Enumerate regular files under a canonical checkout, honoring ripgrep's ignore files.
pub(crate) fn discover(root: &Path) -> io::Result<Vec<PathBuf>> {
    let mut builder = WalkBuilder::new(root);
    builder
        .current_dir(root)
        .add_custom_ignore_filename(".rgignore");
    let mut paths = Vec::new();
    for entry in builder.build() {
        let entry = entry.map_err(io::Error::other)?;
        if entry.file_type().is_some_and(|kind| kind.is_file()) {
            let relative = entry.path().strip_prefix(root).map_err(io::Error::other)?;
            paths.push(relative.to_owned());
        }
    }
    Ok(paths)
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
