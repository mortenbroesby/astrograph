use std::path::Path;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Grammar {
    Js,
    Jsx,
    Ts,
    Tsx,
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

    pub(crate) fn key_bytes(self) -> [u8; 3] {
        // Keep the existing declaration cache encoding explicit and stable.
        [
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
    use oxc_span::SourceType;
    use std::path::Path;

    #[test]
    fn path_dialects_preserve_existing_parser_modes_and_cache_bytes() {
        let stems = [
            "module",
            "module.d",
            "module.D",
            "module.d.css",
            "module.D.CSS",
            "module.d.css.asset",
            "a..d",
            "a.d.",
            "a.d.d",
            "a.d.x",
            "d",
            "D",
            "d.css",
            "résumé",
            "梨.d",
            "🎛.D.css",
            ".hidden",
            ".d",
            "",
            ".",
        ];
        let suffixes = [
            "js", "mjs", "cjs", "jsx", "ts", "mts", "cts", "tsx", "JS", "mJs", "CJS", "JSX", "TS",
            "MTS", "CTS", "tSx", "py", "PY", "", "md",
        ];
        let compare = |path: &Path| {
            let old = path
                .file_name()
                .and_then(|name| name.to_str())
                .and_then(|name| SourceType::from_path(name.to_ascii_lowercase()).ok());
            let new = Dialect::from_path(path);
            assert_eq!(old.is_some(), new.is_some(), "{path:?}");
            if let (Some(old), Some(new)) = (old, new) {
                assert_eq!(old.is_typescript(), new.is_typescript(), "{path:?}");
                assert_eq!(
                    new.key_bytes(),
                    [
                        old.module_kind() as u8,
                        u8::from(old.is_jsx()),
                        u8::from(old.is_typescript_definition())
                    ],
                    "{path:?}"
                );
            }
        };
        for stem in stems {
            for suffix in suffixes {
                for directory in ["", "nested.d/"] {
                    compare(Path::new(&format!("{directory}{stem}.{suffix}")));
                }
            }
        }
        for path in [
            "",
            ".",
            "..",
            "/",
            "nested/",
            "index",
            "index.ts/",
            "index.ts/.",
            "index.ts/..",
        ] {
            compare(Path::new(path));
        }
        #[cfg(unix)]
        {
            use std::{ffi::OsStr, os::unix::ffi::OsStrExt};
            compare(Path::new(OsStr::from_bytes(b"bad\xff.ts")));
        }
    }
}
