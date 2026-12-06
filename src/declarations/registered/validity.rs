use oxc_span::SourceType;
use tree_sitter::Node;

/// Tree-sitter accepts these forms without recovery nodes. Reject them where
/// the previous Oxc declaration parser reported syntax errors.
pub(super) fn valid(root: Node<'_>, source: &str, syntax: SourceType) -> bool {
    let mut cursor = root.walk();
    loop {
        let node = cursor.node();
        let accepted = match node.kind() {
            "return_statement" => return_allowed(node, syntax.is_commonjs()),
            "method_definition" => accessor_valid(node, syntax),
            "regex_flags" => valid_flags(&source[node.byte_range()]),
            "jsx_element" => syntax.is_jsx() && matching_jsx_tags(node, source),
            "jsx_self_closing_element" => syntax.is_jsx(),
            "function_declaration" | "generator_function_declaration" => {
                // Oxc rejects implementations with an explicit declare modifier.
                // A declaration-file suffix alone does not trigger this parser check.
                node.parent()
                    .is_none_or(|parent| parent.kind() != "ambient_declaration")
                    || node.child_by_field_name("body").is_none()
            }
            _ => true,
        };
        if !accepted {
            return false;
        }
        if cursor.goto_first_child() {
            continue;
        }
        while !cursor.goto_next_sibling() {
            if !cursor.goto_parent() {
                return true;
            }
        }
    }
}

fn matching_jsx_tags(node: Node<'_>, source: &str) -> bool {
    let name = |field| {
        node.child_by_field_name(field)
            .and_then(|tag| tag.child_by_field_name("name"))
            .map(|name| &source[name.byte_range()])
    };
    name("open_tag") == name("close_tag")
}

fn valid_flags(flags: &str) -> bool {
    let mut seen = 0u8;
    for flag in flags.bytes() {
        let Some(index) = b"dgimsuvy".iter().position(|&valid| valid == flag) else {
            return false;
        };
        let bit = 1u8 << index;
        if seen & bit != 0 {
            return false;
        }
        seen |= bit;
    }
    true
}

fn return_allowed(node: Node<'_>, common_js: bool) -> bool {
    let mut parent = node.parent();
    while let Some(ancestor) = parent {
        match ancestor.kind() {
            "class_static_block" => return false,
            "function_declaration"
            | "function_expression"
            | "generator_function"
            | "generator_function_declaration"
            | "arrow_function"
            | "method_definition" => {
                return true;
            }
            _ => {}
        }
        parent = ancestor.parent();
    }
    common_js
}

fn accessor_valid(node: Node<'_>, source_type: SourceType) -> bool {
    let mut cursor = node.walk();
    let accessor = node.children(&mut cursor).find_map(|child| {
        (!child.is_named() && matches!(child.kind(), "get" | "set")).then_some(child.kind())
    });
    let Some(accessor) = accessor else {
        return true;
    };
    let Some(parameters) = node.child_by_field_name("parameters") else {
        return false;
    };
    let mut cursor = parameters.walk();
    let mut ordinary = 0;
    let mut rest = false;
    let mut initializer = false;
    for (index, parameter) in parameters
        .named_children(&mut cursor)
        .filter(|child| !child.is_extra())
        .enumerate()
    {
        let pattern = parameter
            .child_by_field_name("pattern")
            .unwrap_or(parameter);
        if source_type.is_typescript() && index == 0 && pattern.kind() == "this" {
            continue;
        }
        if pattern.kind() == "rest_pattern" {
            rest = true;
        } else {
            ordinary += 1;
            initializer |= parameter.child_by_field_name("value").is_some();
        }
    }
    match accessor {
        "get" => ordinary == 0,
        "set" => !rest && ordinary == 1 && !(source_type.is_typescript() && initializer),
        _ => unreachable!(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tree_sitter::Parser;

    #[test]
    fn guarded_forms_match_the_existing_syntax_gate() {
        let cases = [
            ("fixture.js", "const value = /a/z;", false),
            ("fixture.js", "const value = /a/gg;", false),
            ("fixture.js", "const value = /a/gi;", true),
            ("fixture.tsx", "const value = <Box></Other>;", false),
            ("fixture.js", "const value = <Box></Box>;", false),
            ("fixture.mjs", "const value = <Box/>;", false),
            ("fixture.cjs", "const value = <Box/>;", false),
            ("fixture.jsx", "const value = <Box/>;", true),
            ("fixture.d.ts", "export declare function named() {}", false),
            ("fixture.ts", "declare function* named() {}", false),
            ("fixture.d.ts", "function named() {}", true),
            ("fixture.d.ts", "declare function named(): void;", true),
            ("fixture.d.ts", "declare const named = 1;", true),
            ("fixture.d.ts", "declare class C { named() {} }", true),
            (
                "fixture.ts",
                "declare namespace N { function named() {} }",
                true,
            ),
            (
                "fixture.tsx",
                "const value = <><Lib.Box></Lib.Box></>;",
                true,
            ),
            ("fixture.mjs", "return 1;", false),
            ("fixture.cjs", "return 1;", true),
            ("fixture.cjs", "class C { static { return 1; } }", false),
            (
                "fixture.ts",
                "class C { static { const run = () => { return 1; }; } }",
                true,
            ),
            (
                "fixture.ts",
                "class C { get value(input: number) {} }",
                false,
            ),
            ("fixture.ts", "class C { get value(this: C) {} }", true),
            (
                "fixture.ts",
                "class C { set value(input: number = 0) {} }",
                false,
            ),
            (
                "fixture.ts",
                "class C { set value(this: C, input?: number) {} }",
                true,
            ),
            ("fixture.js", "class C { set value(input = 0) {} }", true),
            ("fixture.js", "class C { set value(...input) {} }", false),
            (
                "fixture.tsx",
                "class C { set [key]({ n }: { n: number }) {} }",
                true,
            ),
            ("fixture.tsx", "class C { get(input: number) {} }", true),
        ];
        for (path, source, expected) in cases {
            let syntax = SourceType::from_path(path).unwrap();
            let language = match path {
                "fixture.ts" | "fixture.d.ts" => tree_sitter_typescript::LANGUAGE_TYPESCRIPT,
                "fixture.tsx" => tree_sitter_typescript::LANGUAGE_TSX,
                _ => tree_sitter_javascript::LANGUAGE,
            };
            let mut parser = Parser::new();
            parser.set_language(&language.into()).unwrap();
            let tree = parser.parse(source, None).unwrap();
            let root = tree.root_node();
            assert!(!root.has_error(), "{path}: {source}");
            assert_eq!(valid(root, source, syntax), expected, "{path}: {source}");
        }
    }
}
