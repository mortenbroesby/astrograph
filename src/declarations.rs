//! Shared declaration traversal with exact-lookup and outline projections.
use crate::search::{Hit, MAX_EXCERPT, PendingSource, SearchResult, read_source};
use crate::walker;
use globset::GlobMatcher;
use oxc_allocator::Allocator;
use oxc_ast::{AstKind, ast::*};
use oxc_ast_visit::Visit;
use oxc_parser::Parser;
use oxc_span::{SourceType, Span};
use std::{io, path::Path};

#[derive(serde::Serialize, serde::Deserialize)]
pub(crate) struct Declaration {
    name: std::ops::Range<usize>,
    span: std::ops::Range<usize>,
    first_line: usize,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    parent: Option<std::ops::Range<usize>>,
}

// None records incomplete syntax coverage, including on a warm lookup.
pub(crate) type Declarations = Option<Vec<Declaration>>;

type EmitOutline<'s> = dyn FnMut(&str, &'static str, Option<&str>, std::ops::Range<usize>) + 's;

// Only module statements and their export/variable wrappers expose outline rows.
// Every other context still participates in recursive exact-name lookup.
#[derive(Clone)]
enum Context<'a> {
    Module,
    Export,
    Variables,
    Class(&'a str),
    ClassBody(&'a str),
    Other,
}

struct Collector<'s, 'a, 'e> {
    source: &'s str,
    comments: &'s [Comment],
    line_starts: Vec<u32>,
    loop_binding: Option<Span>,
    records: Vec<Declaration>,
    contexts: Vec<Context<'a>>,
    collect_spans: bool,
    emit: Option<&'e mut EmitOutline<'e>>,
}

impl Collector<'_, '_, '_> {
    fn module_declaration(&self) -> bool {
        matches!(
            self.contexts.last(),
            Some(Context::Module | Context::Export)
        )
    }

    fn outline_row(&mut self, name: &str, kind: &'static str, parent: Option<&str>, span: Span) {
        if let Some(emit) = &mut self.emit {
            emit(name, kind, parent, span.start as usize..span.end as usize);
        }
    }

    fn collect(&mut self, kind: AstKind<'_>) {
        let (name, span) = match kind {
            AstKind::Function(f)
                if matches!(
                    f.r#type,
                    FunctionType::FunctionDeclaration | FunctionType::TSDeclareFunction
                ) =>
            {
                let Some(id) = &f.id else { return };
                if self.module_declaration() {
                    self.outline_row(id.name.as_str(), "function", None, f.span);
                }
                (id.span, self.declared_span(f.span, f.declare))
            }
            AstKind::Class(c) if c.r#type == ClassType::ClassDeclaration => {
                let Some(id) = &c.id else { return };
                if self.module_declaration() {
                    self.outline_row(id.name.as_str(), "class", None, c.span);
                }
                (id.span, self.declared_span(c.span, c.declare))
            }
            AstKind::TSInterfaceDeclaration(d) => {
                (d.id.span, self.declared_span(d.span, d.declare))
            }
            AstKind::TSEnumDeclaration(d) => (d.id.span, self.declared_span(d.span, d.declare)),
            AstKind::TSTypeAliasDeclaration(d) => {
                (d.id.span, self.declared_span(d.span, d.declare))
            }
            AstKind::VariableDeclarator(d) if self.loop_binding != Some(d.span) => {
                let BindingPattern::BindingIdentifier(id) = &d.id else {
                    return;
                };
                if matches!(self.contexts.last(), Some(Context::Variables))
                    && d.init.as_ref().is_some_and(|init| {
                        matches!(
                            init.get_inner_expression(),
                            Expression::ArrowFunctionExpression(_)
                                | Expression::FunctionExpression(_)
                        )
                    })
                {
                    self.outline_row(id.name.as_str(), "function", None, d.span);
                }
                (id.span, d.span)
            }
            AstKind::MethodDefinition(m) => {
                if !m.computed
                    && let Some(Context::ClassBody(owner)) = self.contexts.last().cloned()
                {
                    let name = match &m.key {
                        PropertyKey::StaticIdentifier(id) => Some(id.name.as_str()),
                        PropertyKey::PrivateIdentifier(id) => {
                            Some(id.span.source_text(self.source))
                        }
                        PropertyKey::StringLiteral(literal) => Some(literal.value.as_str()),
                        _ => None,
                    };
                    if let Some(name) = name {
                        self.outline_row(name, "method", Some(owner), m.span);
                    }
                }
                if m.r#type != MethodDefinitionType::MethodDefinition {
                    return;
                }
                let Some(id) = property_name(&m.key) else {
                    return;
                };
                let mut span = m.span;
                if let Some(decorator) = m.decorators.last() {
                    span.start = self.next_token(decorator.span.end);
                }
                if m.value.body.is_none() {
                    span.end = m
                        .value
                        .return_type
                        .as_ref()
                        .map_or(m.value.params.span.end, |r| r.span.end);
                }
                (id, span)
            }
            AstKind::TSMethodSignature(m) => {
                let Some(id) = property_name(&m.key) else {
                    return;
                };
                (
                    id,
                    Span::new(
                        m.span.start,
                        m.return_type
                            .as_ref()
                            .map_or(m.params.span.end, |r| r.span.end),
                    ),
                )
            }
            AstKind::ObjectProperty(p) if p.method || p.kind != PropertyKind::Init => {
                let Some(id) = property_name(&p.key) else {
                    return;
                };
                (id, p.span)
            }
            _ => return,
        };
        if !self.collect_spans {
            return;
        }
        self.records.push(Declaration {
            parent: None,
            name: name.start as usize..name.end as usize,
            span: span.start as usize..span.end as usize,
            first_line: self
                .line_starts
                .partition_point(|&start| start <= span.start),
        });
    }
}

