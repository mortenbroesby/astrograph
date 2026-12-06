use std::{borrow::Cow, collections::HashSet, ops::Range};

use tree_sitter::Node;

use crate::declarations::Dialect;

use super::javascript::{
    class_statement_parent, first_nontrivia, import_key, module_export_name, valid_identifier_name,
    valid_jsx_hyphenated_name,
};

/// Tree-sitter accepts these forms without recovery nodes. Reject them where
/// the previous Oxc declaration parser reported syntax errors.
pub(super) fn valid(
    root: Node<'_>,
    source: &str,
    syntax: Dialect,
    mut comments: Option<&mut Vec<Range<usize>>>,
) -> bool {
    let mut cursor = root.walk();
    let mut needs_module = false;
    let mut labels_need_script = false;
    let mut has_module_syntax = false;
    let mut exported_names = HashSet::new();
    let mut module_before_import = false;
    loop {
        let node = cursor.node();
        if node.kind() == "import_statement" {
            module_before_import = syntax.is_module() || has_module_syntax;
        }
        if syntax.is_unambiguous() && !has_module_syntax {
            has_module_syntax = match node.kind() {
                "import_statement" => {
                    node.parent() == Some(root) && !has_child(node, "import_require_clause")
                }
                "export_statement" => node.parent() == Some(root),
                "meta_property" => has_child(node, "import"),
                _ => false,
            };
        }
        let accepted = match node.kind() {
            "comment" => {
                if let Some(spans) = &mut comments {
                    spans.push(node.byte_range());
                }
                true
            }
            "identifier"
            | "type_identifier"
            | "property_identifier"
            | "private_property_identifier"
            | "shorthand_property_identifier"
            | "shorthand_property_identifier_pattern" => {
                identifier_token_valid(node, source, syntax.is_jsx())
            }
            "statement_identifier" => module_name(node, source)
                .is_some_and(|name| label_allowed(node, &name, &mut labels_need_script)),
            "labeled_statement" => {
                let allowed_name = node
                    .child_by_field_name("label")
                    .is_none_or(|label| source.get(label.byte_range()) != Some("let"));
                allowed_name
                    && node
                        .child_by_field_name("body")
                        .is_none_or(|body| match body.kind() {
                            "class_declaration" => false,
                            "function_declaration" | "generator_function_declaration" => {
                                labelled_function_allowed(body, source)
                            }
                            _ => true,
                        })
            }
            "expression_statement" => statement_head_allowed(node, source, &mut labels_need_script),
            "binary_expression" => node.child_by_field_name("right").is_none_or(|right| {
                !matches!(
                    right.kind(),
                    "assignment_expression" | "augmented_assignment_expression"
                )
            }),
            "arrow_function" if syntax.is_typescript() => {
                valid_typescript_arrow(node, source, syntax.is_jsx())
            }
            "flow_maybe_type" => !source[node.byte_range()].starts_with("??"),
            "existential_type" => false,
            "object_type" | "interface_body" => !has_child(node, "{|") && !has_child(node, "|}"),
            "constraint" => !has_child(node, ":"),
            "ambient_declaration" => !has_child(node, "."),
            "parenthesized_expression" => {
                node.child_by_field_name("type").is_none()
                    && first_nontrivia(node).is_none_or(|value| {
                        !matches!(value.kind(), "function_expression" | "generator_function")
                            || split_async_function(value, source) != Some(true)
                    })
            }
            "literal_type" => first_nontrivia(node)
                .is_none_or(|value| value.kind() != "unary_expression" || !has_child(value, "+")),
            "non_null_expression" => non_null_on_allowed_operand(node),
            "return_statement" => return_allowed(node, syntax.is_commonjs()),
            "throw_statement" => throw_on_same_line(node, source),
            "formal_parameters" => rest_parameter_is_last(node),
            "variable_declarator" => const_has_initializer(node, syntax),
            "import_attribute" | "export_attribute" => unique_import_attributes(node, source),
            "using_declaration" => using_statement_allowed(node, source),
            "assignment_expression" => {
                valid_assignment_target(node)
                    && contextual_using_allowed(node, root, source, syntax)
            }
            "augmented_assignment_expression" => valid_assignment_target(node),
            "update_expression" => valid_update_target(node),
            "await_expression" => {
                recovered_await_using_allowed(node, root, source, syntax)
                    && (!has_same_line_word_operand(node, source, "await")
                        || await_context_allowed(node, syntax, &mut needs_module))
            }
            "for_in_statement" | "for_statement" => {
                !has_child(node, "await") || await_context_allowed(node, syntax, &mut needs_module)
            }
            "yield_expression" => {
                has_child(node, "*")
                    || !has_same_line_word_operand(node, source, "yield")
                    || enclosing_keyword_context(node, "*").unwrap_or(false)
            }
            "method_definition" => accessor_valid(node, syntax),
            "extends_clause" => !has_child(node, ","),
            "method_signature" => method_signature_allowed(node),
            "property_signature" => type_member_modifiers_allowed(node),
            "import_statement" => !syntax.is_typescript() || !has_child(node, "typeof"),
            "export_statement" => {
                (!syntax.is_typescript() || !has_child(node, "typeof"))
                    && node.child_by_field_name("value").is_none_or(|value| {
                        !matches!(value.kind(), "as_expression" | "satisfies_expression")
                            || first_nontrivia(value).is_none_or(|head| {
                                !matches!(
                                    head.kind(),
                                    "class" | "function_expression" | "generator_function"
                                )
                            })
                            || type_operator_rhs_after_newline(value, source)
                                .is_some_and(|rhs| rhs.kind() != "readonly_type")
                    })
                    && !is_direct_type_member(node)
                    && (syntax.is_typescript()
                        || node.parent() != Some(root)
                        || names_in_export_are_unique(node, source, &mut exported_names))
            }
            "export_specifier" => {
                (!syntax.is_typescript() || valid_typescript_specifier(node, source))
                    && valid_module_name_literals(node, source)
                    && valid_local_export_binding(node, source)
            }
            "namespace_export" => valid_module_name_literals(node, source),
            "import_specifier" => {
                (!syntax.is_typescript() || valid_typescript_specifier(node, source))
                    && valid_module_name_literals(node, source)
                    && node
                        .child_by_field_name("alias")
                        .or_else(|| node.child_by_field_name("name"))
                        .is_some_and(|binding| {
                            binding.kind() != "string"
                                && module_name(binding, source)
                                    .is_some_and(|name| !reserved_word(&name))
                        })
            }
            "import_clause" | "namespace_import" => {
                valid_default_or_namespace_import(node, source, module_before_import)
            }
            "jsx_attribute" => nonempty_jsx_attribute(node),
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
                return (!needs_module || has_module_syntax)
                    && (!labels_need_script || !(syntax.is_module() || has_module_syntax));
            }
        }
    }
}

