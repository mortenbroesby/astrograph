//! Fresh file and bounded directory navigation. Parser spans and display lines share one snapshot.
use crate::{response, search, walker};
use oxc_allocator::Allocator;
use oxc_ast::ast::*;
use oxc_parser::Parser;
use oxc_span::{SourceType, Span};
use serde_json::Value;
use std::path::{Component, Path};

pub(crate) const DEFAULT_LIMIT: usize = 100;
pub(crate) const MAX_LIMIT: usize = 1000;
pub(crate) const DEFAULT_BYTES: u32 = 16 * 1024;
const MAX_BYTES: u32 = 64 * 1024;

pub(crate) fn byte_budget(requested: Option<u32>) -> usize {
    requested.unwrap_or(DEFAULT_BYTES).min(MAX_BYTES) as usize
}

#[derive(serde::Serialize)]
pub(crate) struct Outline {
    pub status: &'static str,
    pub source_coverage: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub reason: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub entry_count: Option<usize>,
    pub entries: Vec<Value>,
    pub entries_omitted: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub budget_truncated: Option<bool>,
}

#[derive(serde::Serialize)]
struct Entry<'a> {
    path: &'a Path,
    name: &'a str,
    kind: &'static str,
    parent: Option<&'a str>,
    start_line: usize,
    end_line: usize,
    start_byte: usize,
    end_byte: usize,
}

struct Rows<'s> {
    path: &'s Path,
    source: &'s str,
    line_starts: Vec<usize>,
    entries: Vec<Value>,
    limit: usize,
    count: usize,
    bytes_left: usize,
    budget_truncated: bool,
    mcp: bool,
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
        if self.entries.len() == self.limit || self.budget_truncated {
            return;
        }
        // Reject oversized borrowed names before copying into the JSON result.
        if name.len() + parent.map_or(0, str::len) > self.bytes_left {
            self.budget_truncated = true;
            return;
        }
        let row = serde_json::to_value(Entry {
            path: self.path,
            name,
            kind,
            parent,
            start_line: self.line_starts.partition_point(|&offset| offset <= start),
            end_line: self.line_starts.partition_point(|&offset| offset < end),
            start_byte: start,
            end_byte: end,
        })
        .expect("outline row is serializable");
        let row_bytes =
            response::outline_row_bytes(&row, self.mcp) + usize::from(!self.entries.is_empty());
        if row_bytes > self.bytes_left {
            self.budget_truncated = true;
        } else {
            self.bytes_left -= row_bytes;
            self.entries.push(row);
        }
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
                && let Some(initializer) = &declaration.init
                && matches!(
                    initializer.get_inner_expression(),
                    Expression::ArrowFunctionExpression(_) | Expression::FunctionExpression(_)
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

    fn python(&mut self) -> Option<()> {
        let source = self.source;
        python_definitions(source, |name, kind, parent, span| {
            self.push(
                &source[name],
                kind,
                parent.map(|range| &source[range]),
                span.start,
                span.end,
            );
        })
    }
}

/// The Python outline subset, shared with exact-name discovery. All ranges
/// borrow their identity from the same parsed UTF-8 snapshot; bodies are skipped.
pub(crate) fn python_definitions(
    source: &str,
    mut emit: impl FnMut(
        std::ops::Range<usize>,
        &'static str,
        Option<std::ops::Range<usize>>,
        std::ops::Range<usize>,
    ),
) -> Option<()> {
    fn definition(
        mut node: tree_sitter::Node<'_>,
        parent: Option<std::ops::Range<usize>>,
        emit: &mut impl FnMut(
            std::ops::Range<usize>,
            &'static str,
            Option<std::ops::Range<usize>>,
            std::ops::Range<usize>,
        ),
    ) {
        if node.kind() == "decorated_definition" {
            let Some(inner) = node.child_by_field_name("definition") else {
                return;
            };
            node = inner;
        }
        let kind = match (node.kind(), parent.is_some()) {
            ("function_definition", false) => "function",
            ("function_definition", true) => "method",
            ("class_definition", false) => "class",
            _ => return,
        };
        let Some(name) = node.child_by_field_name("name") else {
            return;
        };
        emit(name.byte_range(), kind, parent, node.byte_range());
        if kind == "class"
            && let Some(body) = node.child_by_field_name("body")
        {
            for child in body.named_children(&mut body.walk()) {
                definition(child, Some(name.byte_range()), emit);
            }
        }
    }

    let mut parser = tree_sitter::Parser::new();
    parser
        .set_language(&tree_sitter_python::LANGUAGE.into())
        .ok()?;
    let tree = parser.parse(source, None)?;
    if tree.root_node().has_error() {
        return None;
    }
    for node in tree
        .root_node()
        .named_children(&mut tree.root_node().walk())
    {
        definition(node, None, &mut emit);
    }
    Some(())
}

