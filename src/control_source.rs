//! Source-derived handler evidence with no retained state or inferred runtime effects.
use crate::{
    local_import::{
        self,
        use_site::{
            assignment_target, binding_at, binding_is_unwritten, function_scope, nodes,
            wrapped_expression,
        },
    },
    search,
};
use serde_json::{Value, json};
use std::{ops::Range, path::Path};
use tree_sitter::Node;

pub(crate) fn enabled() -> bool {
    std::env::var_os("ASTROGRAPH_CONTROL_SOURCE").is_some_and(|v| v == "1")
}

fn call(name: &str, arguments: Value) -> Value {
    json!({"name":name,"arguments":arguments})
}

fn enclosing_functions<'tree>(
    node: Node<'tree>,
    handler: Node<'tree>,
) -> impl Iterator<Item = Node<'tree>> {
    std::iter::successors(node.parent(), Node::parent)
        .take_while(move |parent| *parent != handler)
        .filter(|node| function_scope(*node))
}

fn optional_call(call: Node<'_>, callee: Node<'_>) -> bool {
    call.children(&mut call.walk())
        .any(|child| child.kind() == "?.")
        || callee.child_by_field_name("optional_chain").is_some()
}

fn unwrapped(mut node: Node<'_>) -> Node<'_> {
    while let Some(inner) = wrapped_expression(node) {
        node = inner;
    }
    node
}

fn expression(attribute: Node<'_>) -> Option<Node<'_>> {
    let value = attribute
        .named_children(&mut attribute.walk())
        .find(|node| node.kind() == "jsx_expression")?;
    let expression = value
        .named_children(&mut value.walk())
        .find(|node| !node.is_extra())?;
    (expression.end_byte() - expression.start_byte() <= search::MAX_EXCERPT).then_some(expression)
}

fn attribute_name(attribute: Node<'_>) -> Option<Node<'_>> {
    attribute
        .named_children(&mut attribute.walk())
        .find(|node| !node.is_extra())
        .filter(|node| matches!(node.kind(), "property_identifier" | "identifier"))
}

fn static_control(
    path: &Path,
    attribute: Node<'_>,
    handler: Node<'_>,
    source: &str,
    range: &Range<usize>,
) -> Option<String> {
    let opening = attribute.parent()?;
    if opening.kind() != "jsx_opening_element" {
        return None;
    }
    let opening_name_node = opening.child_by_field_name("name")?;
    let opening_name = source.get(opening_name_node.byte_range())?;
    let named_component = opening_name_node.kind() == "identifier"
        && opening_name
            .as_bytes()
            .first()
            .is_some_and(u8::is_ascii_uppercase)
        && opening_name
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || byte == b'_' || byte == b'$');
    if opening_name != "button" && !named_component {
        return None;
    }
    let mut cursor = opening.walk();
    // A spread or a second onClick can make the runtime handler ambiguous.
    if opening.named_children(&mut cursor).any(|sibling| {
        sibling != attribute
            && (sibling.kind() == "jsx_expression"
                || (sibling.kind() == "jsx_attribute"
                    && attribute_name(sibling).and_then(|name| source.get(name.byte_range()))
                        == Some("onClick")))
    }) {
        return None;
    }
    let element = opening.parent()?;
    if element.kind() != "jsx_element"
        || element.has_error()
        || !range.contains(&element.start_byte())
        || element.end_byte() > range.end
    {
        return None;
    }
    let closing = element.child_by_field_name("close_tag")?;
    let closing_name = closing.child_by_field_name("name")?;
    if source.get(closing_name.byte_range())? != opening_name {
        return None;
    }
    let mut cursor = element.walk();
    let mut label = false;
    for child in element.named_children(&mut cursor) {
        if child == opening || child == closing {
            continue;
        }
        if child.kind() != "jsx_text" {
            return None;
        }
        if !child.utf8_text(source.as_bytes()).ok()?.trim().is_empty() {
            if label {
                return None;
            }
            label = true;
        }
    }
    if !label {
        return None;
    }
    let path = path.to_str()?;
    let first = element.start_position().row;
    let last = element.end_position().row;
    if first == handler.start_position().row && last == handler.end_position().row {
        return None;
    }
    Some(format!("{path}:{}-{}", first + 1, last + 1))
}

fn member_receiver(mut member: Node<'_>) -> Option<Node<'_>> {
    while member.kind() == "member_expression" {
        member = unwrapped(member.child_by_field_name("object")?);
    }
    (member.kind() == "identifier").then_some(member)
}

fn static_nested_member(mut member: Node<'_>, receiver: Node<'_>) -> bool {
    while member.kind() == "member_expression" {
        if member
            .child_by_field_name("property")
            .is_none_or(|property| property.kind() != "property_identifier")
        {
            return false;
        }
        let Some(object) = member.child_by_field_name("object") else {
            return false;
        };
        member = unwrapped(object);
    }
    member == receiver
}

fn declaration_at<'tree>(root: Node<'tree>, id: Node<'tree>, source: &str) -> Option<Node<'tree>> {
    if id.kind() != "identifier" {
        return None;
    }
    binding_at(root, id, source, source.get(id.byte_range())?)
}

// The handler's receiver excludes member calls in nested callbacks. A named
// import inside an argument callback can still provide source-use evidence.
fn handler_target<'tree>(
    root: Node<'tree>,
    handler: Node<'tree>,
    source: &str,
) -> Option<Node<'tree>> {
    if handler.kind() == "identifier" {
        return (declaration_at(root, handler, source)?.kind() == "import_specifier")
            .then_some(handler);
    }
    if handler.kind() != "arrow_function" {
        return None;
    }
    let mut receivers = Vec::new();
    let mut imports = Vec::new();
    for call in nodes(handler).filter(|node| node.kind() == "call_expression") {
        let callee = unwrapped(call.child_by_field_name("function")?);
        if call.child_by_field_name("arguments")?.kind() != "arguments" {
            continue;
        }
        let mut functions = enclosing_functions(call, handler);
        if callee.kind() == "identifier" {
            if declaration_at(root, callee, source)
                .is_some_and(|node| node.kind() == "import_specifier")
                && functions.all(|function| {
                    function.parent().is_some_and(|parent| {
                        parent.kind() == "arguments"
                            && parent
                                .parent()
                                .is_some_and(|call| call.kind() == "call_expression")
                    })
                })
            {
                imports.push(callee);
            }
            continue;
        }
        if functions.next().is_some() {
            continue;
        }
        if function_scope(callee) || callee.kind() == "import" {
            continue;
        }
        if callee.kind() != "member_expression" {
            return None;
        }
        receivers.push(member_receiver(callee)?);
    }
    let candidates = if receivers.is_empty() {
        imports
    } else {
        receivers
    };
    let first = *candidates.first()?;
    let declaration = declaration_at(root, first, source)?;
    candidates
        .iter()
        .all(|id| declaration_at(root, *id, source) == Some(declaration))
        .then_some(first)
}

fn called_member<'src>(
    root: Node<'_>,
    handler: Node<'_>,
    declaration: Node<'_>,
    source: &'src str,
) -> Option<&'src str> {
    let mut selected = None;
    let mut direct_call = false;
    let body = handler.child_by_field_name("body");
    let statement_in_body = |call: Node<'_>| {
        call.parent().is_some_and(|statement| {
            statement.kind() == "expression_statement" && statement.parent() == body
        })
    };
    let mut previous_direct_statement_end = None;
    for call in nodes(handler).filter(|node| node.kind() == "call_expression") {
        let callee = unwrapped(call.child_by_field_name("function")?);
        if callee.kind() != "member_expression"
            || call.child_by_field_name("arguments")?.kind() != "arguments"
            || enclosing_functions(call, handler).next().is_some()
        {
            continue;
        }
        let receiver = member_receiver(callee)?;
        if declaration_at(root, receiver, source) != Some(declaration) {
            continue;
        }
        let object = unwrapped(callee.child_by_field_name("object")?);
        let property = callee.child_by_field_name("property")?;
        let direct = object == receiver;
        let optional_nested = !direct
            && optional_call(call, callee)
            && statement_in_body(call)
            && previous_direct_statement_end.is_some_and(|end| call.start_byte() >= end)
            && static_nested_member(object, receiver);
        if (!direct && !optional_nested) || property.kind() != "property_identifier" {
            return None;
        }
        if optional_nested {
            continue;
        }
        let name = source.get(property.byte_range())?;
        if selected.is_some_and(|previous| previous != name) {
            return None;
        }
        selected = Some(name);
        if !optional_call(call, callee) {
            direct_call = true;
            if statement_in_body(call) {
                previous_direct_statement_end = Some(call.end_byte());
            }
        }
    }
    selected.filter(|_| direct_call)
}

