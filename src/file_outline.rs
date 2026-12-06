//! Fresh, file-scoped navigation. Parser spans and display lines share one snapshot.
use crate::{search, walker};
use oxc_allocator::Allocator;
use oxc_ast::ast::*;
use oxc_parser::Parser;
use oxc_span::{SourceType, Span};
use std::path::{Path, PathBuf};

pub(crate) const DEFAULT_LIMIT: usize = 100;
pub(crate) const MAX_LIMIT: usize = 1000;
pub(crate) const DEFAULT_BYTES: u32 = 16 * 1024;

#[derive(serde::Serialize)]
pub(crate) struct Outline {
    pub status: &'static str,
    pub source_coverage: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub reason: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub entry_count: Option<usize>,
    pub entries: Vec<Entry>,
    pub entries_omitted: bool,
}

#[derive(serde::Serialize)]
pub(crate) struct Entry {
    path: PathBuf,
    name: String,
    kind: &'static str,
    parent: Option<String>,
    start_line: usize,
    end_line: usize,
    start_byte: usize,
    end_byte: usize,
}

struct Rows<'s> {
    path: &'s Path,
    source: &'s str,
    line_starts: Vec<usize>,
    entries: Vec<Entry>,
    limit: usize,
    count: usize,
}

impl Rows<'_> {
    fn push(
        &mut self,
        name: &str,
        kind: &'static str,
        parent: Option<&str>,
        start: usize,
        end: usize,
    ) {
        self.count += 1;
        if self.entries.len() == self.limit {
            return;
        }
        // Both parsers visit file declarations and direct methods in source order.
        debug_assert!(
            self.entries
                .last()
                .is_none_or(|row| row.start_byte <= start)
        );
        self.entries.push(Entry {
            path: self.path.to_owned(),
            name: name.to_owned(),
            kind,
            parent: parent.map(str::to_owned),
            start_line: self.line_starts.partition_point(|&offset| offset <= start),
            end_line: self.line_starts.partition_point(|&offset| offset < end),
            start_byte: start,
            end_byte: end,
        });
    }

    fn js_function(&mut self, function: &Function<'_>) {
        if let Some(id) = &function.id {
            self.js_push(id.name.as_str(), "function", None, function.span);
        }
    }

    fn js_push(&mut self, name: &str, kind: &'static str, parent: Option<&str>, span: Span) {
        self.push(name, kind, parent, span.start as usize, span.end as usize);
    }

    fn js_class(&mut self, class: &Class<'_>) {
        let Some(id) = &class.id else { return };
        let owner = id.name.as_str();
        self.js_push(owner, "class", None, class.span);
        for element in &class.body.body {
            if let ClassElement::MethodDefinition(method) = element {
                // Dynamic keys cannot establish a literal method name.
                if method.computed {
                    continue;
                }
                let name = match &method.key {
                    PropertyKey::StaticIdentifier(id) => id.name.as_str(),
                    PropertyKey::PrivateIdentifier(id) => id.span.source_text(self.source),
                    PropertyKey::StringLiteral(literal) => literal.value.as_str(),
                    _ => continue,
                };
                self.js_push(name, "method", Some(owner), method.span);
            }
        }
    }

    fn js_declaration(&mut self, declaration: &Declaration<'_>) {
        match declaration {
            Declaration::FunctionDeclaration(function) => self.js_function(function),
            Declaration::ClassDeclaration(class) => self.js_class(class),
            Declaration::VariableDeclaration(variable) => self.js_variables(variable),
            _ => (),
        }
    }

    fn js_variables(&mut self, variable: &VariableDeclaration<'_>) {
        for declaration in &variable.declarations {
            if let BindingPattern::BindingIdentifier(id) = &declaration.id
                && matches!(
                    declaration.init,
                    Some(
                        Expression::ArrowFunctionExpression(_) | Expression::FunctionExpression(_)
                    )
                )
            {
                self.js_push(id.name.as_str(), "function", None, declaration.span);
            }
        }
    }

    fn javascript(&mut self, syntax: SourceType) -> Option<()> {
        let arena = Allocator::default();
        let parsed = Parser::new(&arena, self.source, syntax).parse();
        if parsed.panicked || !parsed.errors.is_empty() {
            return None;
        }
        // Walk only the module's declarations, never bodies or nested scopes.
        for statement in &parsed.program.body {
            match statement {
                Statement::FunctionDeclaration(function) => self.js_function(function),
                Statement::ClassDeclaration(class) => self.js_class(class),
                Statement::VariableDeclaration(variable) => self.js_variables(variable),
                Statement::ExportNamedDeclaration(export) => {
                    if let Some(declaration) = &export.declaration {
                        self.js_declaration(declaration);
                    }
                }
                Statement::ExportDefaultDeclaration(export) => match &export.declaration {
                    ExportDefaultDeclarationKind::FunctionDeclaration(function) => {
                        self.js_function(function)
                    }
                    ExportDefaultDeclarationKind::ClassDeclaration(class) => self.js_class(class),
                    _ => (),
                },
                _ => (),
            }
        }
        Some(())
    }

    fn python_definition(&mut self, mut node: tree_sitter::Node<'_>, parent: Option<&str>) {
        if node.kind() == "decorated_definition" {
            let Some(definition) = node.child_by_field_name("definition") else {
                return;
            };
            node = definition;
        }
        let kind = match (node.kind(), parent) {
            ("function_definition", None) => "function",
            ("function_definition", Some(_)) => "method",
            ("class_definition", None) => "class",
            _ => return,
        };
        let Some(name) = node.child_by_field_name("name") else {
            return;
        };
        let name = &self.source[name.byte_range()];
        self.push(name, kind, parent, node.start_byte(), node.end_byte());
        if kind == "class"
            && let Some(body) = node.child_by_field_name("body")
        {
            for child in body.named_children(&mut body.walk()) {
                self.python_definition(child, Some(name));
            }
        }
    }

    fn python(&mut self) -> Option<()> {
        let mut parser = tree_sitter::Parser::new();
        parser
            .set_language(&tree_sitter_python::LANGUAGE.into())
            .ok()?;
        let tree = parser.parse(self.source, None)?;
        if tree.root_node().has_error() {
            return None;
        }
        for node in tree
            .root_node()
            .named_children(&mut tree.root_node().walk())
        {
            self.python_definition(node, None);
        }
        Some(())
    }
}

