use super::*;
use crate::declarations::extract_source as extract;

struct PrivateTestDir(std::path::PathBuf);

impl PrivateTestDir {
    fn new(label: &str) -> Self {
        static NEXT: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
        let sequence = NEXT.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let parent = std::env::temp_dir().canonicalize().unwrap();
        Self::create(parent.join(format!(
            "astrograph-{label}-{}-{sequence}",
            std::process::id()
        )))
        .unwrap()
    }

    fn create(path: std::path::PathBuf) -> std::io::Result<Self> {
        let mut builder = std::fs::DirBuilder::new();
        #[cfg(unix)]
        {
            use std::os::unix::fs::DirBuilderExt;
            builder.mode(0o700);
        }
        // Only a successful exclusive creation grants cleanup ownership.
        builder.create(&path)?;
        Ok(Self(path))
    }
}

impl Drop for PrivateTestDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

#[test]
fn private_test_directory_rejects_existing_entries_and_cleans_up_owned_paths() {
    let sandbox = PrivateTestDir::new("private-directory");
    let existing = sandbox.0.join("existing");
    let owned = PrivateTestDir::create(existing.clone()).unwrap();
    let sentinel = existing.join("sentinel");
    std::fs::write(&sentinel, "keep").unwrap();
    assert_eq!(
        PrivateTestDir::create(existing.clone())
            .err()
            .unwrap()
            .kind(),
        std::io::ErrorKind::AlreadyExists
    );
    assert!(PrivateTestDir::create(sentinel.clone()).is_err());
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        assert_eq!(
            std::fs::metadata(&existing).unwrap().permissions().mode() & 0o777,
            0o700
        );
        let link = sandbox.0.join("link");
        std::os::unix::fs::symlink(&existing, &link).unwrap();
        assert!(PrivateTestDir::create(link.clone()).is_err());
        assert!(link.is_symlink());
    }
    assert_eq!(std::fs::read_to_string(sentinel).unwrap(), "keep");
    drop(owned);
    assert!(!existing.exists());
}

#[test]
fn validate_registered_grammars_and_reject_an_invalid_query() {
    let filenames = [
        "fixture.mjs",
        "fixture.jsx",
        "fixture.ts",
        "fixture.tsx",
        "fixture.cs",
        "fixture.py",
        "fixture.zig",
        "fixture.rs",
    ];
    let dialects =
        filenames.map(|path| Dialect::from_declaration_path(std::path::Path::new(path)).unwrap());
    for syntax in dialects {
        assert!(registration(syntax).is_ok());
        assert_eq!(extract("", syntax, false).unwrap().len(), 0);
    }
    assert!(Registration::new(tree_sitter_go::LANGUAGE.into(), "(unknown_node) @name").is_err());
}

#[test]
fn register_go_with_the_same_match_engine() {
    let registration =
        Registration::new(tree_sitter_go::LANGUAGE.into(), include_str!("go.scm")).unwrap();
    let source = "// 🍐\r\npackage sample\r\ntype Dial struct{}\r\nfunc (d *Dial) Turn() {}\r\nfunc (d Dial) Read() {}\r\nfunc Make() {}\r\n";
    let tree = registration.parse(source).unwrap();
    let mut results = Vec::new();
    registration.captures(tree.root_node(), source, |found| {
        results.push((
            found.kind,
            &source[found.name.byte_range()],
            found.owner.map(|owner| &source[owner.byte_range()]),
            found.node.byte_range(),
        ));
    });
    let cases = [
        ("type", "Dial", None, "type Dial struct{}"),
        ("method", "Turn", Some("Dial"), "func (d *Dial) Turn() {}"),
        ("method", "Read", Some("Dial"), "func (d Dial) Read() {}"),
        ("function", "Make", None, "func Make() {}"),
    ];
    let expected = cases.map(|(kind, name, owner, excerpt)| {
        let start = source.find(excerpt).unwrap();
        (kind, name, owner, start..start + excerpt.len())
    });
    assert_eq!(results, expected);
}

