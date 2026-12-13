//! One declaration selection for outline, lookup, search and preparation.
//! JS compound suffixes and module modes remain owned by Dialect.
use super::Dialect;
use std::path::Path;

pub(super) fn select(path: &Path) -> Option<Dialect> {
    let extension = path.extension()?.to_str()?;
    for (suffix, dialect) in [
        ("py", Dialect::python()),
        ("cs", Dialect::csharp()),
        ("zig", Dialect::zig()),
        ("rs", Dialect::rust()),
    ] {
        if extension.eq_ignore_ascii_case(suffix) {
            return Some(dialect);
        }
    }
    Dialect::from_path(path)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn explicit_selections_keep_unsupported_languages_out() {
        assert!(select(Path::new("x.PY")).unwrap().is_python());
        assert!(select(Path::new("x.ZIG")).unwrap().is_zig());
        assert!(select(Path::new("x.RS")).unwrap().is_rust());
        for path in ["x.go", "x.pyi", "x.zig.ts.go", "x"] {
            assert!(select(Path::new(path)).is_none(), "{path}");
        }
        assert!(
            select(Path::new("x.d.css.TS"))
                .unwrap()
                .is_typescript_definition()
        );
    }
}
