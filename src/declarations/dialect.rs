use std::path::Path;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
enum Grammar {
    Js = 1,
    Jsx = 2,
    Ts = 3,
    Tsx = 4,
    Csharp = 5,
    Python = 6,
    Zig = 7,
    Rust = 8,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
enum Mode {
    Esm = 1,
    Infer = 2,
    CommonJs = 3,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) struct Dialect {
    grammar: Grammar,
    mode: Mode,
    definition: bool,
}

impl Dialect {
    pub(crate) fn from_path(path: &Path) -> Option<Self> {
        let basename = path.file_name()?.to_str()?.to_ascii_lowercase();
        Self::from_basename(&basename)
    }

    pub(crate) fn from_lexical_path(path: &Path) -> Option<Self> {
        Self::from_basename(path.file_name()?.to_str()?)
    }

    pub(super) fn from_declaration_path(path: &Path) -> Option<Self> {
        super::catalogue::select(path)
    }

    pub(super) const fn python() -> Self {
        Self {
            grammar: Grammar::Python,
            mode: Mode::Infer,
            definition: false,
        }
    }

    pub(super) const fn zig() -> Self {
        Self {
            grammar: Grammar::Zig,
            mode: Mode::Infer,
            definition: false,
        }
    }

    pub(super) const fn rust() -> Self {
        Self {
            grammar: Grammar::Rust,
            mode: Mode::Infer,
            definition: false,
        }
    }

    pub(crate) fn is_rust(self) -> bool {
        self.grammar == Grammar::Rust
    }

    pub(super) const fn csharp() -> Self {
        Self {
            grammar: Grammar::Csharp,
            mode: Mode::Infer,
            definition: false,
        }
    }

    pub(crate) fn is_python(self) -> bool {
        self.grammar == Grammar::Python
    }
    pub(crate) fn is_zig(self) -> bool {
        self.grammar == Grammar::Zig
    }
    pub(crate) fn is_javascript(self) -> bool {
        matches!(
            self.grammar,
            Grammar::Js | Grammar::Jsx | Grammar::Ts | Grammar::Tsx
        )
    }

    fn from_basename(basename: &str) -> Option<Self> {
        let path = Path::new(basename);
        let suffix = path.extension()?.to_str()?;
        let stem = path.file_stem()?.to_str()?;
        let (grammar, mode, definition) = match suffix {
            "js" => (Grammar::Js, Mode::Infer, false),
            "jsx" => (Grammar::Jsx, Mode::Infer, false),
            "mjs" => (Grammar::Js, Mode::Esm, false),
            "cjs" => (Grammar::Js, Mode::CommonJs, false),
            // Include declarations for arbitrary extensions, such as x.d.css.ts.
            "ts" => (
                Grammar::Ts,
                Mode::Infer,
                stem.rsplit('.').take(2).any(|component| component == "d"),
            ),
            "tsx" => (Grammar::Tsx, Mode::Infer, false),
            "mts" => (Grammar::Ts, Mode::Esm, stem.ends_with(".d")),
            "cts" => (Grammar::Ts, Mode::CommonJs, stem.ends_with(".d")),
            _ => return None,
        };
        Some(Self {
            grammar,
            mode,
            definition,
        })
    }

    pub(crate) fn is_typescript(self) -> bool {
        matches!(self.grammar, Grammar::Ts | Grammar::Tsx)
    }

    pub(crate) fn is_csharp(self) -> bool {
        self.grammar == Grammar::Csharp
    }

    pub(crate) fn is_typescript_definition(self) -> bool {
        self.definition
    }

    pub(crate) fn is_jsx(self) -> bool {
        matches!(self.grammar, Grammar::Jsx | Grammar::Tsx)
    }

    pub(crate) fn is_commonjs(self) -> bool {
        self.mode == Mode::CommonJs
    }

    pub(crate) fn is_module(self) -> bool {
        self.mode == Mode::Esm
    }

    pub(crate) fn is_unambiguous(self) -> bool {
        self.mode == Mode::Infer
    }

    pub(crate) fn key_bytes(self) -> [u8; 4] {
        // Grammar identity matters: identical bytes can have different
        // declaration coverage under JavaScript and TypeScript.
        [
            self.grammar as u8,
            self.mode as u8,
            u8::from(self.is_jsx()),
            u8::from(self.is_typescript_definition()),
        ]
    }