impl Collector<'_, '_, '_> {
    // Skip trivia only at a known syntactic boundary, e.g. after `declare`.
    fn next_token(&self, mut offset: u32) -> u32 {
        loop {
            let tail = &self.source[offset as usize..];
            offset += (tail.len()
                - tail
                    .trim_start_matches(|c: char| c.is_whitespace() || c == '\u{feff}')
                    .len()) as u32;
            let Ok(index) = self
                .comments
                .binary_search_by_key(&offset, |c| c.span.start)
            else {
                return offset;
            };
            offset = self.comments[index].span.end;
        }
    }

    fn declared_span(&self, mut span: Span, ambient: bool) -> Span {
        if ambient && span.source_text(self.source).starts_with("declare") {
            span.start = self.next_token(span.start + 7);
        }
        span
    }
}

fn property_name(key: &PropertyKey<'_>) -> Option<Span> {
    match key {
        PropertyKey::StaticIdentifier(id) => Some(id.span),
        PropertyKey::PrivateIdentifier(id) => Some(id.span),
        _ => None,
    }
}

impl<'a> Visit<'a> for Collector<'_, 'a, '_> {
    fn visit_statement(&mut self, statement: &Statement<'a>) {
        if self.collect_spans
            || matches!(
                statement,
                Statement::FunctionDeclaration(_)
                    | Statement::ClassDeclaration(_)
                    | Statement::VariableDeclaration(_)
                    | Statement::ExportNamedDeclaration(_)
                    | Statement::ExportDefaultDeclaration(_)
            )
        {
            oxc_ast_visit::walk::walk_statement(self, statement);
        }
    }

    fn visit_function_body(&mut self, body: &FunctionBody<'a>) {
        if self.collect_spans {
            oxc_ast_visit::walk::walk_function_body(self, body);
        }
    }

    fn visit_expression(&mut self, expression: &Expression<'a>) {
        if self.collect_spans {
            oxc_ast_visit::walk::walk_expression(self, expression);
        }
    }

    fn visit_class_element(&mut self, element: &ClassElement<'a>) {
        if self.collect_spans || matches!(element, ClassElement::MethodDefinition(_)) {
            oxc_ast_visit::walk::walk_class_element(self, element);
        }
    }

    fn enter_node(&mut self, kind: AstKind<'a>) {
        self.collect(kind);
        if self.emit.is_none() {
            return;
        }
        let context = match kind {
            AstKind::Program(_) => Context::Module,
            AstKind::ExportNamedDeclaration(_) | AstKind::ExportDefaultDeclaration(_)
                if matches!(self.contexts.last(), Some(Context::Module)) =>
            {
                Context::Export
            }
            AstKind::VariableDeclaration(_) if self.module_declaration() => Context::Variables,
            AstKind::Class(class) if self.module_declaration() => class
                .id
                .as_ref()
                .map_or(Context::Other, |id| Context::Class(id.name.as_str())),
            AstKind::ClassBody(_) => match self.contexts.last() {
                Some(Context::Class(owner)) => Context::ClassBody(*owner),
                _ => Context::Other,
            },
            _ => Context::Other,
        };
        self.contexts.push(context);
    }

    fn leave_node(&mut self, _: AstKind<'a>) {
        self.contexts.pop();
    }

    fn visit_for_statement_left(&mut self, left: &ForStatementLeft<'a>) {
        let previous = self.loop_binding;
        self.loop_binding = match left {
            ForStatementLeft::VariableDeclaration(d) => d.declarations.first().map(|d| d.span),
            _ => None,
        };
        oxc_ast_visit::walk::walk_for_statement_left(self, left);
        self.loop_binding = previous;
    }
}

