use std::ops::Range;

use tree_sitter::{Language, Node, Parser, Query, QueryCursor, StreamingIterator, Tree};

#[cfg(test)]
use super::provider::FAIL_ZIG;
use super::{
    Dialect,
    projection::{Candidate, Record},
};
use super::{
    catalogue::{Definition, Strategy},
    provider::{Cause, acquire as registration},
};

mod csharp;
mod javascript;
mod python;
pub(super) mod rust;
#[cfg(test)]
mod tests;
mod validity;
pub(super) mod zig;

pub(super) struct Registration {
    language: Language,
    query: Query,
    traversal: Option<Traversal>,
}

enum Traversal {
    Zig(super::engine::Rules),
    Rust(Box<rust::Rules>),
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
            Strategy::Rust => Some(Traversal::Rust(Box::new(
                rust::Rules::compile().ok_or(Cause::InvalidRules)?,
            ))),
            Strategy::Walk(rules) => Some(Traversal::Zig(
                super::engine::Rules::compile(&language, rules).ok_or(Cause::InvalidRules)?,
            )),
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

    fn parse_strict(&self, source: &str) -> Option<Tree> {
        self.parse(source)
            .filter(|tree| !tree.root_node().has_error())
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

fn parse_checked(
    registration: &Registration,
    source: &str,
    syntax: Dialect,
    comments: Option<&mut Vec<Range<usize>>>,
) -> Option<Tree> {
    match super::catalogue::definition(syntax).strategy {
        Strategy::Javascript => javascript::parse_checked(registration, source, syntax, comments),
        Strategy::Python | Strategy::Csharp | Strategy::Walk(_) | Strategy::Rust => {
            registration.parse_strict(source)
        }
    }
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
    parse_checked(registration(syntax).ok()?, source, syntax, None)
}

pub(super) fn comment_spans(source: &str, syntax: Dialect) -> Option<Vec<Range<usize>>> {
    let registration = registration(syntax).ok()?;
    let mut comments = Vec::new();
    parse_checked(registration, source, syntax, Some(&mut comments))?;
    Some(comments)
}

pub(super) fn extract(source: &str, syntax: Dialect, collect: bool) -> Option<Vec<Record<'_>>> {
    extract_observed(source, syntax, collect, |_| {})
}

pub(super) fn extract_observed(
    source: &str,
    syntax: Dialect,
    collect: bool,
    observe: impl FnOnce(&Tree),
) -> Option<Vec<Record<'_>>> {
    let registration = registration(syntax).ok()?;
    let tree = parse_checked(registration, source, syntax, None)?;
    observe(&tree);
    let root = tree.root_node();
    if let Some(rules) = &registration.traversal {
        // Even a raw-name miss must observe walk exhaustion. Otherwise cold
        // searches claim complete absence while prepared searches report partial.
        let symbols = match rules {
            Traversal::Zig(rules) => rules.walk(root)?,
            Traversal::Rust(rules) => rules.walk(tree, source)?,
        };
        let mut records = Vec::new();
        for symbol in symbols {
            let record = Candidate::shared(symbol).checked(source)?;
            if collect {
                records.push(record);
            }
        }
        return Some(records);
    }
    // Query-backed exact misses need only syntax validation.
    if !collect {
        return Some(Vec::new());
    }
    let strategy = &super::catalogue::definition(syntax).strategy;
    let mut records = Vec::new();
    let mut valid = true;
    let mut owners = javascript::Owners::default();
    registration.captures(root, source, |found| {
        let candidate = match strategy {
            Strategy::Javascript => Some(javascript::candidate(&found, source, &mut owners)),
            Strategy::Csharp => Some(csharp::candidate(&found)),
            Strategy::Python => python::candidate(&found),
            Strategy::Walk(_) | Strategy::Rust => unreachable!("walker handled above"),
        };
        if let Some(candidate) = candidate {
            if let Some(record) = candidate.checked(source) {
                records.push(record);
            } else {
                valid = false;
            }
        }
    });
    valid.then_some(records)
}
