use std::ops::Range;

use tree_sitter::{Language, Node, Parser, Query, QueryCursor, StreamingIterator, Tree};

#[cfg(test)]
use super::provider::FAIL_ZIG;
use super::{Declarations, Dialect, EmitOutline};
use super::{
    catalogue::{Definition, Strategy},
    provider::{Cause, acquire as registration},
};

mod javascript;
pub(super) mod rust;
#[cfg(test)]
mod tests;
mod validity;
pub(super) mod zig;

pub(super) struct Registration {
    language: Language,
    query: Query,
    traversal: Option<super::engine::Rules>,
}

struct Match<'tree, 'query> {
    kind: &'query str,
    node: Node<'tree>,
    name: Node<'tree>,
    owner: Option<Node<'tree>>,
}

impl Registration {
    pub(super) fn new(language: Language, rules: &str) -> Result<Self, Cause> {
        Parser::new()
            .set_language(&language)
            .map_err(|_| Cause::IncompatibleGrammar)?;
        let query = Query::new(&language, rules).map_err(|_| Cause::InvalidQuery)?;
        if !query.capture_names().contains(&"name")
            || !query
                .capture_names()
                .iter()
                .any(|name| name.starts_with("definition."))
            || query
                .capture_names()
                .iter()
                .any(|name| !matches!(*name, "name" | "owner") && !name.starts_with("definition."))
        {
            return Err(Cause::InvalidCaptures);
        }
        Ok(Self {
            language,
            query,
            traversal: None,
        })
    }

    fn validate_capture_patterns(&self) -> Result<(), Cause> {
        let query = &self.query;
        // A valid query can still silently omit a pattern if it forgets a
        // required capture. Reject that registration instead of publishing absence.
        for pattern in 0..query.pattern_count() {
            let present = |name: &str| {
                query
                    .capture_names()
                    .iter()
                    .zip(query.capture_quantifiers(pattern))
                    .any(|(capture, count)| {
                        *capture == name && *count != tree_sitter::CaptureQuantifier::Zero
                    })
            };
            if !present("name")
                || !query
                    .capture_names()
                    .iter()
                    .any(|name| name.starts_with("definition.") && present(name))
            {
                return Err(Cause::InvalidCaptures);
            }
        }
        Ok(())
    }

