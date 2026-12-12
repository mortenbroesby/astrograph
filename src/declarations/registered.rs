use std::ops::Range;
use std::sync::OnceLock;

use tree_sitter::{Language, Node, Parser, Query, QueryCursor, StreamingIterator, Tree};

use super::{Declaration, Declarations, Dialect, EmitOutline};

mod javascript;
#[cfg(test)]
mod tests;
mod validity;

const JS_RULES: &str = include_str!("registered/javascript.scm");
const TS_RULES: &str = include_str!("registered/typescript.scm");
const PYTHON_RULES: &str = include_str!("registered/python.scm");
const CSHARP_RULES: &str = include_str!("registered/csharp.scm");

pub(super) fn include_cache_inputs(hash: &mut blake3::Hasher) {
    for input in [
        include_str!("registered.rs"),
        include_str!("registered/validity.rs"),
        include_str!("registered/javascript.rs"),
        JS_RULES,
        TS_RULES,
        PYTHON_RULES,
        CSHARP_RULES,
        tree_sitter_javascript::GRAMMAR_INPUT_DIGEST,
        tree_sitter_typescript::GRAMMAR_INPUT_DIGEST,
    ] {
        hash.update(&(input.len() as u64).to_le_bytes());
        hash.update(input.as_bytes());
    }
}

struct Registration {
    language: Language,
    query: Query,
}

struct Match<'tree, 'query> {
    kind: &'query str,
    node: Node<'tree>,
    name: Node<'tree>,
    owner: Option<Node<'tree>>,
}

impl Registration {
    fn new(language: Language, rules: &str) -> Option<Self> {
        let query = Query::new(&language, rules).ok()?;
        Some(Self { language, query })
    }

    fn parse(&self, source: &str) -> Option<Tree> {
        let mut parser = Parser::new();
        parser.set_language(&self.language).ok()?;
        parser.parse(source, None)
    }

    fn captures<'query, 'tree>(
        &'query self,
        root: Node<'tree>,
        source: &str,
        mut emit: impl FnMut(Match<'tree, 'query>),
    ) {
        let mut cursor = QueryCursor::new();
        let mut matches = cursor.matches(&self.query, root, source.as_bytes());
        let names = self.query.capture_names();
        while let Some(found) = matches.next() {
            let mut definition = None;
            let mut name = None;
            let mut owner = None;
            for capture in found.captures() {
                let capture_name = names[capture.index as usize];
                match capture_name {
                    "name" => name = Some(capture.node),
                    "owner" => owner = Some(capture.node),
                    tag => {
                        if let Some(kind) = tag.strip_prefix("definition.") {
                            definition = Some((kind, capture.node));
                        }
                    }
                }
            }
            if let (Some((kind, node)), Some(name)) = (definition, name) {
                emit(Match {
                    kind,
                    node,
                    name,
                    owner,
                });
            }
        }
    }
}

fn registration(syntax: Option<Dialect>) -> Option<&'static Registration> {
    static JAVASCRIPT: OnceLock<Option<Registration>> = OnceLock::new();
    static TYPESCRIPT: OnceLock<Option<Registration>> = OnceLock::new();
    static TSX: OnceLock<Option<Registration>> = OnceLock::new();
    static PYTHON: OnceLock<Option<Registration>> = OnceLock::new();
    static CSHARP: OnceLock<Option<Registration>> = OnceLock::new();
    let Some(syntax) = syntax else {
        return PYTHON
            .get_or_init(|| Registration::new(tree_sitter_python::LANGUAGE.into(), PYTHON_RULES))
            .as_ref();
    };
    if syntax.is_csharp() {
        return CSHARP
            .get_or_init(|| Registration::new(tree_sitter_c_sharp::LANGUAGE.into(), CSHARP_RULES))
            .as_ref();
    }
    if !syntax.is_typescript() {
        return JAVASCRIPT
            .get_or_init(|| Registration::new(tree_sitter_javascript::LANGUAGE.into(), JS_RULES))
            .as_ref();
    }
    let rules = || format!("{JS_RULES}\n{TS_RULES}");
    if syntax.is_jsx() {
        TSX.get_or_init(|| Registration::new(tree_sitter_typescript::LANGUAGE_TSX.into(), &rules()))
            .as_ref()
    } else {
        TYPESCRIPT
            .get_or_init(|| {
                Registration::new(tree_sitter_typescript::LANGUAGE_TYPESCRIPT.into(), &rules())
            })
            .as_ref()
    }
}

fn has_word_joiner_between_tokens(root: Node<'_>, source: &str) -> bool {
    // The grammars skip U+2060 as trivia. Accept it only inside a single
    // token, such as a string, comment, or regular expression.
    source.match_indices('\u{2060}').any(|(start, joiner)| {
        root.descendant_for_byte_range(start, start + joiner.len())
            .is_none_or(|token| token.child_count() != 0)
    })
}

