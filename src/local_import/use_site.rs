//! Prove that one direct call or JSX expression refers to the selected import.
use oxc_span::Span;
use tree_sitter::Node;

pub(super) fn unique_use(
    root: Node<'_>,
    import: Node<'_>,
    source: &str,
    name: &str,
    line: usize,
) -> Option<Span> {
    // Modules are strict. The syntax tree can accept these names in binding positions.
    if matches!(
        name,
        "arguments"
            | "eval"
            | "implements"
            | "interface"
            | "let"
            | "package"
            | "private"
            | "protected"
            | "public"
            | "static"
            | "yield"
            | "await"
    ) {
        return None;
    }
    let mut starts = std::iter::once(0).chain(source.match_indices('\n').map(|(i, _)| i + 1));
    let start = starts.nth(line.checked_sub(1)?)?;
    let end = starts.next().unwrap_or(source.len());
    let mut found = None;
    for node in nodes(root) {
        if !(start..end).contains(&node.start_byte()) || !is_direct_use(node) {
            continue;
        }
        let text = source.get(node.byte_range())?;
        if text.contains('\\') || (text == name && found.replace(node).is_some()) {
            return None;
        }
    }
    let selected = found?;
    if std::iter::successors(selected.parent(), Node::parent)
        .any(|node| matches!(node.kind(), "with_statement" | "enum_body"))
        || nodes(root).any(|node| shadows(node, selected, import, source, name))
    {
        return None;
    }
    Some(Span::new(
        selected.start_byte().try_into().ok()?,
        selected.end_byte().try_into().ok()?,
    ))
}

fn nodes(root: Node<'_>) -> impl Iterator<Item = Node<'_>> {
    let mut cursor = root.walk();
    let mut next = Some(root);
    std::iter::from_fn(move || {
        let node = next?;
        if !cursor.goto_first_child() {
            while !cursor.goto_next_sibling() {
                if !cursor.goto_parent() {
                    next = None;
                    return Some(node);
                }
            }
        }
        next = Some(cursor.node());
        Some(node)
    })
}

fn is_direct_use(node: Node<'_>) -> bool {
    if !matches!(node.kind(), "identifier" | "undefined") {
        return false;
    }
    let Some(parent) = node.parent() else {
        return false;
    };
    match parent.kind() {
        "jsx_expression" => true,
        "call_expression" => {
            parent.child_by_field_name("function") == Some(node)
                && parent
                    .child_by_field_name("arguments")
                    .is_some_and(|args| args.kind() == "arguments")
        }
        _ => false,
    }
}

fn function_scope(node: Node<'_>) -> bool {
    matches!(
        node.kind(),
        "function_declaration"
            | "function_expression"
            | "generator_function_declaration"
            | "generator_function"
            | "arrow_function"
            | "method_definition"
            | "class_static_block"
    )
}

fn enclosing_scope(node: Node<'_>, hoisted: bool) -> Option<Node<'_>> {
    let scope = std::iter::successors(node.parent(), Node::parent).find(|scope| {
        function_scope(*scope)
            || matches!(scope.kind(), "program" | "internal_module" | "module")
            || (!hoisted
                && matches!(
                    scope.kind(),
                    "statement_block" | "switch_body" | "for_statement" | "for_in_statement"
                ))
    })?;
    if hoisted && function_scope(scope) {
        // Body declarations are invisible to parameter initializers and method keys.
        scope.child_by_field_name("body")
    } else {
        Some(scope)
    }
}

fn contains_use(scope: Node<'_>, selected: Node<'_>) -> bool {
    let byte = selected.start_byte();
    if scope.kind() == "method_definition" {
        // A computed method name is evaluated outside its parameter scope.
        ["parameters", "body"].into_iter().any(|field| {
            scope
                .child_by_field_name(field)
                .is_some_and(|node| node.byte_range().contains(&byte))
        })
    } else {
        scope.byte_range().contains(&byte)
    }
}

fn shadows(node: Node<'_>, selected: Node<'_>, import: Node<'_>, source: &str, name: &str) -> bool {
    let (binding, scope) = match node.kind() {
        "variable_declarator" => {
            let hoisted = node
                .parent()
                .is_some_and(|parent| parent.kind() == "variable_declaration");
            (
                node.child_by_field_name("name"),
                enclosing_scope(node, hoisted),
            )
        }
        "assignment_expression" => {
            // The pinned TS grammar models untyped resource declarations as assignments.
            let Some(token) = node.child(0).filter(|child| child.kind() == "using") else {
                return false;
            };
            let binding = node.child_by_field_name("left").filter(|left| {
                source
                    .get(token.end_byte()..left.start_byte())
                    .is_some_and(|gap| !gap.contains(['\n', '\r', '\u{2028}', '\u{2029}']))
            });
            (binding, enclosing_scope(node, false))
        }
        "for_in_statement" => {
            let Some(kind) = node.child_by_field_name("kind") else {
                return false;
            };
            let scope = if kind.kind() == "var" {
                enclosing_scope(node, true)
            } else {
                Some(node)
            };
            (node.child_by_field_name("left"), scope)
        }
        "required_parameter" | "optional_parameter" => (
            node.child_by_field_name("pattern")
                .or_else(|| node.child_by_field_name("name")),
            node.parent().and_then(|list| list.parent()),
        ),
        "catch_clause" | "arrow_function" => (node.child_by_field_name("parameter"), Some(node)),
        "function_expression" | "generator_function" | "class" => {
            (node.child_by_field_name("name"), Some(node))
        }
        "function_declaration"
        | "generator_function_declaration"
        | "function_signature"
        | "class_declaration"
        | "abstract_class_declaration"
        | "enum_declaration"
        | "module"
        | "internal_module" => (
            node.child_by_field_name("name"),
            enclosing_scope(node, false),
        ),
        "import_specifier" => (
            node.child_by_field_name("alias")
                .or_else(|| node.child_by_field_name("name")),
            enclosing_scope(node, false),
        ),
        "import_clause" | "namespace_import" | "import_alias" | "import_require_clause" => (
            node.named_children(&mut node.walk())
                .find(|child| child.kind() == "identifier"),
            enclosing_scope(node, false),
        ),
        _ => return false,
    };
    binding.is_some_and(|binding| {
        binding != import
            && scope.is_some_and(|scope| contains_use(scope, selected))
            && pattern_can_bind(binding, source, name)
    })
}

fn pattern_can_bind(node: Node<'_>, source: &str, name: &str) -> bool {
    let mut pending = vec![node];
    while let Some(node) = pending.pop() {
        let field = match node.kind() {
            "identifier"
            | "type_identifier"
            | "shorthand_property_identifier_pattern"
            | "undefined" => {
                let text = &source[node.byte_range()];
                if text == name || text.contains('\\') {
                    return true;
                }
                continue;
            }
            "assignment_pattern" | "object_assignment_pattern" => "left",
            "pair_pattern" => "value",
            "nested_identifier" => "object",
            "object_pattern" | "array_pattern" | "rest_pattern" => {
                pending.extend(
                    node.named_children(&mut node.walk())
                        .filter(|child| !child.is_extra()),
                );
                continue;
            }
            "this" | "string" => continue,
            _ => return true,
        };
        let Some(child) = node.child_by_field_name(field) else {
            return true;
        };
        pending.push(child);
    }
    false
}