pub(crate) fn source_type(path: &Path) -> Option<SourceType> {
    // Oxc infers definition and CommonJS modes from the complete filename.
    let filename = path.file_name()?.to_str()?.to_ascii_lowercase();
    let syntax = SourceType::from_path(filename).ok()?;
    syntax.is_typescript().then_some(syntax)
}

fn extract(source: &str, syntax: SourceType, collect_spans: bool) -> Declarations {
    extract_projected(source, Some(syntax), collect_spans, None)
}

fn extract_projected<'e>(
    source: &str,
    syntax: Option<SourceType>,
    collect_spans: bool,
    mut emit: Option<&'e mut EmitOutline<'e>>,
) -> Declarations {
    let Some(syntax) = syntax else {
        let line_starts = collect_spans.then(|| {
            std::iter::once(0)
                .chain(source.match_indices('\n').map(|(i, _)| i + 1))
                .collect::<Vec<_>>()
        });
        let mut records = Vec::new();
        python_definitions(source, |name, kind, parent, span| {
            if let Some(emit) = &mut emit {
                emit(
                    &source[name.clone()],
                    kind,
                    parent.clone().map(|p| &source[p]),
                    span.clone(),
                );
            }
            if let Some(line_starts) = &line_starts {
                records.push(Declaration {
                    first_line: line_starts.partition_point(|&offset| offset <= span.start),
                    name,
                    span,
                    parent,
                });
            }
        })?;
        return Some(records);
    };
    let arena = Allocator::default();
    let parsed = Parser::new(&arena, source, syntax).parse();
    if parsed.panicked || !parsed.errors.is_empty() {
        return None;
    }
    if !collect_spans && emit.is_none() {
        return Some(Vec::new());
    }
    let line_starts = if collect_spans {
        std::iter::once(0)
            .chain(source.match_indices('\n').map(|(i, _)| (i + 1) as u32))
            .collect()
    } else {
        Vec::new()
    };
    let mut collector = Collector {
        source,
        comments: &parsed.program.comments,
        line_starts,
        loop_binding: None,
        records: Vec::new(),
        contexts: Vec::new(),
        collect_spans,
        emit,
    };
    collector.visit_program(&parsed.program);
    collector.records.sort_by_key(|record| record.span.start);
    Some(collector.records)
}

fn is_python(path: &Path) -> bool {
    path.extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("py"))
}

fn extract_source(source: &str, syntax: Option<SourceType>, collect_spans: bool) -> Declarations {
    extract_projected(source, syntax, collect_spans, None)
}

pub(crate) fn outline<'s>(
    source: &'s str,
    syntax: Option<SourceType>,
    emit: &'s mut EmitOutline<'s>,
) -> Option<()> {
    extract_projected(source, syntax, false, Some(emit)).map(|_| ())
}