fn read_properties<'src>(
    root: Node<'_>,
    handler: Node<'_>,
    declaration: Node<'_>,
    source: &'src str,
) -> Vec<&'src str> {
    nodes(handler)
        .filter(|node| {
            node.kind() == "member_expression"
                && enclosing_functions(*node, handler).next().is_none()
        })
        .filter_map(|member| {
            let object = unwrapped(member.child_by_field_name("object")?);
            if declaration_at(root, object, source) != Some(declaration) {
                return None;
            }
            let property = member.child_by_field_name("property")?;
            (property.kind() == "property_identifier")
                .then(|| source.get(property.byte_range()))
                .flatten()
        })
        .collect()
}

// Follow just write positions in destructuring and member syntax. Computed keys
// and default values can read the receiver without writing any property on it.
fn writes_receiver(root: Node<'_>, target: Node<'_>, declaration: Node<'_>, source: &str) -> bool {
    let mut pending = vec![target];
    while let Some(node) = pending.pop() {
        let node = unwrapped(node);
        let field = match node.kind() {
            "member_expression" | "subscript_expression" => {
                let mut receiver = node;
                while matches!(
                    receiver.kind(),
                    "member_expression" | "subscript_expression"
                ) {
                    let Some(object) = receiver.child_by_field_name("object") else {
                        break;
                    };
                    receiver = unwrapped(object);
                }
                if declaration_at(root, receiver, source) == Some(declaration) {
                    return true;
                }
                continue;
            }
            "assignment_pattern" | "object_assignment_pattern" => "left",
            "pair_pattern" | "pair" => "value",
            "array_pattern" | "object_pattern" | "rest_pattern" | "array" | "object"
            | "spread_element" => {
                pending.extend(node.named_children(&mut node.walk()));
                continue;
            }
            _ => continue,
        };
        pending.extend(node.child_by_field_name(field));
    }
    false
}

