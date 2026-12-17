//! Prove that one direct call or JSX expression refers to the selected import.
use crate::source_range::ByteSpan;
use std::collections::HashMap;
use tree_sitter::Node;

pub(super) fn unique_use(
    root: Node<'_>,
    import: Node<'_>,
    source: &str,
    name: &str,
    line: usize,
) -> Option<ByteSpan> {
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
    if unproven_scope(root, selected, source)
        || nodes(root).any(|node| shadows(node, selected, import, source, name))
    {
        return None;
    }
    Some(ByteSpan::new(
        selected.start_byte().try_into().ok()?,
        selected.end_byte().try_into().ok()?,
    ))
}

pub(crate) fn nodes(root: Node<'_>) -> impl Iterator<Item = Node<'_>> {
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

pub(crate) fn function_scope(node: Node<'_>) -> bool {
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

fn is_enclosing_scope(node: Node<'_>, hoisted: bool) -> bool {
    function_scope(node)
        || matches!(node.kind(), "program" | "internal_module" | "module")
        || (!hoisted
            && matches!(
                node.kind(),
                "statement_block" | "switch_body" | "for_statement" | "for_in_statement"
            ))
}

fn scope_body(scope: Node<'_>, hoisted: bool) -> Option<Node<'_>> {
    if hoisted && function_scope(scope) {
        // Body declarations are invisible to parameter initializers and method keys.
        scope.child_by_field_name("body")
    } else {
        Some(scope)
    }
}

fn enclosing_scope(node: Node<'_>, hoisted: bool) -> Option<Node<'_>> {
    std::iter::successors(node.parent(), Node::parent)
        .find(|scope| is_enclosing_scope(*scope, hoisted))
        .and_then(|scope| scope_body(scope, hoisted))
}

fn is_namespace(node: Node<'_>) -> bool {
    matches!(node.kind(), "internal_module" | "module")
}

fn namespace_name<'source>(node: Node<'_>, source: &'source str) -> Option<&'source str> {
    let mut name = node.child_by_field_name("name")?;
    while matches!(name.kind(), "nested_identifier" | "member_expression") {
        name = name.child_by_field_name("object")?;
    }
    (name.kind() == "identifier").then(|| &source[name.byte_range()])
}

fn namespace_can_merge(root: Node<'_>, namespace: Node<'_>, source: &str) -> bool {
    let Some(name) = namespace_name(namespace, source) else {
        return true;
    };
    // Equal namespace roots in this scope can share exported value bindings.
    let owner = enclosing_scope(namespace, false);
    nodes(root).any(|node| {
        node != namespace
            && is_namespace(node)
            && enclosing_scope(node, false) == owner
            && namespace_name(node, source)
                .is_some_and(|other| other == name || other.contains('\\') || name.contains('\\'))
    })
}

fn contains_use(scope: Node<'_>, selected: Node<'_>) -> bool {
    let byte = selected.start_byte();
    if scope.kind() == "method_definition" {
        // Method keys and parameter decorators are evaluated outside the parameter scope.
        let parameter_decorator = std::iter::successors(selected.parent(), Node::parent)
            .take_while(|node| *node != scope)
            .any(|node| {
                node.kind() == "decorator"
                    && node.parent().is_some_and(|param| {
                        matches!(param.kind(), "required_parameter" | "optional_parameter")
                            && param.parent().and_then(|list| list.parent()) == Some(scope)
                    })
            });
        !parameter_decorator
            && ["parameters", "body"].into_iter().any(|field| {
                scope
                    .child_by_field_name(field)
                    .is_some_and(|node| node.byte_range().contains(&byte))
            })
    } else {
        scope.byte_range().contains(&byte)
    }
}

fn unproven_scope(root: Node<'_>, selected: Node<'_>, source: &str) -> bool {
    std::iter::successors(selected.parent(), Node::parent).any(|node| {
        matches!(node.kind(), "with_statement" | "enum_body")
            || (is_namespace(node) && namespace_can_merge(root, node, source))
    })
}

fn shadows(node: Node<'_>, selected: Node<'_>, import: Node<'_>, source: &str, name: &str) -> bool {
    binding_scope(node, source).is_some_and(|(binding, scope)| {
        binding != import
            && contains_use(scope, selected)
            && pattern_can_name(binding, source, name, false)
    })
}

fn binding_scope<'tree>(node: Node<'tree>, source: &str) -> Option<(Node<'tree>, Node<'tree>)> {
    binding_scope_with(node, source, |hoisted| enclosing_scope(node, hoisted))
}

fn binding_scope_with<'tree>(
    node: Node<'tree>,
    source: &str,
    scope_for: impl Fn(bool) -> Option<Node<'tree>>,
) -> Option<(Node<'tree>, Node<'tree>)> {
    let (binding, scope) = match node.kind() {
        "variable_declarator" => {
            let hoisted = node
                .parent()
                .is_some_and(|parent| parent.kind() == "variable_declaration");
            (node.child_by_field_name("name"), scope_for(hoisted))
        }
        "assignment_expression" => {
            // The pinned TS grammar models untyped resource declarations as assignments.
            let token = node.child(0).filter(|child| child.kind() == "using")?;
            let binding = node.child_by_field_name("left").filter(|left| {
                source
                    .get(token.end_byte()..left.start_byte())
                    .is_some_and(|gap| !gap.contains(['\n', '\r', '\u{2028}', '\u{2029}']))
            });
            (binding, scope_for(false))
        }
        "for_in_statement" => {
            let kind = node.child_by_field_name("kind")?;
            let scope = if kind.kind() == "var" {
                scope_for(true)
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
        | "internal_module" => (node.child_by_field_name("name"), scope_for(false)),
        "import_specifier" => (
            node.child_by_field_name("alias")
                .or_else(|| node.child_by_field_name("name")),
            scope_for(false),
        ),
        "import_clause" | "namespace_import" | "import_alias" | "import_require_clause" => (
            node.named_children(&mut node.walk())
                .find(|child| child.kind() == "identifier"),
            scope_for(false),
        ),
        _ => return None,
    };
    Some((binding?, scope?))
}

fn pattern_can_name(node: Node<'_>, source: &str, name: &str, assignment: bool) -> bool {
    let mut pending = vec![node];
    while let Some(node) = pending.pop() {
        let field = match node.kind() {
            "identifier"
            | "type_identifier"
            | "shorthand_property_identifier_pattern"
            | "shorthand_property_identifier"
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
            "object" | "array" | "spread_element" if assignment => {
                pending.extend(
                    node.named_children(&mut node.walk())
                        .filter(|child| !child.is_extra()),
                );
                continue;
            }
            "pair" if assignment => "value",
            "member_expression" | "subscript_expression" if assignment => continue,
            "this" | "string" => continue,
            _ => {
                let Some(inner) = assignment.then(|| wrapped_expression(node)).flatten() else {
                    return true;
                };
                pending.push(inner);
                continue;
            }
        };
        let Some(child) = node.child_by_field_name(field) else {
            return true;
        };
        pending.push(child);
    }
    false
}

pub(crate) fn wrapped_expression(node: Node<'_>) -> Option<Node<'_>> {
    let mut cursor = node.walk();
    let mut children = node
        .named_children(&mut cursor)
        .filter(|child| !child.is_extra());
    match node.kind() {
        "parenthesized_expression"
        | "non_null_expression"
        | "as_expression"
        | "satisfies_expression" => children.next(),
        "type_assertion" => children.find(|child| child.kind() != "type_arguments"),
        _ => None,
    }
}

// A scope with multiple matching declarations is not a unique source binding.
fn binding_owners<'tree>(
    root: Node<'tree>,
    source: &str,
    name: &str,
) -> HashMap<usize, Option<Node<'tree>>> {
    let mut owners = HashMap::new();
    for node in nodes(root) {
        if let Some((binding, scope)) = binding_scope(node, source)
            && pattern_can_name(binding, source, name, false)
        {
            owners
                .entry(scope.id())
                .and_modify(|owner| *owner = None)
                .or_insert(Some(node));
        }
    }
    owners
}

fn visible_binding<'tree>(
    root: Node<'tree>,
    reference: Node<'tree>,
    source: &str,
    owners: &HashMap<usize, Option<Node<'tree>>>,
) -> Option<Node<'tree>> {
    if unproven_scope(root, reference, source) {
        return None;
    }
    std::iter::successors(Some(reference), Node::parent)
        .find_map(|scope| {
            contains_use(scope, reference)
                .then(|| owners.get(&scope.id()))
                .flatten()
        })
        .copied()
        .flatten()
}

/// Resolve an identifier to the closest proven binding owner in this file.
pub(crate) fn binding_at<'tree>(
    root: Node<'tree>,
    reference: Node<'tree>,
    source: &str,
    name: &str,
) -> Option<Node<'tree>> {
    visible_binding(root, reference, source, &binding_owners(root, source, name))
}

