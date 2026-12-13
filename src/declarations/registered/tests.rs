use super::*;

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
        assert!(registration(syntax).is_some());
        assert_eq!(extract("", syntax, false, None).unwrap().len(), 0);
    }
    assert!(Registration::new(tree_sitter_go::LANGUAGE.into(), "(unknown_node) @name").is_none());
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
    let records = extract(source, syntax, true, None).unwrap();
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
    let records = extract(nested, syntax, true, None).unwrap();
    assert_eq!(&nested[records[1].name.clone()], "Inner");
    let method = &records[2];
    assert_eq!(&nested[method.name.clone()], "Read");
    assert_eq!(&nested[method.parent.clone().unwrap()], "Inner");

    assert!(extract("class Broken { void GetAllItems( { }", syntax, true, None).is_none());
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
    let symbols = rules.walk(tree.root_node(), source).unwrap();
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
    ] {
        assert!(
            Symbol {
                name,
                span,
                parent,
                kind: "function"
            }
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
    let records = extract(source, Dialect::zig(), true, None).unwrap();
    let names = records
        .iter()
        .map(|record| &source[record.name.clone()])
        .collect::<Vec<_>>();
    assert_eq!(names, ["Direct", "yes", "external"]);
}

#[test]
fn rust_inherent_scopes_preserve_items_and_exclude_complex_owners() {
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
trait Trait { fn excluded(); }
mod hidden { fn nested() {} struct Hidden; }
macro_rules! make { () => { fn generated() {} }; }
make!();
"#;
    let syntax = Dialect::rust();
    let mut outline = Vec::new();
    let records = extract(
        source,
        syntax,
        true,
        Some(&mut |name, kind, owner, span| {
            outline.push((name.to_owned(), kind, owner.map(str::to_owned), span));
        }),
    )
    .unwrap();
    let labels = [
        (
            "launch",
            "function",
            None,
            "pub async unsafe fn launch() { fn local() {} }",
        ),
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
    assert!(extract("fn broken( {", syntax, true, None).is_none());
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