fn parse_checked(
    registration: &Registration,
    source: &str,
    syntax: Option<Dialect>,
    comments: Option<&mut Vec<Range<usize>>>,
) -> Option<Tree> {
    let syntax = syntax.filter(|dialect| !dialect.is_csharp());
    // Treat U+0085 as whitespace for JavaScript-family files. Replace its two
    // UTF-8 bytes with two ASCII spaces for parsing and project original bytes.
    let normalized =
        (syntax.is_some() && source.contains('\u{85}')).then(|| source.replace('\u{85}', "  "));
    let parser_source = normalized.as_deref().unwrap_or(source);
    let mut tree = registration.parse(parser_source)?;
    let repaired =
        if tree.root_node().has_error() && syntax.is_some_and(|mode| mode.is_typescript()) {
            javascript::repair_split_class_operator(tree.root_node(), parser_source)
        } else {
            None
        };
    let parser_source = if let Some(repaired) = repaired.as_deref() {
        tree = registration.parse(repaired)?;
        repaired
    } else {
        parser_source
    };
    let tree = if tree.root_node().has_error() {
        if !syntax.is_some_and(|syntax| syntax.is_typescript()) {
            return None;
        }
        // The TS grammar recovers some typed resource declarations as errors.
        // The repair preserves byte offsets, and excerpts still use the original source.
        javascript::repair_typed_using(tree.root_node(), parser_source, |adapted| {
            registration
                .parse(adapted)
                .filter(|tree| !tree.root_node().has_error())
        })?
    } else {
        tree
    };
    let root = tree.root_node();
    if syntax.is_some_and(|syntax| {
        !validity::valid(root, source, syntax, comments)
            || has_word_joiner_between_tokens(root, source)
    }) {
        return None;
    }
    Some(tree)
}

pub(super) fn module_specifier(token: &str) -> Option<std::borrow::Cow<'_, str>> {
    let literal = token.get(1..token.len().checked_sub(1)?)?;
    if !literal.contains('\\') {
        return Some(std::borrow::Cow::Borrowed(literal));
    }
    let units = javascript::import_key(literal, true)?;
    String::from_utf16(&units).ok().map(std::borrow::Cow::Owned)
}

pub(super) fn parse_typescript_syntax(source: &str, syntax: Dialect) -> Option<Tree> {
    syntax.is_typescript().then_some(())?;
    registration(Some(syntax))?.parse(source)
}

pub(super) fn parse_javascript(source: &str, syntax: Dialect) -> Option<Tree> {
    parse_checked(registration(Some(syntax))?, source, Some(syntax), None)
}

pub(super) fn comment_spans(source: &str, syntax: Dialect) -> Option<Vec<Range<usize>>> {
    let registration = registration(Some(syntax))?;
    let mut comments = Vec::new();
    parse_checked(registration, source, Some(syntax), Some(&mut comments))?;
    Some(comments)
}

pub(super) fn extract(
    source: &str,
    syntax: Option<Dialect>,
    collect_spans: bool,
    mut emit: Option<&mut EmitOutline<'_>>,
) -> Declarations {
    let registration = registration(syntax)?;
    let tree = parse_checked(registration, source, syntax, None)?;
    let root = tree.root_node();
    let mut records = Vec::new();
    if !collect_spans && emit.is_none() {
        return Some(records);
    }
    let line_starts = collect_spans.then(|| {
        std::iter::once(0)
            .chain(source.match_indices('\n').map(|(index, _)| index + 1))
            .collect::<Vec<_>>()
    });
    let mut record = |name, span: Range<usize>, parent| {
        if let Some(line_starts) = &line_starts {
            records.push(Declaration {
                first_line: line_starts.partition_point(|&offset| offset <= span.start),
                name,
                span,
                parent,
            });
        }
    };
    registration.captures(root, source, |found| {
        if syntax.is_some_and(|syntax| syntax.is_csharp()) {
            let name = found.name.byte_range();
            let parent = found.owner.map(|owner| owner.byte_range());
            if let Some(emit) = &mut emit {
                emit(
                    &source[name.clone()],
                    found.kind,
                    parent.clone().map(|range| &source[range]),
                    found.node.byte_range(),
                );
            }
            if collect_spans {
                record(name, found.node.byte_range(), parent);
            }
        } else if syntax.is_some() {
            if let Some(emit) = &mut emit {
                javascript::outline(&found, source, emit);
            }
            if collect_spans && let Some(span) = javascript::exact(&found, source) {
                record(found.name.byte_range(), span, None);
            }
        } else if let Some((kind, owner)) = python_projection(&found) {
            let name = found.name.byte_range();
            let span = found.node.byte_range();
            let parent = owner.map(|owner| owner.byte_range());
            if let Some(emit) = &mut emit {
                emit(
                    &source[name.clone()],
                    kind,
                    parent.clone().map(|range| &source[range]),
                    span.clone(),
                );
            }
            record(name, span, parent);
        }
    });
    records.sort_by_key(|record| record.span.start);
    Some(records)
}

fn python_projection<'tree>(
    found: &Match<'tree, '_>,
) -> Option<(&'static str, Option<Node<'tree>>)> {
    fn parent(node: Node<'_>) -> Option<Node<'_>> {
        let parent = node.parent()?;
        if parent.kind() == "decorated_definition" {
            parent.parent()
        } else {
            Some(parent)
        }
    }
    let container = parent(found.node)?;
    match (found.kind, container.kind()) {
        ("class", "module") => Some(("class", None)),
        ("function", "module") => Some(("function", None)),
        ("method", "block") => {
            let class = container.parent()?;
            if class.kind() != "class_definition" || parent(class)?.kind() != "module" {
                return None;
            }
            Some(("method", Some(found.owner?)))
        }
        _ => None,
    }
}