#[test]
fn csharp_classes_and_direct_methods_keep_owners_and_spans() {
    let syntax = Dialect::from_declaration_path(std::path::Path::new("CatalogApi.cs")).unwrap();
    let source =
        "class First { void GetAllItems() { } }\nclass Second { void GetAllItems() { } }\n";
    let records = extract(source, syntax, true).unwrap();
    let found = records
        .iter()
        .map(|record| {
            (
                &source[record.name.clone()],
                record.parent.as_ref().map(|range| &source[range.clone()]),
                &source[record.span.clone()],
            )
        })
        .collect::<Vec<_>>();
    assert_eq!(found.len(), 4);
    assert_eq!(
        found[0],
        ("First", None, "class First { void GetAllItems() { } }")
    );
    assert_eq!(
        found[1],
        ("GetAllItems", Some("First"), "void GetAllItems() { }")
    );
    assert_eq!(
        found[2],
        ("Second", None, "class Second { void GetAllItems() { } }")
    );
    assert_eq!(
        found[3],
        ("GetAllItems", Some("Second"), "void GetAllItems() { }")
    );
    let nested = "class Outer { class Inner { void Read() {} } }";
    let records = extract(nested, syntax, true).unwrap();
    assert_eq!(&nested[records[1].name.clone()], "Inner");
    let method = &records[2];
    assert_eq!(&nested[method.name.clone()], "Read");
    assert_eq!(&nested[method.parent.clone().unwrap()], "Inner");

    assert!(extract("class Broken { void GetAllItems( { }", syntax, true).is_none());
}