// Call, subscript, division, and arithmetic can use await or yield as a
// script identifier. Restrict this check to same-line word and literal starts.
fn has_same_line_word_operand(node: Node<'_>, source: &str, keyword: &str) -> bool {
    let Some(operand) = node
        .named_children(&mut node.walk())
        .find(|child| !child.is_extra())
    else {
        return false;
    };
    // The pinned parser treats this shape as a resource declaration.
    // contextual_using_allowed checks its using-specific boundaries.
    if keyword == "await"
        && operand.kind() == "assignment_expression"
        && operand
            .child(0)
            .is_some_and(|token| token.kind() == "using")
    {
        return false;
    }
    if source[node.start_byte() + keyword.len()..operand.start_byte()]
        .contains(['\n', '\r', '\u{2028}', '\u{2029}'])
    {
        return false;
    }
    let mut first = operand;
    while let Some(child) = first
        .children(&mut first.walk())
        .find(|child| !child.is_extra())
    {
        first = child;
    }
    let token = &source[first.byte_range()];
    if matches!(token, "of" | "in" | "instanceof" | "as" | "satisfies") {
        return false;
    }
    token.chars().next().is_some_and(|ch| {
        ch.is_alphabetic() || ch.is_ascii_digit() || matches!(ch, '_' | '$' | '\'' | '"')
    })
}

