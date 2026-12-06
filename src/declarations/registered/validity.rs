use std::collections::HashSet;

use oxc_span::SourceType;
use tree_sitter::Node;

use super::javascript::import_key;

/// Tree-sitter accepts these forms without recovery nodes. Reject them where
/// the previous Oxc declaration parser reported syntax errors.
pub(super) fn valid(root: Node<'_>, source: &str, syntax: SourceType) -> bool {
    let mut cursor = root.walk();
    loop {
        let node = cursor.node();
        let accepted = match node.kind() {
            "return_statement" => return_allowed(node, syntax.is_commonjs()),
            "throw_statement" => throw_on_same_line(node, source),
            "formal_parameters" => rest_parameter_is_last(node),
            "variable_declarator" => const_has_initializer(node, syntax),
            "import_attribute" => unique_import_attributes(node, source),
            "using_declaration" => using_statement_allowed(node, source),
            "assignment_expression" => contextual_using_allowed(node, root, source, syntax),
            "await_expression" => recovered_await_using_allowed(node, root, source, syntax),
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

fn unique_import_attributes(node: Node<'_>, source: &str) -> bool {
    let mut cursor = node.walk();
    let Some(object) = node
        .named_children(&mut cursor)
        .find(|child| child.kind() == "object")
    else {
        return true;
    };
    let mut keys = HashSet::new();
    let mut cursor = object.walk();
    object
        .named_children(&mut cursor)
        .filter(|child| !child.is_extra())
        .all(|pair| {
            if pair.kind() != "pair"
                || pair
                    .child_by_field_name("value")
                    .is_none_or(|node| node.kind() != "string")
            {
                return false;
            }
            let Some(key) = pair.child_by_field_name("key") else {
                return false;
            };
            let raw = &source[key.byte_range()];
            let decoded = match key.kind() {
                "property_identifier" => import_key(raw, false),
                "string" => import_key(&raw[1..raw.len() - 1], true),
                _ => None,
            };
            decoded.is_some_and(|key| keys.insert(key))
        })
}

fn using_statement_allowed(node: Node<'_>, source: &str) -> bool {
    let unbraced = node.parent().is_some_and(|parent| {
        matches!(
            parent.kind(),
            "if_statement"
                | "else_clause"
                | "switch_case"
                | "switch_default"
                | "labeled_statement"
                | "while_statement"
                | "do_statement"
                | "for_statement"
                | "for_in_statement"
                | "with_statement"
        )
    });
    if !unbraced {
        return true;
    }
    let mut cursor = node.walk();
    let using = node
        .children_by_field_name("kind", &mut cursor)
        .find(|token| token.kind() == "using");
    let mut cursor = node.walk();
    let binding = node
        .named_children(&mut cursor)
        .find(|child| child.kind() == "variable_declarator");
    using.zip(binding).is_some_and(|(using, binding)| {
        // With a line terminator, the contextual keyword can instead be an identifier.
        source[using.end_byte()..binding.start_byte()]
            .contains(['\n', '\r', '\u{2028}', '\u{2029}'])
    })
}

fn throw_on_same_line(node: Node<'_>, source: &str) -> bool {
    let mut cursor = node.walk();
    let argument = node
        .named_children(&mut cursor)
        .find(|child| !child.is_extra());
    argument.is_some_and(|argument| {
        let trivia = &source[node.start_byte() + "throw".len()..argument.start_byte()];
        !trivia.contains(['\n', '\r', '\u{2028}', '\u{2029}'])
    })
}

fn parameter_pattern(parameter: Node<'_>) -> Node<'_> {
    parameter
        .child_by_field_name("pattern")
        .unwrap_or(parameter)
}

fn rest_parameter_is_last(node: Node<'_>) -> bool {
    let mut cursor = node.walk();
    let rest = node
        .named_children(&mut cursor)
        .filter(|child| !child.is_extra())
        .find(|&parameter| parameter_pattern(parameter).kind() == "rest_pattern");
    let Some(rest) = rest else {
        return true;
    };
    let mut next = rest.next_sibling();
    while next.is_some_and(|sibling| sibling.is_extra()) {
        next = next.and_then(|sibling| sibling.next_sibling());
    }
    next.is_some_and(|sibling| sibling.kind() == ")")
}

fn const_has_initializer(node: Node<'_>, syntax: SourceType) -> bool {
    if syntax.is_typescript_definition()
        || node.child_by_field_name("value").is_some()
        || node
            .parent()
            .and_then(|declaration| declaration.child_by_field_name("kind"))
            .is_none_or(|kind| kind.kind() != "const")
    {
        return true;
    }

    // for-in and for-of use a header binding rather than a variable_declarator.
    let mut parent = node.parent();
    while let Some(ancestor) = parent {
        if ancestor.kind() == "ambient_declaration" {
            return true;
        }
        parent = ancestor.parent();
    }
    false
}

fn contextual_using_allowed(
    node: Node<'_>,
    root: Node<'_>,
    source: &str,
    syntax: SourceType,
) -> bool {
    let Some(token) = node.child(0).filter(|token| token.kind() == "using") else {
        return true;
    };
    let Some(binding) = node.child_by_field_name("left") else {
        return false;
    };
    let mut expression = node;
    let awaiting = node
        .parent()
        .filter(|parent| parent.kind() == "await_expression");
    if let Some(await_expression) = awaiting {
        expression = await_expression;
    }
    if let Some(sequence) = expression
        .parent()
        .filter(|parent| parent.kind() == "sequence_expression")
    {
        let first = sequence
            .named_children(&mut sequence.walk())
            .find(|child| !child.is_extra());
        if first != Some(expression) {
            return false;
        }
        expression = sequence;
    }
    let Some(statement) = expression
        .parent()
        .filter(|parent| parent.kind() == "expression_statement")
    else {
        return false;
    };

    let split_binding = source[token.end_byte()..binding.start_byte()]
        .contains(['\n', '\r', '\u{2028}', '\u{2029}']);
    if split_binding {
        // The newline ends the using statement. In the await form, Oxc
        // checks the remaining await expression against its original context.
        return awaiting.is_none() || await_expression_allowed(statement, root, syntax);
    }
    statement
        .parent()
        .is_some_and(|parent| matches!(parent.kind(), "program" | "statement_block"))
}

fn recovered_await_using_allowed(
    node: Node<'_>,
    root: Node<'_>,
    source: &str,
    syntax: SourceType,
) -> bool {
    let Some(identifier) = node
        .named_children(&mut node.walk())
        .find(|child| !child.is_extra())
        .filter(|child| child.kind() == "identifier" && &source[child.byte_range()] == "using")
    else {
        return true;
    };
    let Some(statement) = node
        .parent()
        .filter(|parent| parent.kind() == "expression_statement")
    else {
        return true;
    };
    let mut next = statement.next_named_sibling();
    while next.is_some_and(|sibling| sibling.is_extra()) {
        next = next.and_then(|sibling| sibling.next_named_sibling());
    }
    let Some(label) = next.filter(|sibling| sibling.kind() == "labeled_statement") else {
        return true;
    };
    if !source[identifier.end_byte()..label.start_byte()]
        .contains(['\n', '\r', '\u{2028}', '\u{2029}'])
    {
        return true;
    }
    await_expression_allowed(statement, root, syntax)
        || (syntax.is_unambiguous()
            && root
                .named_children(&mut root.walk())
                .any(|child| matches!(child.kind(), "import_statement" | "export_statement")))
}

fn await_expression_allowed(statement: Node<'_>, root: Node<'_>, syntax: SourceType) -> bool {
    let mut parent = statement.parent();
    while let Some(ancestor) = parent {
        match ancestor.kind() {
            "class_static_block" => return true,
            "function_declaration"
            | "function_expression"
            | "generator_function"
            | "generator_function_declaration"
            | "arrow_function"
            | "method_definition" => {
                return ancestor
                    .children(&mut ancestor.walk())
                    .any(|child| child.kind() == "async");
            }
            _ => {}
        }
        parent = ancestor.parent();
    }
    syntax.is_module()
        || (syntax.is_unambiguous()
            && root
                .named_children(&mut root.walk())
                .any(|child| matches!(child.kind(), "import_statement" | "export_statement")))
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
    !(flags.contains('u') && flags.contains('v'))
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
        let pattern = parameter_pattern(parameter);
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
            (
                "fixture.cts",
                "export {}; await using\nresource = getResource();",
                false,
            ),
            (
                "fixture.mts",
                "await using\nresource = getResource();",
                true,
            ),
            ("fixture.ts", "using\nresource = getResource();", true),
            ("fixture.ts", "await\nusing resource = getResource();", true),
            (
                "fixture.ts",
                "await using\nresource = getResource();",
                false,
            ),
            (
                "fixture.ts",
                "using /* a\nb */ resource = getResource();",
                true,
            ),
            (
                "fixture.ts",
                "if (condition) using resource = getResource();",
                false,
            ),
            (
                "fixture.ts",
                "if (condition) using\nresource = getResource();",
                true,
            ),
            (
                "fixture.ts",
                "if (condition) { using resource = getResource(); }",
                true,
            ),
            (
                "fixture.ts",
                "const example = (using resource = getResource());",
                false,
            ),
            (
                "fixture.ts",
                "const example = (using\nresource = getResource());",
                false,
            ),
            (
                "fixture.ts",
                "switch (x) { case 1: using resource = getResource(); }",
                false,
            ),
            (
                "fixture.ts",
                "async function f() { await using\nresource = getResource(); }",
                true,
            ),
            (
                "fixture.ts",
                "export {}; await using\nresource = getResource();",
                true,
            ),
            (
                "fixture.ts",
                "function f() { await using\nresource = getResource(); }",
                false,
            ),
            (
                "fixture.ts",
                "const using = 1; const value = obj.using;",
                true,
            ),
            ("fixture.ts", "export const candidate: number;", false),
            ("fixture.d.ts", "export const candidate: number;", true),
            (
                "fixture.ts",
                "export declare const candidate: number;",
                true,
            ),
            (
                "fixture.ts",
                "declare namespace N { const candidate: number; }",
                true,
            ),
            (
                "fixture.ts",
                "namespace N { const candidate: number; }",
                false,
            ),
            (
                "fixture.ts",
                "declare module \"named\" { export const candidate: number; }",
                true,
            ),
            (
                "fixture.ts",
                "declare global { const candidate: number; }",
                true,
            ),
            (
                "fixture.d.ts",
                "function f() { const candidate: number; }",
                true,
            ),
            (
                "fixture.d.ts",
                "class C { f() { const candidate: number; } }",
                true,
            ),
            ("fixture.ts", "export let candidate: number;", true),
            ("fixture.ts", "export var candidate: number;", true),
            ("fixture.ts", "for (const candidate in object) {}", true),
            ("fixture.ts", "for (const candidate of data) {}", true),
            (
                "fixture.ts",
                "async function f() { for await (const candidate of data) {} }",
                true,
            ),
            ("fixture.ts", "for (const candidate: number; ; ) {}", false),
            ("fixture.ts", "for (const { candidate } of data) {}", true),
            ("fixture.ts", "const yes = 1, no: number;", false),
            (
                "fixture.ts",
                "function a(...rest: unknown[], b: number) {}",
                false,
            ),
            ("fixture.js", "function a(...rest, b) {}", false),
            (
                "fixture.ts",
                "type Fn = (...rest: unknown[], b: number) => void;",
                false,
            ),
            (
                "fixture.ts",
                "interface Callable { f(...rest: unknown[], b: number): void }",
                false,
            ),
            (
                "fixture.ts",
                "const run = (...rest: unknown[], b: number) => undefined;",
                false,
            ),
            (
                "fixture.ts",
                "function a(b: number, /* arg */ ...rest: unknown[] /* tail */) {}",
                true,
            ),
            ("fixture.js", "function a(...rest /* tail */) {}", true),
            ("fixture.ts", "function a() { throw\n new Error(); }", false),
            (
                "fixture.ts",
                "function a() { throw\r\n new Error(); }",
                false,
            ),
            (
                "fixture.ts",
                "function a() { throw /* before\r after */ new Error(); }",
                false,
            ),
            (
                "fixture.ts",
                "function a() { throw /* before\u{2028} after */ new Error(); }",
                false,
            ),
            (
                "fixture.ts",
                "function a() { throw /* before\u{2029} after */ new Error(); }",
                false,
            ),
            (
                "fixture.ts",
                "function a() { throw\u{2028}new Error(); }",
                false,
            ),
            (
                "fixture.ts",
                "function a() { throw\u{2029}new Error(); }",
                false,
            ),
            (
                "fixture.ts",
                "function a() { throw // before\u{2028}new Error(); }",
                false,
            ),
            (
                "fixture.ts",
                "function a() { throw /* before */ new Error(); }",
                true,
            ),
            (
                "fixture.ts",
                "function a() { throw (\n new Error()); }",
                true,
            ),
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
            let arena = oxc_allocator::Allocator::default();
            let baseline = oxc_parser::Parser::new(&arena, source, syntax).parse();
            assert_eq!(
                !baseline.panicked && baseline.errors.is_empty(),
                expected,
                "Oxc baseline: {path}: {source}"
            );
            let language = match path {
                "fixture.ts" | "fixture.d.ts" | "fixture.cts" | "fixture.mts" => {
                    tree_sitter_typescript::LANGUAGE_TYPESCRIPT
                }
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