fn receiver_is_unwritten(root: Node<'_>, declaration: Node<'_>, name: &str, source: &str) -> bool {
    binding_is_unwritten(root, declaration, source, name)
        && !nodes(root).any(|node| {
            let target = assignment_target(node).or_else(|| {
                (node.kind() == "unary_expression"
                    && node
                        .child_by_field_name("operator")
                        .is_some_and(|operator| operator.kind() == "delete"))
                .then(|| node.child_by_field_name("argument"))
                .flatten()
            });
            target.is_some_and(|target| writes_receiver(root, target, declaration, source))
        })
}

fn verified_action(
    root: &Path,
    path: &Path,
    source: &str,
    attribute: Node<'_>,
    tree_root: Node<'_>,
    require_properties: bool,
    source_range: Option<&Range<usize>>,
) -> Option<Value> {
    let handler = expression(attribute)?;
    let id = handler_target(tree_root, handler, source)?;
    let name = source.get(id.byte_range())?;
    let declaration = declaration_at(tree_root, id, source)?;
    let mut binding = None;
    let target = if declaration.kind() == "import_specifier" {
        id
    } else {
        let lexical = declaration
            .parent()
            .filter(|node| node.kind() == "lexical_declaration");
        if declaration.kind() != "variable_declarator"
            || declaration
                .child_by_field_name("name")
                .is_none_or(|name| name.kind() != "identifier")
            || lexical
                .and_then(|node| node.child_by_field_name("kind"))
                .and_then(|node| source.get(node.byte_range()))
                != Some("const")
        {
            return None;
        }
        let value = declaration.child_by_field_name("value")?;
        let function = value.child_by_field_name("function")?;
        if value.kind() != "call_expression"
            || function.kind() != "identifier"
            || (!require_properties && !binding_is_unwritten(tree_root, declaration, source, name))
            || (require_properties && !receiver_is_unwritten(tree_root, declaration, name, source))
        {
            return None;
        }
        binding = Some(local_import::endpoint_range(
            path,
            source,
            declaration.byte_range(),
        )?);
        function
    };
    let target_name = source.get(target.byte_range())?;
    if !crate::mcp::valid_source_argument(target_name) {
        return None;
    }
    let line = 1 + source[..target.start_byte()]
        .bytes()
        .filter(|b| *b == b'\n')
        .count();
    let properties = if require_properties {
        let properties = read_properties(tree_root, handler, declaration, source);
        if properties.is_empty() {
            return None;
        }
        properties
    } else {
        Vec::new()
    };
    let member = require_properties
        .then(|| called_member(tree_root, handler, declaration, source))
        .flatten();
    let resolved = local_import::resolve_member(
        root,
        path,
        local_import::ImportRequest {
            name: target_name,
            use_line: Some(line),
            include_return: binding.is_some(),
            member,
            required_properties: &properties,
        },
        Some((source, tree_root)),
    )
    .ok()?;
    if resolved["status"] != "resolved"
        || resolved["use_site"] != local_import::endpoint_range(path, source, target.byte_range())?
        || (require_properties && resolved.get("returned_object").is_none())
    {
        return None;
    }
    let mut action = json!({"reason":"Verified source binding; follow for import and declaration evidence",
        "matched_attribute":local_import::endpoint_range(path, source, attribute_name(attribute)?.byte_range())?,
        "handler":local_import::endpoint_range(path, source, handler.byte_range())?,
        "source_use":local_import::endpoint_range(path, source, id.byte_range())?,
        "call":call("follow_import",json!({"path":path,"name":target_name,"use_line":line}))});
    if let Some(range) = source_range
        && let Some(control) = static_control(path, attribute, handler, source, range)
    {
        action["control"] = json!(control);
    }
    if let Some(binding) = binding {
        action["local_binding"] = binding;
        if let Some(evidence) = resolved.get("returned_object") {
            action["returned_object"] = evidence.clone();
        }
    }
    Some(action)
}