fn supported(path: &Path) -> bool {
    path.extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| {
            matches!(
                ext.to_ascii_lowercase().as_str(),
                "py" | "js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "mts" | "cts"
            )
        })
}

fn failure(status: &'static str, reason: &'static str) -> Outline {
    Outline {
        status,
        source_coverage: "partial",
        reason: Some(reason),
        entry_count: None,
        entries: Vec::new(),
        entries_omitted: false,
        budget_truncated: None,
    }
}

pub(crate) fn outline(
    root: &Path,
    path: &Path,
    limit: usize,
    budget: Option<u32>,
    mcp: bool,
) -> Outline {
    if supported(path) && !walker::eligible_path(root, path) {
        return failure("unavailable", "source unavailable");
    }
    outline_file(root, path, limit, budget, mcp)
}

pub(crate) fn outline_directory(
    root: &Path,
    path: &Path,
    limit: usize,
    budget: Option<u32>,
    mcp: bool,
) -> Outline {
    // A literal dot selects the root. All other components retain the same
    // containment and hidden-source restrictions as read_source.
    let path = if path == Path::new(".") {
        Path::new("")
    } else {
        path
    };
    if !path.components().all(|component| {
        matches!(component, Component::Normal(name) if !name.to_string_lossy().starts_with('.'))
    }) {
        return failure("unavailable", "source unavailable");
    }
    let target = root.join(path);
    if !target.is_dir() || target.canonicalize().ok().as_deref() != Some(target.as_path()) {
        return failure("unavailable", "source unavailable");
    }
    let Some((paths, mut partial)) = walker::outline_paths(root, path) else {
        return failure("unavailable", "source unavailable");
    };
    let mut entries = Vec::new();
    let mut count = 0;
    let mut bytes_left = byte_budget(budget);
    let mut truncated = false;
    let mut rows_omitted = false;
    for (parsed_files, path) in paths.into_iter().filter(|path| supported(path)).enumerate() {
        if parsed_files == 32 {
            partial = true;
            break;
        }
        // Discovery already applied ignore rules. read_source independently
        // enforces containment, file type and the bounded current snapshot.
        let result = outline_file(root, &path, limit, budget, mcp);
        if result.status != "resolved" {
            partial = true;
            continue;
        }
        count += result.entry_count.unwrap_or(0);
        rows_omitted |= result.entries_omitted;
        for row in result.entries {
            let size = response::outline_row_bytes(&row, mcp) + usize::from(!entries.is_empty());
            if entries.len() == limit || truncated || size > bytes_left {
                rows_omitted = true;
                if size > bytes_left {
                    truncated = true;
                }
                continue;
            }
            bytes_left -= size;
            entries.push(row);
        }
        truncated |= result.budget_truncated.unwrap_or(false);
    }
    Outline {
        status: "resolved",
        source_coverage: if partial || rows_omitted {
            "partial"
        } else {
            "complete"
        },
        reason: partial.then_some("directory coverage incomplete"),
        entry_count: (!partial).then_some(count),
        entries,
        entries_omitted: partial || rows_omitted,
        budget_truncated: truncated.then_some(true),
    }
}

fn outline_file(root: &Path, path: &Path, limit: usize, budget: Option<u32>, mcp: bool) -> Outline {
    if path.to_str().is_none() {
        return failure("unavailable", "source path is not UTF-8");
    }
    let filename = path
        .file_name()
        .and_then(|name| name.to_str())
        .unwrap_or_default()
        .to_ascii_lowercase();
    let extension = Path::new(&filename)
        .extension()
        .and_then(|ext| ext.to_str());
    let syntax = match extension.unwrap_or_default() {
        "py" => None,
        "js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "mts" | "cts" => {
            let Ok(syntax) = SourceType::from_path(filename) else {
                return failure("unsupported", "unsupported outline source");
            };
            Some(syntax)
        }
        _ => return failure("unsupported", "unsupported outline source"),
    };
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
        bytes_left: byte_budget(budget),
        budget_truncated: false,
        mcp,
    };
    let parsed = match syntax {
        Some(syntax) => rows.javascript(syntax),
        None => rows.python(),
    };
    if parsed.is_none() {
        return failure("invalid", "unparsable outline source");
    }
    let omitted = rows.count > rows.entries.len();
    Outline {
        status: "resolved",
        source_coverage: if omitted { "partial" } else { "complete" },
        reason: None,
        entry_count: Some(rows.count),
        entries: rows.entries,
        entries_omitted: omitted,
        budget_truncated: rows.budget_truncated.then_some(true),
    }
}