/// The Python outline subset, shared with exact-name discovery. All ranges
/// borrow their identity from the same parsed UTF-8 snapshot; bodies are skipped.
fn python_definitions(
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

/// Live evidence from one literal file, within the existing extractor's scope.
#[derive(serde::Serialize)]
pub(crate) struct Lookup {
    status: &'static str,
    source_coverage: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    reason: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    match_count: Option<usize>,
    hits: Vec<Evidence>,
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    hits_omitted: bool,
}

#[derive(serde::Serialize)]
struct Evidence {
    path: std::path::PathBuf,
    start_line: usize,
    end_line: usize,
    start_byte: usize,
    end_byte: usize,
    excerpt: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    parent: Option<String>,
}

pub(crate) fn lookup(root: &Path, path: &Path, name: &str) -> Lookup {
    let unresolved = |reason| Lookup {
        status: "unresolved",
        source_coverage: "partial",
        reason: Some(reason),
        match_count: None,
        hits: Vec::new(),
        hits_omitted: false,
    };
    let syntax = source_type(path);
    if syntax.is_none() && !is_python(path) {
        return unresolved("unsupported declaration source");
    }
    if !walker::eligible_path(root, path) {
        return unresolved("source unavailable");
    }
    let Some(source) = read_source(root, path) else {
        return unresolved("source unavailable");
    };
    // Always parse, even for an absent name: invalid syntax cannot prove a miss.
    let Some(records) = extract_source(&source, syntax, true) else {
        return unresolved("unparsable declaration source");
    };
    let mut result = Lookup {
        status: "missing",
        source_coverage: "complete",
        reason: None,
        match_count: Some(0),
        hits: Vec::new(),
        hits_omitted: false,
    };
    let mut count = 0;
    for record in records {
        if source.get(record.name) != Some(name) {
            continue;
        }
        count += 1;
        if record.span.len() > MAX_EXCERPT {
            result.source_coverage = "partial";
            result.hits_omitted = true;
            continue;
        }
        if result.hits.len() == 10 {
            result.hits_omitted = true;
            continue;
        }
        let text = &source[record.span.clone()];
        result.hits.push(Evidence {
            parent: record.parent.map(|range| source[range].to_owned()),
            path: path.to_owned(),
            start_line: record.first_line,
            end_line: record.first_line + text.lines().count() - 1,
            start_byte: record.span.start,
            end_byte: record.span.end,
            excerpt: text.to_owned(),
        });
    }
    // Recheck identity, content and eligibility before publishing even a miss.
    if !walker::eligible_path(root, path) || read_source(root, path).as_deref() != Some(&source) {
        return unresolved("source changed during lookup");
    }
    result.match_count = Some(count);
    result.status = match count {
        0 => "missing",
        1 => "resolved",
        _ => "ambiguous",
    };
    result
}

pub(crate) fn populate(index: &crate::index::Index, source: &str, syntax: SourceType) {
    index.write(
        &index.key(Some(syntax), source),
        &extract(source, syntax, true),
    );
}

pub(crate) fn search(
    root: &Path,
    name: &str,
    limit: usize,
    include: Option<&GlobMatcher>,
    select: bool,
    warmup: &mut crate::search::Warmup,
) -> io::Result<SearchResult> {
    let enabled = crate::index::enabled();
    let index = crate::index::Index::declarations(root, false);
    let mut parsed = 0usize;
    let mut reused = 0usize;
    let mut paths = walker::discover(root)?;
    paths.sort_unstable();
    let mut match_count = 0;
    let mut result = SearchResult {
        declaration_parents: Default::default(),
        hits: Vec::new(),
        partial: false,
        declaration_matches: None,
        occurrences_omitted: false,
    };
    for path in paths {
        if path.to_str().is_none() {
            result.partial = true;
            continue;
        }
        if include.is_some_and(|pattern| !pattern.is_match(&path)) {
            continue;
        }
        let syntax = source_type(&path);
        if syntax.is_none() && !is_python(&path) {
            continue;
        }
        let Some(source) = read_source(root, &path) else {
            result.partial = true;
            continue;
        };
        // Python uses fresh outline parsing, without extending the TS cache format.
        let entry =
            syntax.and_then(|syntax| index.as_ref().map(|db| (db, db.key(Some(syntax), &source))));
        let cached = entry.as_ref().and_then(|(db, key)| db.read(key));
        let populate = enabled && syntax.is_some() && cached.is_none();
        let records = if let Some(records) = cached {
            reused += 1;
            records
        } else {
            parsed += 1;
            let contains_name = source.contains(name);
            let records = extract_source(&source, syntax, contains_name);
            if !contains_name && records.is_some() {
                if let Some(syntax) = syntax.filter(|_| populate) {
                    warmup.retain(source.len(), || PendingSource::Declaration {
                        source,
                        syntax,
                    });
                }
                continue;
            }
            records
        };
        let Some(matches) = &records else {
            result.partial = true;
            if let Some(syntax) = syntax.filter(|_| populate) {
                warmup.retain(source.len(), || PendingSource::Extracted {
                    source,
                    syntax,
                    records: None,
                });
            }
            continue;
        };
        let previous = result.hits.len();
        let mut found = 0;
        for record in matches {
            if source.get(record.name.clone()) != Some(name) {
                continue;
            }
            found += 1;
            let bytes = record.span.clone();
            if bytes.len() > MAX_EXCERPT {
                result.partial = true;
            } else if result.hits.len() < limit {
                let Some(text) = source.get(bytes.clone()) else {
                    result.partial = true;
                    continue;
                };
                let first = record.first_line;
                if let Some(parent) = &record.parent {
                    result
                        .declaration_parents
                        .entry(path.clone())
                        .or_default()
                        .insert(bytes.start, source[parent.clone()].to_owned());
                }
                result.hits.push(Hit {
                    matched: Vec::new(),
                    snapshot: None,
                    path: path.clone(),
                    first,
                    last: first + text.lines().count() - 1,
                    bytes,
                    text: text.to_owned(),
                });
            }
        }
        if result.hits.len() > previous || (!select && found > 0) {
            if read_source(root, &path).as_deref() != Some(&source) {
                result.hits.truncate(previous);
                result.partial = true;
            } else {
                match_count += found;
                if select && result.hits.len() > previous {
                    let snapshot: std::sync::Arc<str> = source.as_str().into();
                    for hit in &mut result.hits[previous..] {
                        hit.snapshot = Some(snapshot.clone());
                    }
                }
            }
        }
        if let Some(syntax) = syntax.filter(|_| populate) {
            let size = source.len() + matches.capacity() * std::mem::size_of::<Declaration>();
            warmup.retain(size, || PendingSource::Extracted {
                source,
                syntax,
                records,
            });
        }
    }
    if std::env::var_os("ASTROGRAPH_INDEX_STATS").as_deref() == Some(std::ffi::OsStr::new("1")) {
        eprintln!("astrograph declarations parsed={parsed} reused={reused}");
    }
    // Selection handles retain their frozen payload; only declarations publish counts.
    result.declaration_matches = (!select).then_some(match_count);
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;
    use proptest::test_runner::{Config, TestRunner};
    use std::fs;

    #[test]
    fn shared_projection_keeps_module_scope_and_lookup_bounds() {
        let source = "declare function ambient(): void;\nexport class C { @mark method() {} \"quoted\"() {} [key]() {} }\nfunction top() { function nested() {} }";
        let mut rows = Vec::new();
        let records = extract_projected(
            source,
            Some(SourceType::ts()),
            true,
            Some(&mut |name, kind, parent, span| {
                rows.push((
                    name.to_owned(),
                    kind,
                    parent.map(str::to_owned),
                    source[span].to_owned(),
                ));
            }),
        )
        .expect("valid fixture");
        assert_eq!(
            rows,
            vec![
                (
                    "ambient".into(),
                    "function",
                    None,
                    "declare function ambient(): void;".into()
                ),
                (
                    "C".into(),
                    "class",
                    None,
                    "class C { @mark method() {} \"quoted\"() {} [key]() {} }".into()
                ),
                (
                    "method".into(),
                    "method",
                    Some("C".into()),
                    "@mark method() {}".into()
                ),
                (
                    "quoted".into(),
                    "method",
                    Some("C".into()),
                    "\"quoted\"() {}".into()
                ),
                (
                    "top".into(),
                    "function",
                    None,
                    "function top() { function nested() {} }".into()
                ),
            ]
        );
        let names: Vec<_> = records.iter().map(|r| &source[r.name.clone()]).collect();
        assert_eq!(names, ["ambient", "C", "method", "top", "nested"]);
        let method = records
            .iter()
            .find(|r| &source[r.name.clone()] == "method")
            .unwrap();
        assert_eq!(&source[method.span.clone()], "method() {}");
    }

    #[test]
    fn decorator_declarations_precede_the_decorated_method() {
        let source = "class C { @dec({ target() {} }) target() {} }";
        let records = extract(source, SourceType::ts(), true).expect("valid decorated class");
        let starts: Vec<_> = records
            .iter()
            .filter(|r| &source[r.name.clone()] == "target")
            .map(|r| r.span.start)
            .collect();
        assert_eq!(
            starts,
            source
                .match_indices("target()")
                .map(|(i, _)| i)
                .collect::<Vec<_>>()
        );
    }

    #[test]
    fn signatures_decorators_and_loop_bindings_keep_their_source_bounds() {
        let source = concat!(
            "// café\r\n",
            "declare /* trivia */ function task(n: number): void;\r\n",
            "interface Api { handle(): void; }\r\n",
            "class C { @mark #refresh() {} }\r\n",
            "for (const value of items) { const result = () => value; }",
        );
        let records = extract(source, SourceType::ts(), true).expect("fixture should parse");
        let actual: Vec<_> = records
            .iter()
            .map(|d| {
                (
                    &source[d.name.clone()],
                    &source[d.span.clone()],
                    d.first_line,
                )
            })
            .collect();
        assert_eq!(
            actual,
            [
                ("task", "function task(n: number): void;", 2),
                ("Api", "interface Api { handle(): void; }", 3),
                ("handle", "handle(): void", 3),
                ("C", "class C { @mark #refresh() {} }", 4),
                ("#refresh", "#refresh() {}", 4),
                ("result", "result = () => value", 5),
            ]
        );
    }

    #[test]
    fn generated_bindings_recover_the_exact_live_bytes() -> Result<(), Box<dyn std::error::Error>> {
        let directory =
            std::env::temp_dir().join(format!("astrograph-bindings-{}", std::process::id()));
        fs::create_dir(&directory)?;
        let root = directory.canonicalize()?;
        let cases = (1usize..15, "[a-z]{1,10}", prop::bool::ANY, prop::bool::ANY);
        let result = TestRunner::new(Config {
            cases: 32,
            ..Config::default()
        })
        .run(&cases, |(padding, suffix, crlf, jsx)| {
            let newline = if crlf { "\r\n" } else { "\n" };
            let prefix = format!("// café 梨 🍐{newline}").repeat(padding);
            let name = format!("choose_{suffix}");
            let value = if jsx { "<button/>" } else { "42" };
            let binding = format!("{name} = () => {{{newline}  return {value};{newline}}}");
            let source = format!("{prefix}export const {binding};{newline}");
            let path = root.join(if jsx { "picker.tsx" } else { "picker.ts" });
            fs::write(&path, &source)?;
            let found = search(
                &root,
                &name,
                2,
                None,
                false,
                &mut crate::search::Warmup::default(),
            )?;
            fs::remove_file(path)?;
            prop_assert!(!found.partial);
            prop_assert_eq!(found.hits.len(), 1);
            let hit = &found.hits[0];
            let start = prefix.len() + "export const ".len();
            prop_assert_eq!(hit.bytes.clone(), start..start + binding.len());
            prop_assert_eq!(&hit.text, &binding);
            prop_assert_eq!((hit.first, hit.last), (padding + 1, padding + 3));
            Ok(())
        });
        fs::remove_dir_all(directory)?;
        result?;
        Ok(())
    }
}