    pub(super) fn load(definition: &Definition) -> Result<Self, Cause> {
        let language = (definition.language)();
        for node in definition.nodes {
            let id = language.id_for_node_kind(node, true);
            if language.node_kind_for_id(id) != Some(*node) {
                return Err(Cause::InvalidRules);
            }
        }
        if definition
            .fields
            .iter()
            .any(|field| language.field_id_for_name(field).is_none())
        {
            return Err(Cause::InvalidRules);
        }
        let traversal = match definition.strategy {
            Strategy::Walk(rules) => {
                Some(super::engine::Rules::compile(&language, rules).ok_or(Cause::InvalidRules)?)
            }
            _ => None,
        };
        let mut registration = Self::new(language, &definition.queries.join("\n"))?;
        if registration.query.capture_names().iter().any(|name| {
            name.strip_prefix("definition.")
                .is_some_and(|kind| !definition.kinds.contains(&kind))
        }) {
            return Err(Cause::InvalidCaptures);
        }
        // Walker queries also contain capture-free schema checks. Only a query
        // that produces records must supply both captures in every pattern.
        if traversal.is_none() {
            registration.validate_capture_patterns()?;
        }
        registration.traversal = traversal;
        Ok(registration)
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
    let syntax = syntax.filter(|dialect| dialect.is_javascript());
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

pub(super) fn parse_python_syntax(source: &str) -> Option<Tree> {
    registration(Dialect::python()).ok()?.parse(source)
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
    registration(syntax).ok()?.parse(source)
}

pub(super) fn parse_javascript(source: &str, syntax: Dialect) -> Option<Tree> {
    parse_checked(registration(syntax).ok()?, source, Some(syntax), None)
}

pub(super) fn comment_spans(source: &str, syntax: Dialect) -> Option<Vec<Range<usize>>> {
    let registration = registration(syntax).ok()?;
    let mut comments = Vec::new();
    parse_checked(registration, source, Some(syntax), Some(&mut comments))?;
    Some(comments)
}

pub(super) fn extract(
    source: &str,
    syntax: Dialect,
    collect_spans: bool,
    mut emit: Option<&mut EmitOutline<'_>>,
) -> Declarations {
    let registration = registration(syntax).ok()?;
    let tree = parse_checked(registration, source, Some(syntax), None)?;
    let root = tree.root_node();
    if let Some(rules) = &registration.traversal {
        let symbols = rules.walk(root, source)?;
        let lines = std::iter::once(0)
            .chain(source.match_indices('\n').map(|(index, _)| index + 1))
            .collect::<Vec<_>>();
        let mut records = Vec::new();
        for symbol in symbols {
            if let Some(emit) = &mut emit {
                emit(
                    &source[symbol.name.clone()],
                    symbol.kind,
                    symbol.parent.clone().map(|range| &source[range]),
                    symbol.span.clone(),
                );
            }
            if collect_spans {
                records.push(symbol.declaration(&lines));
            }
        }
        return Some(records);
    }
    let mut records = Vec::new();
    if !collect_spans && emit.is_none() {
        return Some(records);
    }
    let line_starts = collect_spans.then(|| {
        std::iter::once(0)
            .chain(source.match_indices('\n').map(|(index, _)| index + 1))
            .collect::<Vec<_>>()
    });
    let valid = std::cell::Cell::new(true);
    let mut record = |name, span: Range<usize>, parent| {
        let symbol = super::engine::Symbol {
            name,
            span,
            parent,
            kind: "declaration",
        };
        if let Some(symbol) = symbol.checked(source) {
            if let Some(lines) = &line_starts {
                records.push(symbol.declaration(lines));
            }
        } else {
            valid.set(false);
        }
    };
    registration.captures(root, source, |found| {
        // Preserve legacy presentation decoding and distinct exact/outline spans,
        // while checking every published range against the original snapshot.
        let mut checked_emit = |name: &str, kind, parent: Option<&str>, span| {
            let symbol = super::engine::Symbol {
                name: found.name.byte_range(),
                span,
                parent: None,
                kind,
            };
            if let Some(symbol) = symbol.checked(source) {
                if let Some(emit) = &mut emit {
                    emit(name, kind, parent, symbol.span);
                }
            } else {
                valid.set(false);
            }
        };
        if matches!(
            super::catalogue::definition(syntax).strategy,
            Strategy::Csharp
        ) {
            let name = found.name.byte_range();
            let parent = found.owner.map(|owner| owner.byte_range());
            checked_emit(
                &source[name.clone()],
                found.kind,
                parent.clone().map(|range| &source[range]),
                found.node.byte_range(),
            );
            if collect_spans {
                record(name, found.node.byte_range(), parent);
            }
        } else if matches!(
            super::catalogue::definition(syntax).strategy,
            Strategy::Javascript
        ) {
            javascript::outline(&found, source, &mut checked_emit);
            if collect_spans && let Some(span) = javascript::exact(&found, source) {
                record(found.name.byte_range(), span, None);
            }
        } else if matches!(
            super::catalogue::definition(syntax).strategy,
            Strategy::Python
        ) && let Some((kind, owner)) = python_projection(&found)
        {
            let name = found.name.byte_range();
            let span = found.node.byte_range();
            let parent = owner.map(|owner| owner.byte_range());
            checked_emit(
                &source[name.clone()],
                kind,
                parent.clone().map(|range| &source[range]),
                span.clone(),
            );
            record(name, span, parent);
        }
    });
    records.sort_by_key(|record| record.span.start);
    valid.get().then_some(records)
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