fn await_context_allowed(node: Node<'_>, syntax: Dialect, needs_module: &mut bool) -> bool {
    if enclosing_keyword_context(node, "async").unwrap_or(syntax.is_module()) {
        return true;
    }
    if syntax.is_unambiguous() {
        // The predecessor defers these errors until it knows whether the file
        // has module syntax, even if the expression is inside a sync function.
        *needs_module = true;
        return true;
    }
    false
}

fn enclosing_keyword_context(child: Node<'_>, keyword: &str) -> Option<bool> {
    keyword_context(child, keyword, false)
}

fn keyword_context(mut child: Node<'_>, keyword: &str, namespace_is_sync: bool) -> Option<bool> {
    while let Some(parent) = child.parent() {
        match parent.kind() {
            "internal_module" | "module" if namespace_is_sync => return Some(false),
            "class_static_block" => return Some(keyword == "async"),
            "field_definition" | "public_field_definition"
                if keyword == "*" && parent.child_by_field_name("value") == Some(child) =>
            {
                return Some(false);
            }
            "method_definition" if parent.child_by_field_name("name") == Some(child) => {}
            "arrow_function" if parent.child_by_field_name("parameters") == Some(child) => {
                if keyword == "async" && has_child(parent, "async") {
                    return Some(true);
                }
            }
            "function_declaration"
            | "function_expression"
            | "generator_function"
            | "generator_function_declaration"
            | "arrow_function"
            | "method_definition" => return Some(has_child(parent, keyword)),
            _ => {}
        }
        child = parent;
    }
    None
}

fn has_child(node: Node<'_>, kind: &str) -> bool {
    node.children(&mut node.walk())
        .any(|child| child.kind() == kind)
}

fn is_direct_type_member(node: Node<'_>) -> bool {
    node.parent()
        .is_some_and(|parent| matches!(parent.kind(), "interface_body" | "object_type"))
}

fn method_signature_allowed(node: Node<'_>) -> bool {
    if has_child(node, "readonly") || !type_member_modifiers_allowed(node) {
        return false;
    }
    if node
        .parent()
        .is_some_and(|parent| parent.kind() == "class_body")
    {
        let mut next = node.next_sibling();
        while next.is_some_and(|sibling| sibling.is_extra()) {
            next = next.and_then(|sibling| sibling.next_sibling());
        }
        // Commas can separate type members. The old parser rejects them after
        // class method signatures but accepts some comma-separated class fields.
        return next.is_none_or(|sibling| sibling.kind() != ",");
    }
    true
}

fn type_member_modifiers_allowed(node: Node<'_>) -> bool {
    !is_direct_type_member(node)
        || !node.children(&mut node.walk()).any(|child| {
            matches!(
                child.kind(),
                "accessibility_modifier" | "static" | "override_modifier"
            )
        })
}

fn valid_typescript_arrow(arrow: Node<'_>, source: &str, jsx: bool) -> bool {
    let Some(parameters) = arrow.child_by_field_name("type_parameters") else {
        return true;
    };
    if arrow
        .children(&mut arrow.walk())
        .find(|token| token.kind() == "async")
        .is_some_and(|token| {
            source[token.end_byte()..parameters.start_byte()]
                .contains(['\n', '\r', '\u{2028}', '\u{2029}'])
        })
    {
        return false;
    }
    if !jsx || has_child(parameters, ",") {
        return true;
    }
    // A single unconstrained generic parameter with no comma or default
    // remains ambiguous with a JSX opening tag in the predecessor parser.
    first_nontrivia(parameters).is_some_and(|parameter| {
        parameter.child_by_field_name("constraint").is_some()
            || parameter.child_by_field_name("value").is_some()
    })
}