/// Binding facts shared by caller and reference queries on one checked tree.
pub(crate) struct BindingIndex<'tree, 'src> {
    source: &'src str,
    owners: HashMap<usize, HashMap<std::borrow::Cow<'src, str>, Option<Node<'tree>>>>,
    declarations: std::collections::HashSet<usize>,
    declaration_scopes: HashMap<usize, usize>,
    ambiguous_namespaces: std::collections::HashSet<usize>,
}

pub(crate) fn identifier_name(raw: &str) -> Option<std::borrow::Cow<'_, str>> {
    if !raw.contains('\\') {
        return Some(std::borrow::Cow::Borrowed(raw));
    }
    let quoted = format!("\"{raw}\"");
    crate::declarations::module_specifier(&quoted)
        .map(|name| std::borrow::Cow::Owned(name.into_owned()))
}

pub(crate) fn pattern_leaves(pattern: Node<'_>) -> impl Iterator<Item = Node<'_>> {
    let mut pending = vec![pattern];
    std::iter::from_fn(move || {
        while let Some(node) = pending.pop() {
            let field = match node.kind() {
                "identifier"
                | "undefined"
                | "type_identifier"
                | "shorthand_property_identifier_pattern" => return Some(node),
                "assignment_pattern" | "object_assignment_pattern" => "left",
                "pair_pattern" => "value",
                "required_parameter" | "optional_parameter" => "pattern",
                "object_pattern" | "array_pattern" | "rest_pattern" | "formal_parameters" => {
                    pending.extend(node.named_children(&mut node.walk()));
                    continue;
                }
                _ => continue,
            };
            pending.extend(node.child_by_field_name(field));
        }
        None
    })
}

fn is_var_declaration(node: Node<'_>) -> bool {
    match node.kind() {
        "variable_declarator" => node
            .parent()
            .is_some_and(|parent| parent.kind() == "variable_declaration"),
        "for_in_statement" => node
            .child_by_field_name("kind")
            .is_some_and(|kind| kind.kind() == "var"),
        _ => false,
    }
}

fn is_named_function(node: Node<'_>) -> bool {
    matches!(
        node.kind(),
        "function_declaration" | "generator_function_declaration"
    )
}

impl<'tree, 'src> BindingIndex<'tree, 'src> {
    pub(crate) fn new(tree_nodes: &[Node<'tree>], source: &'src str) -> Self {
        let mut index = Self {
            source,
            owners: HashMap::new(),
            declarations: std::collections::HashSet::new(),
            declaration_scopes: HashMap::new(),
            ambiguous_namespaces: std::collections::HashSet::new(),
        };
        let mut namespaces = HashMap::new();
        let mut signatures = None;
        // Preorder guarantees that the parent's nearest scopes are known.
        // Compute both scope modes once rather than walking ancestors per declaration.
        let mut scopes = HashMap::new();
        for &node in tree_nodes {
            let outer = node.parent().map_or([None; 2], |parent| {
                let inherited = scopes.get(&parent.id()).copied().unwrap_or([None; 2]);
                [false, true].map(|hoisted| {
                    if is_enclosing_scope(parent, hoisted) {
                        Some(parent)
                    } else {
                        inherited[usize::from(hoisted)]
                    }
                })
            });
            scopes.insert(node.id(), outer);
            let scope_for =
                |hoisted| outer[usize::from(hoisted)].and_then(|scope| scope_body(scope, hoisted));
            if is_namespace(node)
                && let (Some(scope), Some(name)) = (
                    scope_for(false),
                    namespace_name(node, source).and_then(identifier_name),
                )
                && let Some(previous) = namespaces.insert((scope.id(), name), node.id())
            {
                index.ambiguous_namespaces.extend([previous, node.id()]);
            }
            // JS supplies bare parameter patterns, unlike the wrappers in TS.
            let bare_parameter = node
                .parent()
                .filter(|parent| parent.kind() == "formal_parameters")
                .and_then(|list| list.parent())
                .filter(|_| !matches!(node.kind(), "required_parameter" | "optional_parameter"));
            let Some((pattern, scope)) = bare_parameter
                .map(|scope| (node, scope))
                .or_else(|| binding_scope_with(node, source, scope_for))
            else {
                continue;
            };
            for leaf in pattern_leaves(pattern) {
                let Some(name) = source.get(leaf.byte_range()).and_then(identifier_name) else {
                    continue;
                };
                index.declarations.insert(leaf.id());
                // Signatures remain declaration tokens, never lexical reads.
                if node.kind() == "function_signature"
                    && scope.kind() == "program"
                    && signatures
                        .get_or_insert_with(|| {
                            crate::declarations::overloads::signatures(scope, source)
                        })
                        .contains(&leaf.start_byte())
                {
                    continue;
                }
                index.declaration_scopes.insert(node.id(), scope.id());
                index
                    .owners
                    .entry(scope.id())
                    .or_default()
                    .entry(name)
                    .and_modify(|previous| {
                        *previous = previous.and_then(|owner| {
                            // Hoisted var and function declarations can name the
                            // same binding. Writes are assessed separately.
                            match (is_var_declaration(owner), is_var_declaration(node)) {
                                (true, false) if is_named_function(node) => Some(node),
                                (false, true) if is_named_function(owner) => Some(owner),
                                (true, true) => Some(owner),
                                _ => None,
                            }
                        });
                    })
                    .or_insert(Some(node));
            }
        }
        index
    }

    pub(crate) fn name(&self, node: Node<'_>) -> Option<std::borrow::Cow<'src, str>> {
        identifier_name(self.source.get(node.byte_range())?)
    }

    pub(crate) fn is_declaration(&self, node: Node<'_>) -> bool {
        self.declarations.contains(&node.id())
    }

    pub(crate) fn at(
        &self,
        reference: Node<'tree>,
        name: &str,
        mut visit_scope: impl FnMut() -> Result<(), &'static str>,
    ) -> Result<Option<Node<'tree>>, &'static str> {
        for scope in std::iter::successors(Some(reference), Node::parent) {
            visit_scope()?;
            if matches!(scope.kind(), "enum_body" | "with_statement")
                || self.ambiguous_namespaces.contains(&scope.id())
            {
                return Ok(None);
            }
            if let Some(owner) = self
                .owners
                .get(&scope.id())
                .and_then(|names| names.get(name))
                && contains_use(scope, reference)
            {
                return Ok(*owner);
            }
        }
        Ok(None)
    }

    pub(crate) fn declared_as(&self, node: Node<'tree>, name: &str) -> Option<Node<'tree>> {
        let scope = self.declaration_scopes.get(&node.id())?;
        self.owners.get(scope)?.get(name).copied().flatten()
    }
}

pub(crate) fn assignment_target(node: Node<'_>) -> Option<Node<'_>> {
    match node.kind() {
        "assignment_expression" | "augmented_assignment_expression" => {
            node.child_by_field_name("left")
        }
        "update_expression" => node.child_by_field_name("argument"),
        "for_in_statement" if node.child_by_field_name("kind").is_none() => {
            node.child_by_field_name("left")
        }
        _ => None,
    }
}

fn possible_direct_eval(node: Node<'_>, source: &str) -> bool {
    if node.kind() != "call_expression"
        || node
            .child_by_field_name("arguments")
            .is_none_or(|args| args.kind() != "arguments")
        || node
            .children(&mut node.walk())
            .any(|child| matches!(child.kind(), "?." | "optional_chain"))
    {
        return false;
    }
    let Some(mut callee) = node.child_by_field_name("function") else {
        return false;
    };
    while let Some(inner) = wrapped_expression(callee) {
        callee = inner;
    }
    callee.kind() == "identifier" && {
        let text = &source[callee.byte_range()];
        text == "eval" || text.contains('\\')
    }
}

pub(crate) fn binding_is_unwritten(
    root: Node<'_>,
    declaration: Node<'_>,
    source: &str,
    name: &str,
) -> bool {
    let Some((binding, scope)) = binding_scope(declaration, source) else {
        return false;
    };
    let owners = binding_owners(root, source, name);
    if source.get(binding.byte_range()) != Some(name)
        || visible_binding(root, binding, source, &owners) != Some(declaration)
    {
        return false;
    }
    !nodes(root).any(|node| {
        contains_use(scope, node)
            && (assignment_target(node)
                .is_some_and(|target| pattern_can_name(target, source, name, true))
                || possible_direct_eval(node, source))
            && visible_binding(root, node, source, &owners)
                .is_none_or(|written| written == declaration)
    })
}