pub(crate) fn outline(root: &Path, path: &Path, limit: usize) -> Outline {
    let failure = |status, reason| Outline {
        status,
        source_coverage: "partial",
        reason: Some(reason),
        entry_count: None,
        entries: Vec::new(),
        entries_omitted: false,
    };
    let extension = path
        .extension()
        .and_then(|ext| ext.to_str())
        .unwrap_or_default()
        .to_ascii_lowercase();
    let syntax = match extension.as_str() {
        "py" => None,
        "js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "mts" | "cts" => {
            let Ok(syntax) = SourceType::from_path(path) else {
                return failure("unsupported", "unsupported outline source");
            };
            Some(syntax)
        }
        _ => return failure("unsupported", "unsupported outline source"),
    };
    if !walker::eligible_path(root, path) {
        return failure("unavailable", "source unavailable");
    }
    let Some(source) = search::read_source(root, path) else {
        return failure("unavailable", "source unavailable");
    };
    let mut rows = Rows {
        path,
        source: &source,
        line_starts: std::iter::once(0)
            .chain(source.match_indices('\n').map(|(i, _)| i + 1))
            .collect(),
        entries: Vec::new(),
        limit,
        count: 0,
    };
    let parsed = match syntax {
        Some(syntax) => rows.javascript(syntax),
        None => rows.python(),
    };
    if parsed.is_none() {
        return failure("invalid", "unparsable outline source");
    }
    let count = rows.count;
    Outline {
        status: "resolved",
        source_coverage: if count > limit { "partial" } else { "complete" },
        reason: None,
        entry_count: Some(count),
        entries: rows.entries,
        entries_omitted: count > limit,
    }
}
