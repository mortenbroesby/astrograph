use super::*;

#[test]
fn validate_registered_grammars_and_reject_an_invalid_query() {
    let filenames = ["fixture.mjs", "fixture.jsx", "fixture.ts", "fixture.tsx"];
    let dialects =
        filenames.map(|path| Some(Dialect::from_path(std::path::Path::new(path)).unwrap()));
    for syntax in std::iter::once(None).chain(dialects) {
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