fn non_null_on_allowed_operand(node: Node<'_>) -> bool {
    first_nontrivia(node)
        .filter(|value| value.kind() == "update_expression")
        .and_then(|update| {
            update
                .child_by_field_name("operator")
                .zip(update.child_by_field_name("argument"))
        })
        .is_none_or(|(operator, argument)| operator.start_byte() < argument.start_byte())
}

fn statement_head_allowed(
    statement: Node<'_>,
    source: &str,
    labels_need_script: &mut bool,
) -> bool {
    let Some(mut head) = first_nontrivia(statement) else {
        return true;
    };
    let mut wrapper = statement;
    loop {
        match head.kind() {
            "object" => {
                return block_compatible_object(head, source, labels_need_script)
                    && valid_after_statement_head(wrapper, source);
            }
            "object_pattern" => return wrapper.kind() != "assignment_expression",
            "function_expression" | "generator_function" => {
                return head.child_by_field_name("name").is_some()
                    && valid_after_statement_head(wrapper, source);
            }
            "class" => {
                return statement.parent().is_some_and(class_statement_parent)
                    && valid_after_statement_head(wrapper, source);
            }
            _ => {}
        }
        let Some(child) =
            first_nontrivia(head).filter(|child| child.start_byte() == head.start_byte())
        else {
            return true;
        };
        // The leftmost expression alone can conflict with statement syntax.
        // A parenthesis or unary prefix changes its starting byte.
        wrapper = head;
        head = child;
    }
}

fn label_allowed(node: Node<'_>, name: &str, labels_need_script: &mut bool) -> bool {
    match name {
        // TypeScript namespaces start a fresh synchronous label context.
        "await" => match keyword_context(node, "async", true) {
            Some(async_context) => !async_context,
            None => {
                *labels_need_script = true;
                true
            }
        },
        "yield" => !enclosing_keyword_context(node, "*").unwrap_or(false),
        _ => valid_identifier_name(name) && !reserved_word(name),
    }
}

fn valid_update_target(update: Node<'_>) -> bool {
    let Some(argument) = update.child_by_field_name("argument") else {
        return false;
    };
    if let Some(assertion) = update.parent().filter(|parent| {
        parent.kind() == "non_null_expression"
            && update
                .child_by_field_name("operator")
                .is_some_and(|operator| operator.start_byte() < argument.start_byte())
    }) {
        // The TS CST can attach `!` and its following accesses outside a
        // prefix update, although they belong to the update operand.
        let mut target = assertion;
        let mut accessed = false;
        let mut optional = assignment_chain_is_optional(argument);
        while let Some(parent) = target
            .parent()
            .filter(|parent| assignment_chain_receiver(*parent) == Some(target))
        {
            optional |= has_child(parent, "?.") || has_child(parent, "optional_chain");
            accessed |= parent.kind() != "non_null_expression";
            target = parent;
        }
        if accessed {
            return !optional
                && simple_target(target).is_some_and(|target| {
                    matches!(target.kind(), "member_expression" | "subscript_expression")
                });
        }
    }
    simple_target(argument).is_some_and(|target| match target.kind() {
        "identifier" | "undefined" => true,
        "yield_expression" => {
            first_nontrivia(target).is_none()
                && !enclosing_keyword_context(target, "*").unwrap_or(false)
        }
        "member_expression" | "subscript_expression" => !assignment_chain_is_optional(target),
        _ => false,
    })
}

fn valid_assignment_target(assignment: Node<'_>) -> bool {
    let Some(target) = assignment.child_by_field_name("left") else {
        return true;
    };
    match target.kind() {
        "member_expression" | "subscript_expression" => !assignment_chain_is_optional(target),
        "parenthesized_expression" => {
            simple_target(target).is_some_and(|inner| match inner.kind() {
                "identifier" => true,
                "member_expression" | "subscript_expression" => {
                    !assignment_chain_is_optional(inner)
                }
                _ => false,
            })
        }
        _ => true,
    }
}

