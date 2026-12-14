//! Static declaration authority: path rules, operation eligibility, provider and cache inputs.
use super::{
    Dialect,
    dialect::{Grammar, Mode},
    engine::Rule,
    provider::Cause,
    registered::{self, Registration},
};
use std::{path::Path, sync::OnceLock};
use tree_sitter::Language;

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Operation {
    Declarations,
    Javascript,
    Lexical,
    ChangedSymbols,
    PreparedCsharp,
}

pub(super) enum Strategy {
    Javascript,
    Python,
    Csharp,
    Walk(&'static [Rule]),
}

#[derive(Clone, Copy)]
enum DefinitionSuffix {
    None,
    Compound,
    Explicit,
}

struct Suffix {
    extension: &'static str,
    mode: Mode,
    definition: DefinitionSuffix,
}

impl Suffix {
    const fn new(extension: &'static str, mode: Mode, definition: DefinitionSuffix) -> Self {
        Self {
            extension,
            mode,
            definition,
        }
    }
}

pub(super) struct Definition {
    pub grammar: Grammar,
    pub name: &'static str,
    suffixes: &'static [Suffix],
    operations: &'static [Operation],
    pub language: fn() -> Language,
    pub kinds: &'static [&'static str],
    pub queries: &'static [&'static str],
    pub strategy: Strategy,
    pub nodes: &'static [&'static str],
    pub fields: &'static [&'static str],
    inputs: &'static [&'static str],
    cache_digest: OnceLock<blake3::Hash>,
    pub registration: OnceLock<Result<Registration, Cause>>,
}

use DefinitionSuffix::{Compound, Explicit, None as Plain};
use Mode::{CommonJs, Esm, Infer};
use Operation::{ChangedSymbols, Declarations, Javascript, Lexical, PreparedCsharp};

