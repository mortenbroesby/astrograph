use oxc_ast::ast::{BindingPattern, Declaration, Program, Statement};
use oxc_span::{GetSpan, Span};

use std::path::Path;
use tree_sitter::Node;

fn identifier(node: Node<'_>) -> Option<Node<'_>> {
    let mut name = node.child_by_field_name("name")?;
    while name.kind() == "nested_identifier" {
        name = name.child_by_field_name("object")?;
    }
    matches!(name.kind(), "identifier" | "type_identifier").then_some(name)
}

/// Select only a unique named export with an attached declaration.
pub(super) fn find_browse(path: &Path, source: &str, original: &str) -> Option<Span> {
    if !matches!(path.extension()?.to_str()?, "ts" | "tsx") {
        return None;
    }
    let syntax = crate::declarations::source_type(path)?;
    let tree = crate::declarations::parse_javascript(source, syntax)?;
    let root = tree.root_node();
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
        let mut record = |node: Node<'_>, start: usize, end: usize| {
            if identifier(node).and_then(|name| source.get(name.byte_range())) == Some(original) {
                let span = Span::new(u32::try_from(start).ok()?, u32::try_from(end).ok()?);
                if found.replace(span).is_some() {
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

/// Return the unique directly exported declaration, excluding the export keyword.
/// Variable declarations return just the requested declarator within the list.
pub(super) fn find(
    program: &Program<'_>,
    source: &str,
    original: &str,
    from_use: bool,
) -> Option<Span> {
    if from_use && program.source_type.is_typescript_definition() {
        return None;
    }
    let mut matched = None;
    for statement in &program.body {
        let Statement::ExportNamedDeclaration(export) = statement else {
            continue;
        };
        let Some(declaration) = &export.declaration else {
            continue;
        };
        // An ambient declaration identifies the imported symbol but has no runtime implementation.
        if (from_use && declaration.declare())
            || matches!(declaration, Declaration::TSImportEqualsDeclaration(_))
        {
            continue;
        }
        if let Declaration::VariableDeclaration(variables) = declaration {
            for variable in &variables.declarations {
                let BindingPattern::BindingIdentifier(id) = &variable.id else {
                    continue;
                };
                if id.span.source_text(source) == original
                    && matched.replace(variable.span).is_some()
                {
                    return None;
                }
            }
        } else if declaration
            .id()
            .is_some_and(|id| id.span.source_text(source) == original)
        {
            if from_use
                && !matches!(declaration, Declaration::FunctionDeclaration(function) if function.body.is_some())
            {
                return None;
            }
            if matched.replace(declaration.span()).is_some() {
                return None;
            }
        }
    }
    matched
}

#[cfg(test)]
mod tests {
    use super::*;
    use oxc_allocator::Allocator;
    use oxc_parser::Parser;
    use oxc_span::SourceType;

    #[test]
    fn browse_matches_existing_direct_export_spans() {
        for src in [
            "export function flip() {}",
            "export const a = 1, flip: number = 2;",
            "export declare function flip(): void;",
            "export function flip(): void; export function flip() {}",
            "export @sealed class flip {}",
            "export default function flip() {}",
            "export { flip } from './other';",
        ] {
            let arena = Allocator::default();
            let parsed = Parser::new(&arena, src, SourceType::ts()).parse();
            assert!(parsed.errors.is_empty(), "{src}");
            assert_eq!(
                find_browse(Path::new("target.ts"), src, "flip"),
                find(&parsed.program, src, "flip", false),
                "{src}"
            );
        }
    }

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
            let arena = Allocator::default();
            let parsed = Parser::new(&arena, src, SourceType::ts()).parse();
            assert!(parsed.errors.is_empty(), "{src}");
            assert_eq!(
                find(&parsed.program, src, "flip", from_use).map(|s| s.source_text(src)),
                expected,
                "{src}"
            );
        }
    }
}