fn simple_target(mut target: Node<'_>) -> Option<Node<'_>> {
    loop {
        target = match target.kind() {
            "parenthesized_expression"
            | "as_expression"
            | "satisfies_expression"
            | "non_null_expression" => first_nontrivia(target)?,
            "type_assertion" => {
                let mut cursor = target.walk();
                target
                    .named_children(&mut cursor)
                    .filter(|child| !child.is_extra())
                    .last()?
            }
            _ => return Some(target),
        };
    }
}

fn assignment_chain_is_optional(mut node: Node<'_>) -> bool {
    loop {
        if has_child(node, "?.") || has_child(node, "optional_chain") {
            return true;
        }
        let Some(receiver) = assignment_chain_receiver(node) else {
            return false;
        };
        node = receiver;
    }
}

fn assignment_chain_receiver(node: Node<'_>) -> Option<Node<'_>> {
    match node.kind() {
        "member_expression" | "subscript_expression" => node.child_by_field_name("object"),
        "call_expression" => node.child_by_field_name("function"),
        "non_null_expression" => first_nontrivia(node),
        _ => None,
    }
}

fn valid_after_statement_head(wrapper: Node<'_>, source: &str) -> bool {
    match wrapper.kind() {
        "member_expression"
        | "assignment_expression"
        | "augmented_assignment_expression"
        | "sequence_expression"
        | "ternary_expression" => false,
        "binary_expression" => wrapper
            .child_by_field_name("operator")
            .is_none_or(|operator| operator.kind() != "instanceof"),
        "as_expression" | "satisfies_expression" => {
            type_operator_rhs_after_newline(wrapper, source)
                .is_some_and(|rhs| rhs.kind() != "readonly_type")
        }
        "call_expression" => {
            !has_child(wrapper, "optional_chain")
                && !has_child(wrapper, "?.")
                && wrapper
                    .child_by_field_name("arguments")
                    .is_none_or(|arguments| {
                        arguments.kind() != "arguments" || first_nontrivia(arguments).is_some()
                    })
        }
        _ => true,
    }
}

pub(super) fn type_operator_rhs_after_newline<'tree>(
    expression: Node<'tree>,
    source: &str,
) -> Option<Node<'tree>> {
    let keyword = match expression.kind() {
        "as_expression" => "as",
        "satisfies_expression" => "satisfies",
        _ => return None,
    };
    let token = expression
        .children(&mut expression.walk())
        .find(|token| token.kind() == keyword)?;
    let mut next = token.next_sibling()?;
    while next.is_extra() {
        next = next.next_sibling()?;
    }
    // A line break lets the contextual word end its own expression statement.
    source[token.end_byte()..next.start_byte()]
        .contains(['\n', '\r', '\u{2028}', '\u{2029}'])
        .then_some(next)
}

fn block_compatible_object(
    mut object: Node<'_>,
    source: &str,
    labels_need_script: &mut bool,
) -> bool {
    loop {
        let mut last_body_token = object
            .child(object.child_count().saturating_sub(1))
            .and_then(|closing| closing.prev_sibling());
        while last_body_token.is_some_and(|child| child.is_extra()) {
            last_body_token = last_body_token.and_then(|child| child.prev_sibling());
        }
        if last_body_token.is_some_and(|child| child.kind() == ",") {
            return false;
        }
        let mut cursor = object.walk();
        let mut members = object
            .named_children(&mut cursor)
            .filter(|child| !child.is_extra())
            .peekable();
        let Some(first) = members.next() else {
            return true;
        };
        let has_tail = members.peek().is_some();
        if !members.all(|member| member.kind() == "shorthand_property_identifier") {
            return false;
        }
        match first.kind() {
            "shorthand_property_identifier" => return true,
            "method_definition" => return !has_tail && block_compatible_method(first, source),
            "pair" => {
                let key_allowed = first.child_by_field_name("key").is_some_and(|key| {
                    key.kind() == "property_identifier"
                        && source.get(key.byte_range()) != Some("let")
                        && module_name(key, source)
                            .is_some_and(|name| label_allowed(key, &name, labels_need_script))
                });
                if !key_allowed {
                    return false;
                }
                let Some(value) = first.child_by_field_name("value") else {
                    return false;
                };
                match value.kind() {
                    "object" if !has_tail => object = value,
                    "object" => return false,
                    "function_expression" | "generator_function" => {
                        return !has_tail
                            && value.child_by_field_name("name").is_some()
                            && labelled_function_allowed(value, source);
                    }
                    "class" => return false,
                    _ => return true,
                }
            }
            _ => return false,
        }
    }
}