const MAX_HANDLER_CANDIDATES: usize = 6;
enum HandlerSelection<'a> {
    Occurrences(&'a [Range<usize>]),
    Range(Range<usize>),
}

fn selected_actions(
    root: &Path,
    path: &Path,
    source: &str,
    selection: HandlerSelection<'_>,
) -> Vec<Value> {
    let Ok(tree) = local_import::import_tree(path, source) else {
        return Vec::new();
    };
    let root_node = tree.root_node();
    let require_properties = matches!(&selection, HandlerSelection::Range(_));
    let actions: Vec<_> = nodes(root_node)
        .filter(|node| node.kind() == "jsx_attribute")
        .filter(|attribute| {
            let Some(name) = attribute_name(*attribute) else {
                return false;
            };
            source.get(name.byte_range()) == Some("onClick")
                && match &selection {
                    HandlerSelection::Occurrences(matched) => {
                        matched.contains(&name.byte_range()) && expression(*attribute).is_some()
                    }
                    HandlerSelection::Range(range) => {
                        range.start <= attribute.start_byte() && attribute.end_byte() <= range.end
                    }
                }
        })
        .take(MAX_HANDLER_CANDIDATES)
        .filter_map(|attribute| {
            verified_action(
                root,
                path,
                source,
                attribute,
                root_node,
                require_properties,
                match &selection {
                    HandlerSelection::Range(range) => Some(range),
                    HandlerSelection::Occurrences(_) => None,
                },
            )
        })
        .collect();
    if !actions.is_empty() && search::read_source(root, path).as_deref() != Some(source) {
        return Vec::new();
    }
    actions
}

pub(crate) fn actions(root: &Path, hit: &search::Hit, occurrences: bool) -> Vec<Value> {
    if !is_handler_source(&hit.path) {
        return Vec::new();
    }
    let Some(source) = search::read_source(root, &hit.path) else {
        return Vec::new();
    };
    if source.get(hit.bytes.clone()) != Some(hit.text.as_str()) {
        return Vec::new();
    }
    if !occurrences {
        return vec![
            json!({"reason":"Find UI click handlers in this source file", "call":call("search_code",json!({"query":"onClick","mode":"occurrences","path":hit.path,"limit":10}))}),
        ];
    }
    selected_actions(
        root,
        &hit.path,
        &source,
        HandlerSelection::Occurrences(&hit.matched),
    )
}