#[test]
fn shared_walker_can_select_python_scopes_without_language_branches() {
    use crate::declarations::engine::{Action, Container, Rule, Rules};
    fn class(node: Node<'_>) -> Option<Container<'_>> {
        Some(Container {
            name: node.child_by_field_name("name")?,
            body: node.child_by_field_name("body")?,
            kind: "class",
        })
    }
    static RULES: &[Rule] = &[
        Rule {
            node: "function_definition",
            action: Action::Named {
                field: "name",
                kind: "function",
                member_kind: "method",
            },
        },
        Rule {
            node: "class_definition",
            action: Action::Container(class),
        },
    ];
    let source = "# 梨\r\ndef first():\r\n    def local(): pass\r\nclass Owner:\r\n    def direct(self): pass\r\n    class Hidden:\r\n        def excluded(self): pass\r\n";
    let registration = registration(Dialect::python()).unwrap();
    let rules = Rules::compile(&registration.language, RULES).unwrap();
    let tree = registration.parse(source).unwrap();
    let symbols = rules.walk(tree.root_node()).unwrap();
    let actual = symbols
        .iter()
        .map(|symbol| {
            (
                &source[symbol.name.clone()],
                symbol.kind,
                symbol.parent.clone().map(|range| &source[range]),
            )
        })
        .collect::<Vec<_>>();
    assert_eq!(
        actual,
        [
            ("first", "function", None),
            ("Owner", "class", None),
            ("direct", "method", Some("Owner"))
        ]
    );
}

#[test]
fn walker_rejects_bad_rules_and_contradictory_utf8_evidence() {
    use crate::declarations::engine::{Action, Rule, Rules, Symbol};
    static BAD_NODE: &[Rule] = &[Rule {
        node: "absent_kind",
        action: Action::Named {
            field: "name",
            kind: "function",
            member_kind: "method",
        },
    }];
    static BAD_FIELD: &[Rule] = &[Rule {
        node: "function_declaration",
        action: Action::Named {
            field: "absent_field",
            kind: "function",
            member_kind: "method",
        },
    }];
    static DUPLICATE: &[Rule] = &[
        Rule {
            node: "function_declaration",
            action: Action::Named {
                field: "name",
                kind: "function",
                member_kind: "method",
            },
        },
        Rule {
            node: "function_declaration",
            action: Action::Named {
                field: "name",
                kind: "function",
                member_kind: "method",
            },
        },
    ];
    let registration = registration(Dialect::zig()).unwrap();
    for rules in [BAD_NODE, BAD_FIELD, DUPLICATE] {
        assert!(Rules::compile(&registration.language, rules).is_none());
    }
    let source = "// 梨\r\nfn named() void {}";
    for (name, span, parent) in [
        (4..5, 0..source.len(), None), // Inside a multibyte codepoint.
        (10..15, 0..4, None),          // Name outside definition.
        (10..15, 0..source.len() + 1, None),
        (10..15, 0..source.len(), Some(4..5)),
        (10..10, 0..source.len(), None),
        (11..16, 8..source.len(), Some(11..16)), // A declaration cannot own itself.
    ] {
        assert!(
            crate::declarations::projection::Candidate::shared(Symbol {
                name,
                span,
                parent,
                kind: "function"
            })
            .checked(source)
            .is_none()
        );
    }
}

#[test]
fn zig_only_opens_direct_const_containers() {
    let source = r#"
const Direct = packed struct { fn yes() void {} };
const Wrapped = (struct { fn no() void {} });
var Mutable = struct { fn no() void {} };
const Indirect = choose(struct { fn no() void {} });
const Optional = ?struct { fn no() void {} };
const Conditional = if (true) struct { fn no() void {} } else void;
comptime { const Hidden = struct { fn no() void {} }; }
const Opaque = opaque { fn no() void {} };
extern fn external() void;
"#;
    let records = extract(source, Dialect::zig(), true).unwrap();
    let names = records
        .iter()
        .map(|record| &source[record.name.clone()])
        .collect::<Vec<_>>();
    assert_eq!(names, ["Direct", "yes", "external"]);
}

#[test]
fn rust_scopes_preserve_items_and_exclude_complex_owners() {
    let source = r#"// café 梨 🎛
/// excluded documentation
#[cfg(any())]
pub async unsafe fn launch() { fn local() {} }
pub struct First<T>(T);
enum Choice { Yes }
impl<T: Clone> First<T> where T: Send {
    /// docs stay outside the method
    #[inline]
    pub const fn render(&self) -> u8 { 1 }
    const HIDDEN: u8 = 2;
}
impl First<u8> { fn render(&self) -> u8 { 2 } }
impl Trait for First<u8> { fn render(&self) -> u8 { 3 } }
impl<T> crate::First<T> { fn qualified() {} }
impl &First<u8> { fn referenced() {} }
impl (First<u8>,) { fn tupled() {} }
trait Trait { fn required(); }
mod hidden { fn nested() {} struct Hidden; }
macro_rules! make { () => { fn generated() {} }; }
make!();
"#;
    let syntax = Dialect::rust();
    let records = extract(source, syntax, true).unwrap();
    let outline = crate::declarations::outline(source, syntax)
        .unwrap()
        .into_iter()
        .map(|row| {
            (
                row.name.into_owned(),
                row.kind,
                row.parent.map(|parent| parent.into_owned()),
                row.span,
            )
        })
        .collect::<Vec<_>>();
    let labels = [
        (
            "launch",
            "function",
            None,
            "pub async unsafe fn launch() { fn local() {} }",
        ),
        ("local", "function", Some("launch"), "fn local() {}"),
        ("First", "struct", None, "pub struct First<T>(T);"),
        ("Choice", "enum", None, "enum Choice { Yes }"),
        (
            "render",
            "method",
            Some("First"),
            "pub const fn render(&self) -> u8 { 1 }",
        ),
        (
            "render",
            "method",
            Some("First"),
            "fn render(&self) -> u8 { 2 }",
        ),
        (
            "render",
            "method",
            Some("Trait for First<u8>"),
            "fn render(&self) -> u8 { 3 }",
        ),
        ("required", "method", Some("Trait"), "fn required();"),
    ];
    assert_eq!(records.len(), labels.len());
    assert_eq!(outline.len(), labels.len());
    for ((record, row), (name, kind, owner, excerpt)) in records.iter().zip(outline).zip(labels) {
        let start = source.find(excerpt).unwrap();
        assert_eq!(&source[record.name.clone()], name);
        assert_eq!(record.parent.clone().map(|range| &source[range]), owner);
        assert_eq!(record.span, start..start + excerpt.len());
        assert_eq!(
            row,
            (
                name.to_owned(),
                kind,
                owner.map(str::to_owned),
                record.span.clone()
            )
        );
    }
    assert!(extract("fn broken( {", syntax, true).is_none());
}

#[test]
fn rust_scopes_only_open_direct_supported_bodies() {
    let source = r#"
trait Measure<T> {
    fn defaulted(&self) { fn local() { fn deep() {} } if true { fn hidden() {} } }
}
impl<T> Measure<T> for Tray<T> { fn defaulted(&self) {} }
impl crate::Measure for Tray { fn qualified_trait() {} }
impl Measure for crate::Tray { fn qualified_self() {} }
impl Measure for &Tray { fn reference() {} }
"#;
    let records = extract(source, Dialect::rust(), true).unwrap();
    let actual = records
        .into_iter()
        .map(|record| (&source[record.name], &source[record.parent.unwrap()]))
        .collect::<Vec<_>>();
    assert_eq!(
        actual,
        [
            ("defaulted", "Measure"),
            ("local", "defaulted"),
            ("deep", "local"),
            ("defaulted", "Measure<T> for Tray<T>"),
        ]
    );
    let deep = "fn nested() {".repeat(130) + &"}".repeat(130);
    assert!(extract(&deep, Dialect::rust(), false).is_none());
}

#[test]
fn rust_dialect_is_distinct_and_declaration_only() {
    for name in ["source.rs", "source.RS"] {
        let path = std::path::Path::new(name);
        let dialect = Dialect::from_declaration_path(path).unwrap();
        assert!(dialect.is_rust());
        assert_eq!(dialect.key_bytes(), [8, 2, 0, 0]);
        assert!(Dialect::from_path(path).is_none());
        assert!(Dialect::from_lexical_path(path).is_none());
    }
}

#[test]
fn unavailable_registration_is_not_invalid_source() {
    let fixture = PrivateTestDir::new("registration-fault");
    let root = &fixture.0;
    std::fs::write(root.join("source.zig"), "pub fn healthy() void {}\n").unwrap();
    std::fs::write(root.join("healthy.rs"), "pub fn healthy() {}\n").unwrap();
    struct ResetFault;
    impl Drop for ResetFault {
        fn drop(&mut self) {
            FAIL_ZIG.set(false);
        }
    }
    let _reset = ResetFault;
    FAIL_ZIG.set(true);
    let result =
        crate::file_outline::outline(root, std::path::Path::new("source.zig"), 100, None, false);
    assert_eq!(result.status, "unavailable");
    assert_eq!(result.reason, Some("declaration registration unavailable"));
    assert_eq!(result.entry_count, None);
    let lookup = serde_json::to_value(crate::declarations::lookup(
        root,
        std::path::Path::new("source.zig"),
        "healthy",
    ))
    .unwrap();
    assert_eq!(lookup["source_coverage"], "partial");
    assert_eq!(lookup["reason"], "declaration registration unavailable");
    assert!(lookup.get("match_count").is_none());
    let directory = crate::file_outline::outline_directory(
        root,
        std::path::Path::new("."),
        100,
        None,
        false,
        crate::file_outline::DirectoryView::Declarations,
    );
    assert_eq!(directory.source_coverage, "partial");
    assert_eq!(directory.entries.len(), 1);
    for mode in [
        crate::declarations::SearchMode::Exact,
        crate::declarations::SearchMode::Ranked,
        crate::declarations::SearchMode::Selections,
    ] {
        let mut warmup = crate::search::Warmup::default();
        let result =
            crate::declarations::search(root, "healthy", 10, None, mode, &mut warmup).unwrap();
        assert!(result.partial);
        assert_eq!(result.hits.len(), 1);
        assert_eq!(result.hits[0].path, std::path::Path::new("healthy.rs"));
    }
    assert!(extract("", Dialect::zig(), true).is_none());
    assert_eq!(extract("", Dialect::rust(), true).unwrap().len(), 0);
    FAIL_ZIG.set(false);
    let repaired =
        crate::file_outline::outline(root, std::path::Path::new("source.zig"), 100, None, false);
    assert_eq!(repaired.status, "resolved");
    assert_eq!(repaired.entries.len(), 1);
    assert!(extract("fn broken(", Dialect::zig(), true).is_none());
    assert_eq!(extract("", Dialect::zig(), true).unwrap().len(), 0);
}

#[test]
fn unrelated_lexical_request_does_not_acquire_a_grammar() {
    let fixture = PrivateTestDir::new("lexical-provider");
    let root = &fixture.0;
    std::fs::write(root.join("notes.rs"), "fn needle() {}\n").unwrap();
    super::super::provider::LOADS.with_borrow_mut(Vec::clear);
    let mut warmup = crate::search::Warmup::default();
    let result = crate::search::search(root, "needle", 10, None, &mut warmup).unwrap();
    assert_eq!(result.hits.len(), 1);
    super::super::provider::LOADS.with_borrow(|loads| assert!(loads.is_empty()));
}

#[test]
fn checked_projections_reject_invalid_operation_spans_before_publication() {
    use crate::declarations::{engine::Symbol, projection::Candidate};
    let source = "// 梨\r\nclass Owner { method() {} }";
    let name = source.find("method").unwrap();
    let owner = source.find("Owner").unwrap();
    let candidate = || {
        Candidate::shared(Symbol {
            name: name..name + "method".len(),
            span: name..source.len() - 2,
            parent: Some(owner..owner + "Owner".len()),
            kind: "method",
        })
    };
    let row = candidate().checked(source).unwrap().into_outline().unwrap();
    assert_eq!(
        (row.name.as_ref(), row.kind, row.parent.as_deref()),
        ("method", "method", Some("Owner"))
    );
    assert_eq!(&source[row.span], "method() {}");
    let mut invalid = candidate();
    invalid.exact = Some(name + 1..source.len() - 2);
    assert!(invalid.checked(source).is_none());
    let mut invalid = candidate();
    invalid.outline.as_mut().unwrap().span.start = name + 1;
    assert!(invalid.checked(source).is_none());
    let mut invalid = candidate();
    invalid.symbol.parent = Some(4..5); // Splits the original multibyte character.
    assert!(invalid.checked(source).is_none());
}

#[test]
fn interrupted_walk_cannot_publish_complete_records() {
    // Inside the public file-size limit, but beyond the walker's visit budget.
    // Even exact misses must agree with prepared and ranked coverage.
    let source = "//x\n".repeat(100_001);
    for syntax in [Dialect::zig(), Dialect::rust()] {
        assert!(extract(&source, syntax, false).is_none());
        assert!(extract(&source, syntax, true).is_none());
        assert!(crate::declarations::outline(&source, syntax).is_err());
    }
}

#[test]
fn escaped_javascript_owners_share_storage_through_outline_projection() {
    let source = "// 梨\r\nclass \\u0043 { first() {} second() {} third() {} }\r\n";
    for path in ["fixture.js", "fixture.jsx", "fixture.ts", "fixture.tsx"] {
        let syntax = Dialect::from_declaration_path(std::path::Path::new(path)).unwrap();
        let rows = crate::declarations::outline(source, syntax).unwrap();
        assert_eq!(rows.len(), 4);
        assert_eq!(rows[0].name, "C");
        let parents = rows[1..]
            .iter()
            .map(|row| row.parent.as_deref().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(parents, ["C", "C", "C"]);
        for parent in &parents[1..] {
            assert!(
                std::ptr::eq(parents[0], *parent),
                "{path}: decoded owner copied per method"
            );
        }
        for (row, name) in rows[1..].iter().zip(["first", "second", "third"]) {
            assert_eq!(row.name, name);
            assert_eq!(row.kind, "method");
            assert_eq!(&source[row.span.clone()], format!("{name}() {{}}"));
        }
        let exact = extract(source, syntax, true).unwrap();
        assert_eq!(exact.len(), 4);
        assert!(exact.iter().all(|record| record.parent.is_none()));
    }
}

#[test]
fn javascript_candidates_keep_actual_types_and_raw_owners_with_outline_visibility() {
    let source = r#"type Alias = string; interface Shape {} enum Choice { One }
class \u0043 { "quoted"() {} \u006d() {} }
"#;
    let registration = registration(Dialect::ts()).unwrap();
    let tree = parse_checked(registration, source, Dialect::ts(), None).unwrap();
    let mut actual = Vec::new();
    let mut owners = javascript::Owners::default();
    registration.captures(tree.root_node(), source, |found| {
        let candidate = javascript::candidate(&found, source, &mut owners).unwrap();
        actual.push((
            source[candidate.symbol.name.clone()].to_owned(),
            candidate.symbol.kind,
            candidate
                .symbol
                .parent
                .as_ref()
                .map(|range| source[range.clone()].to_owned()),
            candidate.exact.is_some(),
            candidate.outline.is_some(),
        ));
        assert!(candidate.checked(source).is_some());
    });
    assert_eq!(
        actual,
        [
            ("Alias".into(), "type_alias", None, true, false),
            ("Shape".into(), "interface", None, true, false),
            ("Choice".into(), "enum", None, true, false),
            (r"\u0043".into(), "class", None, true, true),
            (
                "\"quoted\"".into(),
                "method",
                Some(r"\u0043".into()),
                false,
                true
            ),
            (
                r"\u006d".into(),
                "method",
                Some(r"\u0043".into()),
                true,
                true
            ),
        ]
    );
    let rows = crate::declarations::outline(source, Dialect::ts()).unwrap();
    assert_eq!(
        rows.iter()
            .map(|row| (row.name.as_ref(), row.parent.as_deref()))
            .collect::<Vec<_>>(),
        [("C", None), ("quoted", Some("C")), ("m", Some("C")),]
    );
}

#[test]
fn frontend_checked_evidence_keeps_original_unicode_crlf_bytes() {
    let source = "// café\r\n\u{85}const value = 1; /* 雪 */\r\n";
    let second = source.find("/* 雪 */").unwrap();
    for (extension, typed, jsx) in [
        ("js", false, false),
        ("jsx", false, true),
        ("ts", true, false),
        ("tsx", true, true),
    ] {
        let path = format!("sample.{extension}");
        let syntax = Dialect::from_path(std::path::Path::new(&path)).unwrap();
        assert_eq!(
            comment_spans(source, syntax).unwrap(),
            [0.."// café".len(), second..second + "/* 雪 */".len()],
            "{path}"
        );
        let declarations = extract(source, syntax, true).unwrap();
        assert_eq!(declarations.len(), 1);
        assert_eq!(&source[declarations[0].name.clone()], "value");
        assert_eq!(&source[declarations[0].span.clone()], "value = 1");
        assert_eq!(declarations[0].first_line, 2);
        let invalid = "// comment\r\nconst broken = ;";
        assert!(extract(invalid, syntax, true).is_none());
        assert!(comment_spans(invalid, syntax).is_none());
        assert_eq!(
            parse_javascript("const value: number = 1;", syntax).is_some(),
            typed,
            "{path}"
        );
        assert_eq!(
            parse_javascript("const value = <View />;", syntax).is_some(),
            jsx,
            "{path}"
        );
    }
}

#[test]
fn strict_parsing_rejects_errors_without_frontend_whitespace_normalization() {
    let python = Dialect::python();
    assert!(extract("def broken(:\n pass", python, true).is_none());
    assert!(extract("x = 1;  y = 2", python, true).is_some());
    assert!(extract("x = 1;\u{85}y = 2", python, true).is_none());
}

#[test]
fn typescript_repairs_compose_without_moving_source() {
    let source =
        "// 雪\r\nclass Named {} as\r\nnew Next;\r\nusing resource: Resource = open();\r\n";
    for path in ["sample.ts", "sample.tsx"] {
        let syntax = Dialect::from_path(std::path::Path::new(path)).unwrap();
        let declarations = extract(source, syntax, true).unwrap();
        let names: Vec<_> = declarations
            .iter()
            .map(|d| &source[d.name.clone()])
            .collect();
        assert_eq!(names, ["Named", "resource"], "{path}");
    }
}
