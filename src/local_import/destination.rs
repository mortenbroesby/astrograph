use oxc_ast::ast::{BindingPattern, Declaration, Program, Statement};
use oxc_span::{GetSpan, Span};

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
