//! Lazy immutable registrations. Mutable parsers never leave the request.
use super::{Dialect, catalogue, registered::Registration};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(super) enum Cause {
    IncompatibleGrammar,
    InvalidQuery,
    InvalidCaptures,
    InvalidRules,
}

impl Cause {
    fn description(self) -> &'static str {
        match self {
            Self::IncompatibleGrammar => "incompatible grammar ABI",
            Self::InvalidQuery => "invalid declaration query",
            Self::InvalidCaptures => "invalid declaration captures",
            Self::InvalidRules => "missing or ambiguous declaration node or field",
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) struct Unavailable {
    language: &'static str,
    cause: Cause,
}

impl std::fmt::Display for Unavailable {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(out, "{}: {}", self.language, self.cause.description())
    }
}

// Test-only, thread-local substitution exercises normal adapters without a
// public fault switch or contamination of another test's lazy registration.
#[cfg(test)]
thread_local! {
    pub(super) static FAIL_ZIG: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
    pub(super) static LOADS: std::cell::RefCell<Vec<super::dialect::Grammar>> = const { std::cell::RefCell::new(Vec::new()) };
}

pub(super) fn acquire(syntax: Dialect) -> Result<&'static Registration, Unavailable> {
    let definition = catalogue::definition(syntax);
    #[cfg(test)]
    if syntax.is_zig() && FAIL_ZIG.get() {
        // Compile an actually invalid query rather than inventing a parse error.
        return Err(Unavailable {
            language: definition.name,
            cause: Registration::new((definition.language)(), "(absent_node) @name")
                .err()
                .expect("test query must fail"),
        });
    }
    definition
        .registration
        .get_or_init(|| {
            #[cfg(test)]
            LOADS.with_borrow_mut(|loads| loads.push(definition.grammar));
            Registration::load(definition)
        })
        .as_ref()
        .map_err(|cause| Unavailable {
            language: definition.name,
            cause: *cause,
        })
}

pub(crate) fn ready(syntax: Dialect) -> Result<(), Unavailable> {
    acquire(syntax).map(|_| ()).inspect_err(|error| {
        // Only fixed catalogue identity and safe causes; never source/query text.
        eprintln!("astrograph declaration registration unavailable: {error}");
    })
}