pub(super) static DEFINITIONS: [Definition; 8] = [
    Definition {
        grammar: Grammar::Js,
        kinds: &["binding", "class", "function", "method"],
        name: "JavaScript",
        suffixes: &[
            Suffix::new("js", Infer, Plain),
            Suffix::new("mjs", Esm, Plain),
            Suffix::new("cjs", CommonJs, Plain),
        ],
        operations: &[Declarations, Javascript, Lexical],
        language: || tree_sitter_javascript::LANGUAGE.into(),
        queries: &[include_str!("registered/javascript.scm")],
        strategy: Strategy::Javascript,
        nodes: &[],
        fields: &[],
        inputs: &[
            include_str!("registered/javascript.rs"),
            tree_sitter_javascript::GRAMMAR_INPUT_DIGEST,
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
    Definition {
        grammar: Grammar::Jsx,
        kinds: &["binding", "class", "function", "method"],
        name: "JSX",
        suffixes: &[Suffix::new("jsx", Infer, Plain)],
        operations: &[Declarations, Javascript, Lexical],
        language: || tree_sitter_javascript::LANGUAGE.into(),
        queries: &[include_str!("registered/javascript.scm")],
        strategy: Strategy::Javascript,
        nodes: &[],
        fields: &[],
        inputs: &[
            include_str!("registered/javascript.rs"),
            tree_sitter_javascript::GRAMMAR_INPUT_DIGEST,
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
    Definition {
        grammar: Grammar::Ts,
        kinds: &[
            "binding",
            "class",
            "function",
            "method",
            "abstract_method",
            "continued_class",
            "continued_function",
            "method_signature",
            "signature",
            "type",
            "using",
        ],
        name: "TypeScript",
        suffixes: &[
            Suffix::new("ts", Infer, Compound),
            Suffix::new("mts", Esm, Explicit),
            Suffix::new("cts", CommonJs, Explicit),
        ],
        operations: &[Declarations, Javascript, Lexical, ChangedSymbols],
        language: || tree_sitter_typescript::LANGUAGE_TYPESCRIPT.into(),
        queries: &[
            include_str!("registered/javascript.scm"),
            include_str!("registered/typescript.scm"),
        ],
        strategy: Strategy::Javascript,
        nodes: &[],
        fields: &[],
        inputs: &[
            include_str!("registered/javascript.rs"),
            tree_sitter_typescript::GRAMMAR_INPUT_DIGEST,
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
    Definition {
        grammar: Grammar::Tsx,
        kinds: &[
            "binding",
            "class",
            "function",
            "method",
            "abstract_method",
            "continued_class",
            "continued_function",
            "method_signature",
            "signature",
            "type",
            "using",
        ],
        name: "TSX",
        suffixes: &[Suffix::new("tsx", Infer, Plain)],
        operations: &[Declarations, Javascript, Lexical, ChangedSymbols],
        language: || tree_sitter_typescript::LANGUAGE_TSX.into(),
        queries: &[
            include_str!("registered/javascript.scm"),
            include_str!("registered/typescript.scm"),
        ],
        strategy: Strategy::Javascript,
        nodes: &[],
        fields: &[],
        inputs: &[
            include_str!("registered/javascript.rs"),
            tree_sitter_typescript::GRAMMAR_INPUT_DIGEST,
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
    Definition {
        grammar: Grammar::Csharp,
        kinds: &["class", "method"],
        name: "C#",
        suffixes: &[Suffix::new("cs", Infer, Plain)],
        operations: &[Declarations, PreparedCsharp],
        language: || tree_sitter_c_sharp::LANGUAGE.into(),
        queries: &[include_str!("registered/csharp.scm")],
        strategy: Strategy::Csharp,
        nodes: &[],
        fields: &[],
        inputs: &[
            include_str!("registered/csharp.rs"),
            tree_sitter_c_sharp::NODE_TYPES,
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
    Definition {
        grammar: Grammar::Python,
        kinds: &["class", "function", "method"],
        name: "Python",
        suffixes: &[Suffix::new("py", Infer, Plain)],
        operations: &[Declarations, ChangedSymbols],
        language: || tree_sitter_python::LANGUAGE.into(),
        queries: &[include_str!("registered/python.scm")],
        strategy: Strategy::Python,
        nodes: &[],
        fields: &[],
        inputs: &[
            include_str!("registered/python.rs"),
            tree_sitter_python::NODE_TYPES,
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
    Definition {
        grammar: Grammar::Zig,
        kinds: &["function", "container"],
        name: "Zig",
        suffixes: &[Suffix::new("zig", Infer, Plain)],
        operations: &[Declarations],
        language: || tree_sitter_zig::LANGUAGE.into(),
        queries: &[include_str!("registered/zig.scm")],
        strategy: Strategy::Walk(registered::zig::RULES),
        nodes: &[
            "identifier",
            "expression",
            "type_expression",
            "struct_declaration",
            "union_declaration",
            "enum_declaration",
        ],
        fields: &["name"],
        inputs: &[
            include_str!("registered/zig.rs"),
            tree_sitter_zig::NODE_TYPES,
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
    Definition {
        grammar: Grammar::Rust,
        kinds: &["function", "struct", "enum"],
        name: "Rust",
        suffixes: &[Suffix::new("rs", Infer, Plain)],
        operations: &[Declarations],
        language: || tree_sitter_rust::LANGUAGE.into(),
        queries: &[include_str!("registered/rust.scm")],
        strategy: Strategy::Walk(registered::rust::RULES),
        nodes: &["generic_type", "type_identifier", "declaration_list"],
        fields: &["trait", "type", "body", "name"],
        inputs: &[
            include_str!("registered/rust.rs"),
            tree_sitter_rust::NODE_TYPES,
            "tree-sitter-rust=0.24.2;sha256=439e577dbe07423ec2582ac62c7531120dbfccfa6e5f92406f93dd271a120e45",
        ],
        cache_digest: OnceLock::new(),
        registration: OnceLock::new(),
    },
];

pub(super) fn definition(syntax: Dialect) -> &'static Definition {
    // Grammar is a closed enum with stable cache identity and one entry per key.
    &DEFINITIONS[syntax.grammar() as usize - 1]
}

pub(super) fn select_for(path: &Path, operation: Operation) -> Option<Dialect> {
    let basename = path.file_name()?.to_str()?;
    let folded;
    let basename = if operation == Lexical {
        basename
    } else {
        folded = basename.to_ascii_lowercase();
        &folded
    };
    let path = Path::new(basename);
    let extension = path.extension()?.to_str()?;
    let stem = path.file_stem()?.to_str()?;
    let mut selected = None;
    for definition in &DEFINITIONS {
        for suffix in definition.suffixes {
            if suffix.extension != extension {
                continue;
            }
            // Fail closed on ambiguous path registration, even across operations.
            if selected.is_some() {
                return None;
            }
            let is_definition = match suffix.definition {
                Plain => false,
                Compound => stem.rsplit('.').take(2).any(|component| component == "d"),
                Explicit => stem.ends_with(".d"),
            };
            selected = Some((
                definition,
                Dialect::new(definition.grammar, suffix.mode, is_definition),
            ));
        }
    }
    selected
        .filter(|(definition, _)| definition.operations.contains(&operation))
        .map(|(_, dialect)| dialect)
}

pub(super) fn select(path: &Path) -> Option<Dialect> {
    select_for(path, Declarations)
}

pub(super) fn include_cache_inputs(hash: &mut blake3::Hasher, syntax: Dialect) {
    let definition = definition(syntax);
    // Grammar schemas are much larger than many source files. Hash the
    // immutable inputs once per registration, independently of parser loading.
    let digest = definition.cache_digest.get_or_init(|| {
        let mut inputs = blake3::Hasher::new();
        for input in definition.queries.iter().chain(definition.inputs) {
            inputs.update(&(input.len() as u64).to_le_bytes());
            inputs.update(input.as_bytes());
        }
        inputs.finalize()
    });
    hash.update(digest.as_bytes());
}

#[cfg(test)]
fn validate(definitions: &[Definition]) -> bool {
    let mut grammars = std::collections::BTreeSet::new();
    let mut suffixes = std::collections::BTreeSet::new();
    definitions.iter().all(|definition| {
        grammars.insert(definition.grammar as u8)
            && !definition.suffixes.is_empty()
            && definition
                .suffixes
                .iter()
                .all(|suffix| suffixes.insert(suffix.extension))
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn catalogue_keys_and_suffixes_are_unambiguous() {
        assert!(validate(&DEFINITIONS));
        for (index, definition) in DEFINITIONS.iter().enumerate() {
            assert_eq!(definition.grammar as usize, index + 1);
        }
        let duplicate = || Definition {
            grammar: Grammar::Python,
            name: "duplicate",
            suffixes: DEFINITIONS[5].suffixes,
            operations: &[Declarations],
            language: DEFINITIONS[5].language,
            kinds: DEFINITIONS[5].kinds,
            queries: DEFINITIONS[5].queries,
            strategy: Strategy::Python,
            nodes: &[],
            fields: &[],
            inputs: &[],
            cache_digest: OnceLock::new(),
            registration: OnceLock::new(),
        };
        assert!(!validate(&[duplicate(), duplicate()]));
        let mut other = duplicate();
        other.grammar = Grammar::Rust;
        assert!(!validate(&[duplicate(), other]));
    }

    #[test]
    fn provider_rejects_missing_metadata_and_bad_queries() {
        let create = || Definition {
            grammar: Grammar::Python,
            name: "test Python",
            suffixes: DEFINITIONS[5].suffixes,
            operations: &[Declarations],
            language: DEFINITIONS[5].language,
            kinds: DEFINITIONS[5].kinds,
            queries: DEFINITIONS[5].queries,
            strategy: Strategy::Python,
            nodes: &[],
            fields: &[],
            inputs: &[],
            cache_digest: OnceLock::new(),
            registration: OnceLock::new(),
        };
        let mut bad = create();
        bad.nodes = &["absent_node"];
        assert_eq!(Registration::load(&bad).err(), Some(Cause::InvalidRules));
        let mut bad = create();
        bad.fields = &["absent_field"];
        assert_eq!(Registration::load(&bad).err(), Some(Cause::InvalidRules));
        let mut bad = create();
        bad.queries = &["(absent_node) @name"];
        assert_eq!(Registration::load(&bad).err(), Some(Cause::InvalidQuery));
        let mut bad = create();
        bad.queries = &["(function_definition) @definition.function"];
        assert_eq!(Registration::load(&bad).err(), Some(Cause::InvalidCaptures));
        let mut bad = create();
        bad.queries = &["(function_definition name: (identifier) @typo) @definition.function"];
        assert_eq!(Registration::load(&bad).err(), Some(Cause::InvalidCaptures));
        let mut bad = create();
        bad.queries = &["(function_definition name: (identifier) @name) @definition.misspelled"];
        assert_eq!(Registration::load(&bad).err(), Some(Cause::InvalidCaptures));

        let mut bad = create();
        bad.queries = &[
            "(function_definition name: (identifier) @name) @definition.function\n(class_definition) @definition.class",
        ];
        assert_eq!(Registration::load(&bad).err(), Some(Cause::InvalidCaptures));
    }

    #[test]
    fn operation_selection_preserves_narrower_consumers() {
        for path in ["x.py", "x.PY", "x.ts", "x.d.css.TS", "x.TSX"] {
            assert!(
                select_for(Path::new(path), ChangedSymbols).is_some(),
                "{path}"
            );
        }
        for path in ["x.rs", "x.zig", "x.js", "x.jsx", "x.cs"] {
            assert!(
                select_for(Path::new(path), ChangedSymbols).is_none(),
                "{path}"
            );
        }
        for path in ["x.cs", "x.CS"] {
            assert!(
                select_for(Path::new(path), PreparedCsharp)
                    .unwrap()
                    .is_csharp()
            );
        }
        for path in ["x.py", "x.ts", "x.rs", "x.zig"] {
            assert!(select_for(Path::new(path), PreparedCsharp).is_none());
        }
        assert!(select_for(Path::new("x.ts"), Lexical).is_some());
        assert!(select_for(Path::new("x.TS"), Lexical).is_none());
    }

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
