use crate::source_range::ByteSpan;
use tree_sitter::Node;

pub(super) struct Reexport {
    pub specifier: String,
    pub original: String,
    pub span: ByteSpan,
}

fn has_token(node: Node<'_>, kind: &str) -> bool {
    node.children(&mut node.walk())
        .any(|child| child.kind() == kind)
}

pub(super) fn reexport(
    root: Node<'_>,
    source: &str,
    exported: &str,
) -> Result<Option<Reexport>, ()> {
    let mut matched = false;
    let mut found = None;
    for statement in root.named_children(&mut root.walk()) {
        if statement.kind() != "export_statement" {
            continue;
        }
        let Some(clause) = statement
            .named_children(&mut statement.walk())
            .find(|child| child.kind() == "export_clause")
        else {
            continue;
        };
        for item in clause
            .named_children(&mut clause.walk())
            .filter(|child| child.kind() == "export_specifier")
        {
            if has_token(statement, "type") || has_token(item, "type") {
                continue;
            }
            let name = item.child_by_field_name("name").ok_or(())?;
            let alias = item.child_by_field_name("alias").unwrap_or(name);
            if source.get(alias.byte_range()) != Some(exported) {
                continue;
            }
            if matched {
                return Err(());
            }
            matched = true;
            let Some(token) = statement.child_by_field_name("source") else {
                continue;
            };
            let specifier =
                crate::declarations::module_specifier(source.get(token.byte_range()).ok_or(())?)
                    .ok_or(())?;
            let original = source.get(name.byte_range()).ok_or(())?;
            if alias.kind() != "identifier"
                || name.kind() != "identifier"
                || original == "default"
                || exported == "default"
                || !(specifier.starts_with("./") || specifier.starts_with("../"))
            {
                return Err(());
            }
            found = Some(Reexport {
                specifier: specifier.into_owned(),
                original: original.to_owned(),
                span: ByteSpan::new(
                    statement.start_byte().try_into().map_err(|_| ())?,
                    statement.end_byte().try_into().map_err(|_| ())?,
                ),
            });
        }
    }
    if matched && direct_name_exists(root, source, exported) {
        return Err(());
    }
    Ok(found)
}

fn direct_name_exists(root: Node<'_>, source: &str, exported: &str) -> bool {
    root.named_children(&mut root.walk()).any(|statement| {
        if statement.kind() != "export_statement" || has_token(statement, "default") {
            return false;
        }
        let Some(node) = statement.child_by_field_name("declaration") else {
            return false;
        };
        let matches = |node| {
            identifier(node).and_then(|name| source.get(name.byte_range())) == Some(exported)
        };
        match node.kind() {
            "lexical_declaration" | "variable_declaration" => {
                node.named_children(&mut node.walk()).any(matches)
            }
            "ambient_declaration" => node.named_children(&mut node.walk()).any(matches),
            _ => matches(node),
        }
    })
}

pub(super) struct Destination<'tree> {
    pub declaration: Node<'tree>,
    pub span: ByteSpan,
}

fn identifier(node: Node<'_>) -> Option<Node<'_>> {
    let mut name = node.child_by_field_name("name")?;
    while name.kind() == "nested_identifier" {
        name = name.child_by_field_name("object")?;
    }
    matches!(name.kind(), "identifier" | "type_identifier").then_some(name)
}

/// Select only a unique named export with an attached declaration.
pub(super) fn find<'tree>(
    root: Node<'tree>,
    source: &str,
    original: &str,
    from_use: bool,
) -> Option<Destination<'tree>> {
    let mut found = None;
    for export in root.named_children(&mut root.walk()) {
        if export.kind() != "export_statement" {
            continue;
        }
        let mut cursor = export.walk();
        let mut tokens = export.children(&mut cursor);
        let keyword = tokens.find(|child| child.kind() == "export")?;
        if tokens.any(|child| child.kind() == "default") {
            continue;
        }
        let Some(outer) = export.child_by_field_name("declaration") else {
            continue;
        };
        let declared = if outer.kind() == "ambient_declaration" {
            if from_use {
                continue;
            }
            let Some(inner) = outer
                .named_children(&mut outer.walk())
                .find(|child| !child.is_extra())
            else {
                continue;
            };
            inner
        } else {
            outer
        };
        let mut record = |node: Node<'tree>, start: usize, end: usize| {
            if identifier(node).and_then(|name| source.get(name.byte_range())) == Some(original) {
                if from_use
                    && !matches!(
                        node.kind(),
                        "variable_declarator"
                            | "function_declaration"
                            | "generator_function_declaration"
                    )
                {
                    return None;
                }
                let span = ByteSpan::new(u32::try_from(start).ok()?, u32::try_from(end).ok()?);
                if found
                    .replace(Destination {
                        declaration: node,
                        span,
                    })
                    .is_some()
                {
                    return None;
                }
            }
            Some(())
        };
        match declared.kind() {
            "lexical_declaration" | "variable_declaration" => {
                for variable in declared.named_children(&mut declared.walk()) {
                    if variable.kind() == "variable_declarator" {
                        record(variable, variable.start_byte(), variable.end_byte())?;
                    }
                }
            }
            "function_declaration"
            | "generator_function_declaration"
            | "function_signature"
            | "class_declaration"
            | "abstract_class_declaration"
            | "interface_declaration"
            | "type_alias_declaration"
            | "enum_declaration"
            | "internal_module"
            | "module" => {
                let start = export
                    .children_by_field_name("decorator", &mut export.walk())
                    .find(|node| node.start_byte() >= keyword.end_byte())
                    .map_or(outer.start_byte(), |node| {
                        node.start_byte().min(outer.start_byte())
                    });
                record(declared, start, outer.end_byte())?;
            }
            _ => {}
        }
    }
    found
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::Path;

    #[test]
    fn selects_only_the_direct_export_with_exact_source_bytes() {
        for (src, from_use, expected) in [
            (
                "// café\r\nexport const a = 1, flip: number = 2;",
                true,
                Some("flip: number = 2"),
            ),
            (
                "export type flip = number;",
                false,
                Some("type flip = number;"),
            ),
            ("export type flip = number;", true, None),
            ("export default function flip() {}", true, None),
            ("export { flip } from './elsewhere';", true, None),
            (
                "export declare function flip(): void;",
                false,
                Some("declare function flip(): void;"),
            ),
            ("export declare function flip(): void;", true, None),
            (
                "export declare const flip: number;",
                false,
                Some("flip: number"),
            ),
            ("export declare const flip: number;", true, None),
            ("export function flip(): void;", true, None),
            (
                "export function flip(): void; export function flip() {}",
                true,
                None,
            ),
        ] {
            let tree = super::super::import_tree(Path::new("target.ts"), src).unwrap();
            assert_eq!(
                find(tree.root_node(), src, "flip", from_use)
                    .map(|destination| destination.span.source_text(src)),
                expected,
                "{src}"
            );
        }
    }
}