fn is_handler_source(path: &Path) -> bool {
    path.extension().and_then(|e| e.to_str()) == Some("tsx")
        && path.to_str().is_some_and(crate::mcp::valid_source_argument)
}

pub(crate) fn range_connections(
    root: &Path,
    path: &Path,
    source: &str,
    range: Range<usize>,
) -> Vec<Value> {
    if !is_handler_source(path)
        || !source
            .get(range.clone())
            .is_some_and(|excerpt| excerpt.contains("onClick"))
    {
        return Vec::new();
    }
    selected_actions(root, path, source, HandlerSelection::Range(range))
        .into_iter()
        .filter_map(range_connection)
        .collect()
}

fn range_connection(mut action: Value) -> Option<Value> {
    let returned = action.get_mut("returned_object")?.take();
    let mut handler = action.get_mut("handler")?.take();
    let mut binding = action.get_mut("local_binding")?.take();
    handler.as_object_mut()?.remove("path");
    handler.as_object_mut()?.remove("excerpt");
    binding.as_object_mut()?.remove("path");
    let mut connection = json!({"handler":handler,"local_binding":binding,"import":returned.get("import")?,"return":returned.get("return")?});
    if let Some(control) = action.get("control") {
        connection["control"] = control.clone();
    }
    if let Some(target) = returned.get("member_target") {
        connection["member_target"] = target.clone();
    }
    Some(connection)
}

pub(crate) fn retry(args: &Value) -> Value {
    let mut args = args.clone();
    args.as_object_mut()
        .expect("MCP arguments are an object")
        .remove("include");
    json!({"reason":"No matches within the strict include glob; retry without that filter", "call":call("search_code",args)})
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reuses_the_caller_tree_for_each_verified_connection() -> std::io::Result<()> {
        let root =
            std::env::temp_dir().join(format!("astrograph-caller-tree-{}", std::process::id()));
        std::fs::create_dir(&root)?;
        let root = root.canonicalize()?;
        std::fs::create_dir(root.join(".git"))?;
        let path = Path::new("caller-tree-panel.tsx");
        let source = "import { controls } from './active';\nfunction Panel() { const ui = controls();\nreturn <>\n<button onClick={() => ui.act('pause')}>Pause</button>\n<button onClick={() => ui.act('restart')}>Restart</button>\n</>; }\n";
        std::fs::write(
            root.join("active.ts"),
            "export function controls() { return { act }; }",
        )?;
        std::fs::write(root.join(path), source)?;

        local_import::reset_test_parse_counts();
        let connections = range_connections(&root, path, source, 0..source.len());

        assert_eq!(connections.len(), 2);
        assert_eq!(local_import::test_parse_count(path), 1);
        std::fs::remove_dir_all(root)?;
        Ok(())
    }

    #[test]
    fn range_connection_rejects_stale_snapshot() -> std::io::Result<()> {
        let root = std::env::temp_dir().join(format!(
            "astrograph-stale-handler-range-{}",
            std::process::id()
        ));
        std::fs::create_dir(&root)?;
        let root = root.canonicalize()?;
        std::fs::create_dir(root.join(".git"))?;
        let path = Path::new("panel.tsx");
        let source = "import { controls } from './active';\nfunction Panel() { const ui = controls();\nreturn <button onClick={() => ui.act()}/>; }\n";
        std::fs::write(
            root.join("active.ts"),
            "export function controls() { return { act }; }",
        )?;
        std::fs::write(root.join(path), source)?;
        assert_eq!(
            range_connections(&root, path, source, 0..source.len()).len(),
            1
        );
        let edited = source.replace("function Panel", "function Other");
        std::fs::write(root.join(path), &edited)?;
        assert!(range_connections(&root, path, source, 0..source.len()).is_empty());
        assert_eq!(
            range_connections(&root, path, &edited, 0..edited.len()).len(),
            1
        );
        std::fs::remove_dir_all(root)?;
        Ok(())
    }
}