fn labelled_function_allowed(function: Node<'_>, source: &str) -> bool {
    // Inside a block, a separated async identifier can end the labelled
    // statement, followed by a standalone declaration.
    split_async_function(function, source).unwrap_or(!matches!(
        function.kind(),
        "generator_function" | "generator_function_declaration"
    ))
}

fn split_async_function(function: Node<'_>, source: &str) -> Option<bool> {
    let mut cursor = function.walk();
    let mut tokens = function
        .children(&mut cursor)
        .filter(|token| !token.is_extra());
    let prefix = tokens.next().filter(|token| token.kind() == "async")?;
    Some(
        tokens
            .find(|token| token.kind() == "function")
            .is_some_and(|keyword| {
                source[prefix.end_byte()..keyword.start_byte()]
                    .contains(['\n', '\r', '\u{2028}', '\u{2029}'])
            }),
    )
}

fn block_compatible_method(method: Node<'_>, source: &str) -> bool {
    let Some(name) = method.child_by_field_name("name") else {
        return false;
    };
    if name.start_byte() == method.start_byte()
        && matches!(
            &source[name.byte_range()],
            "if" | "for" | "while" | "switch" | "with"
        )
    {
        return true;
    }
    let line_terminators = ['\n', '\r', '\u{2028}', '\u{2029}'];
    let unprefixed_or_separated = name.start_byte() == method.start_byte()
        || (method
            .child(0)
            .is_some_and(|token| matches!(token.kind(), "async" | "get" | "set"))
            && source[method.start_byte()..name.start_byte()].contains(line_terminators));
    unprefixed_or_separated
        && method
            .child_by_field_name("parameters")
            .zip(method.child_by_field_name("body"))
            .is_some_and(|(params, body)| {
                source[params.end_byte()..body.start_byte()].contains(line_terminators)
            })
}

fn identifier_token_valid(node: Node<'_>, source: &str, jsx: bool) -> bool {
    let raw = &source[node.byte_range()];
    let name = raw.strip_prefix('#').unwrap_or(raw);
    if jsx && name.contains('-') && is_jsx_name(node) {
        return valid_jsx_hyphenated_name(name);
    }
    valid_identifier_name(name)
}

fn is_jsx_name(mut node: Node<'_>) -> bool {
    while let Some(parent) = node.parent() {
        match parent.kind() {
            "jsx_opening_element" | "jsx_closing_element" | "jsx_self_closing_element" => {
                return parent.child_by_field_name("name") == Some(node);
            }
            "jsx_attribute" => return parent.named_child(0) == Some(node),
            "jsx_namespace_name" | "member_expression" => node = parent,
            _ => return false,
        }
    }
    false
}

fn module_name<'s>(node: Node<'_>, source: &'s str) -> Option<Cow<'s, str>> {
    let raw = &source[node.byte_range()];
    if node.kind() == "string" {
        module_export_name(&raw[1..raw.len() - 1], true)
    } else {
        module_export_name(raw, false)
    }
}

fn valid_module_name_literals(node: Node<'_>, source: &str) -> bool {
    node.named_children(&mut node.walk())
        .filter(|child| child.kind() == "string")
        .all(|child| module_name(child, source).is_some())
}