    #[cfg(test)]
    pub(crate) const fn ts() -> Self {
        Self {
            grammar: Grammar::Ts,
            mode: Mode::Esm,
            definition: false,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::Dialect;
    use std::path::Path;

    #[test]
    fn csharp_dialect_is_available_only_for_declarations() {
        for name in ["CatalogApi.cs", "catalog.CS"] {
            let path = Path::new(name);
            let dialect = Dialect::from_declaration_path(path).unwrap();
            assert!(dialect.is_csharp());
            assert_eq!(dialect.key_bytes(), [5, 2, 0, 0]);
            assert!(Dialect::from_path(path).is_none());
            assert!(Dialect::from_lexical_path(path).is_none());
        }
        for name in ["module.js", "route.ts", "panel.tsx", "defs.d.mts"] {
            let path = Path::new(name);
            assert_eq!(
                Dialect::from_declaration_path(path),
                Dialect::from_path(path)
            );
        }
    }

    #[test]
    fn path_dialects_preserve_frozen_modes_and_cache_bytes() {
        let stems = [
            ("module", false, false),
            ("module.d", true, true),
            ("module.D", true, true),
            ("module.d.css", true, false),
            ("module.D.CSS", true, false),
            ("module.d.css.asset", false, false),
            ("a..d", true, true),
            ("a.d.", true, false),
            ("a.d.d", true, true),
            ("a.d.x", true, false),
            ("d", true, false),
            ("D", true, false),
            ("d.css", true, false),
            ("résumé", false, false),
            ("梨.d", true, true),
            ("🎛.D.css", true, false),
            (".hidden", false, false),
            (".d", true, true),
            ("", false, false),
            (".", false, false),
        ];
        let suffixes = [
            ("js", Some((false, [1, 2, 0, 0]))),
            ("mjs", Some((false, [1, 1, 0, 0]))),
            ("cjs", Some((false, [1, 3, 0, 0]))),
            ("jsx", Some((false, [2, 2, 1, 0]))),
            ("ts", Some((true, [3, 2, 0, 0]))),
            ("mts", Some((true, [3, 1, 0, 0]))),
            ("cts", Some((true, [3, 3, 0, 0]))),
            ("tsx", Some((true, [4, 2, 1, 0]))),
            ("JS", Some((false, [1, 2, 0, 0]))),
            ("mJs", Some((false, [1, 1, 0, 0]))),
            ("CJS", Some((false, [1, 3, 0, 0]))),
            ("JSX", Some((false, [2, 2, 1, 0]))),
            ("MTS", Some((true, [3, 1, 0, 0]))),
            ("CTS", Some((true, [3, 3, 0, 0]))),
            ("tSx", Some((true, [4, 2, 1, 0]))),
            ("py", None),
            ("PY", None),
            ("", None),
            ("md", None),
        ];
        let compare = |path: &Path, expected| {
            let actual =
                Dialect::from_path(path).map(|syntax| (syntax.is_typescript(), syntax.key_bytes()));
            assert_eq!(actual, expected, "{path:?}");
        };
        for (stem, ts_definition, explicit_definition) in stems {
            for (suffix, baseline) in suffixes {
                let expected = baseline
                    .filter(|_| !stem.is_empty())
                    .map(|(typed, mut bytes)| {
                        bytes[3] = match suffix.to_ascii_lowercase().as_str() {
                            "ts" => u8::from(ts_definition),
                            "mts" | "cts" => u8::from(explicit_definition),
                            _ => 0,
                        };
                        (typed, bytes)
                    });
                for directory in ["", "nested.d/"] {
                    compare(Path::new(&format!("{directory}{stem}.{suffix}")), expected);
                }
            }
        }
        for (name, expected) in [
            ("", None),
            (".", None),
            ("..", None),
            ("/", None),
            ("nested/", None),
            ("index", None),
            ("index.ts/", Some((true, [3, 2, 0, 0]))),
            ("index.ts/.", Some((true, [3, 2, 0, 0]))),
            ("index.ts/..", None),
        ] {
            compare(Path::new(name), expected);
        }
        #[cfg(unix)]
        {
            use std::{ffi::OsStr, os::unix::ffi::OsStrExt};
            compare(Path::new(OsStr::from_bytes(b"bad\xff.ts")), None);
        }
    }
}
