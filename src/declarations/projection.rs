//! One original-byte check before any operation can publish a producer's evidence.
use std::{borrow::Cow, ops::Range, rc::Rc};

use super::{Declaration, engine::Symbol};

pub(super) struct Presentation {
    pub span: Range<usize>,
    // Only exceptional decoded names allocate; ordinary names borrow original bytes.
    pub name: Option<String>,
    pub parent: Option<Rc<str>>,
}

pub(super) struct Candidate {
    pub symbol: Symbol,
    pub exact: Option<Range<usize>>,
    pub exact_owner: bool,
    pub outline: Option<Presentation>,
}

pub(super) struct Record<'s> {
    candidate: Candidate,
    source: &'s str,
}

pub(crate) struct Outline<'s> {
    pub name: Cow<'s, str>,
    pub kind: &'static str,
    pub parent: Option<Owner<'s>>,
    pub span: Range<usize>,
}

pub(crate) enum Owner<'s> {
    Borrowed(&'s str),
    Shared(Rc<str>),
}

impl std::ops::Deref for Owner<'_> {
    type Target = str;

    fn deref(&self) -> &str {
        match self {
            Self::Borrowed(value) => value,
            Self::Shared(value) => value,
        }
    }
}

impl Owner<'_> {
    pub fn into_owned(self) -> String {
        self.to_string()
    }
}

impl Candidate {
    pub fn shared(symbol: Symbol) -> Self {
        let span = symbol.span.clone();
        Self {
            symbol,
            exact: Some(span.clone()),
            exact_owner: true,
            outline: Some(Presentation {
                span,
                name: None,
                parent: None,
            }),
        }
    }

    pub fn checked(self, source: &str) -> Option<Record<'_>> {
        let valid = |range: &Range<usize>| !range.is_empty() && source.get(range.clone()).is_some();
        let contains_name = |range: &Range<usize>| {
            valid(range)
                && range.start <= self.symbol.name.start
                && self.symbol.name.end <= range.end
        };
        let valid_owner = self.symbol.parent.as_ref().is_none_or(|owner| {
            valid(owner)
                && (owner.end <= self.symbol.name.start || self.symbol.name.end <= owner.start)
        });
        (valid(&self.symbol.name)
            && contains_name(&self.symbol.span)
            && valid_owner
            && self.exact.as_ref().is_none_or(contains_name)
            && self.outline.as_ref().is_none_or(|outline| {
                contains_name(&outline.span)
                    && (outline.parent.is_none() || self.symbol.parent.is_some())
            }))
        .then_some(Record {
            candidate: self,
            source,
        })
    }
}

impl<'s> Record<'s> {
    pub fn declaration(&self, lines: &[usize]) -> Option<Declaration> {
        let span = self.candidate.exact.clone()?;
        Some(Declaration {
            first_line: lines.partition_point(|&offset| offset <= span.start),
            name: self.candidate.symbol.name.clone(),
            span,
            parent: self
                .candidate
                .exact_owner
                .then(|| self.candidate.symbol.parent.clone())
                .flatten(),
        })
    }

    pub fn into_outline(self) -> Option<Outline<'s>> {
        let source = self.source;
        let presentation = self.candidate.outline?;
        Some(Outline {
            name: presentation.name.map_or_else(
                || Cow::Borrowed(&source[self.candidate.symbol.name]),
                Cow::Owned,
            ),
            kind: self.candidate.symbol.kind,
            parent: self.candidate.symbol.parent.map(|range| {
                presentation
                    .parent
                    .map_or_else(|| Owner::Borrowed(&source[range]), Owner::Shared)
            }),
            span: presentation.span,
        })
    }
}