fn valid_default_or_namespace_import(node: Node<'_>, source: &str, in_module: bool) -> bool {
    node.named_children(&mut node.walk())
        .find(|child| child.kind() == "identifier")
        .is_none_or(|binding| {
            module_name(binding, source).is_some_and(|name| match name.as_ref() {
                "await" => !enclosing_keyword_context(node, "async").unwrap_or(in_module),
                "yield" => !enclosing_keyword_context(node, "*").unwrap_or(false),
                _ => !reserved_word(&name),
            })
        })
}

fn valid_typescript_specifier(node: Node<'_>, source: &str) -> bool {
    let Some(name) = node.child_by_field_name("name") else {
        return false;
    };
    let inline_type = has_child(node, "type");
    if node
        .children(&mut node.walk())
        .any(|child| child.kind() == "as" && source[child.byte_range()].contains('\\'))
        && !(source.get(name.byte_range()) == Some("type")
            || (inline_type && module_name(name, source).is_some_and(|name| name == "as")))
    {
        // Only the contextual type/as disambiguation consumes an escaped
        // separator as a name token. An ordinary alias uses the as keyword.
        return false;
    }
    if inline_type {
        let clause = node.parent().and_then(|list| list.parent());
        let statement = if node.kind() == "import_specifier" {
            clause.and_then(|clause| clause.parent())
        } else {
            clause
        };
        return statement.is_none_or(|parent| !has_child(parent, "type"));
    }
    // Oxc treats an escaped leading contextual type token as a syntax error.
    // In a quoted name or a non-leading alias, the same decoded text is legal.
    !node.child_by_field_name("name").is_some_and(|name| {
        name.kind() == "identifier"
            && name.start_byte() == node.start_byte()
            && source[name.byte_range()].contains('\\')
            && module_name(name, source).is_some_and(|name| name == "type")
    })
}

fn valid_local_export_binding(specifier: Node<'_>, source: &str) -> bool {
    let Some(export) = specifier.parent().and_then(|clause| clause.parent()) else {
        return true;
    };
    if export.kind() != "export_statement" || export.child_by_field_name("source").is_some() {
        return true;
    }
    specifier
        .child_by_field_name("name")
        .is_some_and(|binding| {
            binding.kind() != "string"
                && module_name(binding, source).is_some_and(|name| !reserved_export_binding(&name))
        })
}

// Only the local side is checked for reserved words. TypeScript skips
// duplicate export checks but rejects these local names too.
fn reserved_export_binding(name: &str) -> bool {
    reserved_word(name)
        || matches!(
            name,
            "implements" | "interface" | "package" | "private" | "protected" | "public" | "static"
        )
}

#[rustfmt::skip]
fn reserved_word(name: &str) -> bool {
    matches!(
        name,
        "await" | "break" | "case" | "catch" | "class" | "const" | "continue"
        | "debugger" | "default" | "delete" | "do" | "else" | "enum" | "export"
        | "extends" | "false" | "finally" | "for" | "function" | "if" | "import"
        | "in" | "instanceof" | "new" | "null" | "return" | "super" | "switch"
        | "this" | "throw" | "true" | "try" | "typeof" | "var" | "void" | "while"
        | "with" | "yield"
    )
}

fn names_in_export_are_unique<'s>(
    export: Node<'_>,
    source: &'s str,
    names: &mut HashSet<Cow<'s, str>>,
) -> bool {
    let mut insert = |node| module_name(node, source).is_some_and(|name| names.insert(name));
    for child in export.children(&mut export.walk()) {
        match child.kind() {
            "default" => return insert(child),
            "export_clause" => {
                return child
                    .named_children(&mut child.walk())
                    .filter(|specifier| specifier.kind() == "export_specifier")
                    .all(|specifier| {
                        specifier
                            .child_by_field_name("alias")
                            .or_else(|| specifier.child_by_field_name("name"))
                            .is_some_and(&mut insert)
                    });
            }
            "namespace_export" => {
                return child
                    .children(&mut child.walk())
                    .find(|token| matches!(token.kind(), "identifier" | "default" | "string"))
                    .is_some_and(&mut insert);
            }
            _ => {}
        }
    }
    let Some(declaration) = export.child_by_field_name("declaration") else {
        // Bare export * has no explicit public name.
        return true;
    };
    if let Some(name) = declaration.child_by_field_name("name") {
        return insert(name);
    }
    let mut bindings: Vec<_> = declaration
        .named_children(&mut declaration.walk())
        .filter(|child| child.kind() == "variable_declarator")
        .filter_map(|child| child.child_by_field_name("name"))
        .collect();
    while let Some(pattern) = bindings.pop() {
        match pattern.kind() {
            "identifier" | "shorthand_property_identifier_pattern" => {
                if !insert(pattern) {
                    return false;
                }
            }
            "array_pattern" | "object_pattern" | "rest_pattern" => {
                bindings.extend(
                    pattern
                        .named_children(&mut pattern.walk())
                        .filter(|child| !child.is_extra()),
                );
            }
            "pair_pattern" => bindings.extend(pattern.child_by_field_name("value")),
            "assignment_pattern" | "object_assignment_pattern" => {
                bindings.extend(pattern.child_by_field_name("left"));
            }
            _ => {}
        }
    }
    true
}

fn nonempty_jsx_attribute(node: Node<'_>) -> bool {
    node.named_children(&mut node.walk())
        .find(|child| child.kind() == "jsx_expression")
        .is_none_or(|value| {
            value
                .named_children(&mut value.walk())
                .any(|child| !child.is_extra())
        })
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
    let mut tokens = node.walk();
    let using = node
        .children_by_field_name("kind", &mut tokens)
        .find(|token| token.kind() == "using");
    let mut cursor = node.walk();
    let mut bindings = node
        .named_children(&mut cursor)
        .filter(|child| child.kind() == "variable_declarator");
    let Some((using, first)) = using.zip(bindings.next()) else {
        return false;
    };
    // A line terminator permits the contextual word to stand on its own.
    if source[using.end_byte()..first.start_byte()].contains(['\n', '\r', '\u{2028}', '\u{2029}']) {
        return true;
    }
    !unbraced
        && std::iter::once(first)
            .chain(bindings)
            .all(|binding| binding.child_by_field_name("value").is_some())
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

fn const_has_initializer(node: Node<'_>, syntax: Dialect) -> bool {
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

fn contextual_using_allowed(node: Node<'_>, root: Node<'_>, source: &str, syntax: Dialect) -> bool {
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
    let mut remaining_initialized = true;
    if let Some(sequence) = expression
        .parent()
        .filter(|parent| parent.kind() == "sequence_expression")
    {
        let mut cursor = sequence.walk();
        let mut declarators = sequence
            .named_children(&mut cursor)
            .filter(|child| !child.is_extra());
        if declarators.next() != Some(expression) {
            return false;
        }
        remaining_initialized = declarators.all(|declarator| {
            declarator.kind() == "assignment_expression"
                && declarator.child_by_field_name("right").is_some()
        });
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
    remaining_initialized
        && statement
            .parent()
            .is_some_and(|parent| matches!(parent.kind(), "program" | "statement_block"))
}

fn recovered_await_using_allowed(
    node: Node<'_>,
    root: Node<'_>,
    source: &str,
    syntax: Dialect,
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

fn await_expression_allowed(statement: Node<'_>, root: Node<'_>, syntax: Dialect) -> bool {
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

fn accessor_valid(node: Node<'_>, source_type: Dialect) -> bool {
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
            let syntax = Dialect::from_path(std::path::Path::new(path)).unwrap();
            let arena = oxc_allocator::Allocator::default();
            let baseline_syntax = oxc_span::SourceType::from_path(path).unwrap();
            let baseline = oxc_parser::Parser::new(&arena, source, baseline_syntax).parse();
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
            assert_eq!(
                valid(root, source, syntax, None),
                expected,
                "{path}: {source}"
            );
        }
    }
}
