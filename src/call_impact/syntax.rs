//! Session-local scheduling syntax. No paths, provider decisions or proof survive a request.
use super::*;
use crate::declarations::{self, Dialect};
use crate::local_import::use_site::nodes;
use std::collections::{HashMap, VecDeque};
use std::sync::Arc;

// Bound the fixed-size key tables separately from variable-sized statement data.
// FIFO keeps admission constant-time without touching the queue on warm scans.
const MAX_FILES: usize = 1024;
const MAX_PAYLOAD: usize = 1024 * 1024;
const MAX_RECORD: usize = 64 * 1024;
type Key = ([u8; 4], blake3::Hash);

#[derive(Default)]
pub(crate) struct Session {
    records: HashMap<Key, Arc<Record>>,
    fifo: VecDeque<Key>,
    bytes: usize,
    #[cfg(test)]
    pub(super) hits: usize,
}

impl Session {
    fn insert(&mut self, key: Key, record: Arc<Record>) {
        let bytes = record.bytes();
        if bytes > MAX_RECORD {
            return;
        }
        while self.records.len() >= MAX_FILES || self.bytes + bytes > MAX_PAYLOAD {
            let Some(old) = self.fifo.pop_front() else {
                return;
            };
            if let Some(entry) = self.records.remove(&old) {
                self.bytes -= entry.bytes();
            }
        }
        self.records.insert(key, record);
        self.fifo.push_back(key);
        self.bytes += bytes;
    }
}

pub(super) struct Record {
    visits: usize,
    pub pending: bool,
    pub imports: bool,
    pub statements: Vec<Statement>,
}
pub(super) struct Statement {
    pub start: usize,
    pub specifier: Option<Span>,
    pub forwarding: bool,
    pub visits: usize,
    pub bindings: Vec<(usize, Span, Option<Span>)>,
}

fn span(node: tree_sitter::Node<'_>) -> Span {
    Span::new(node.start_byte() as u32, node.end_byte() as u32)
}

impl Statement {
    fn observe(&mut self, node: tree_sitter::Node<'_>) {
        self.visits += 1;
        let kind = if self.forwarding {
            "export_specifier"
        } else {
            "import_specifier"
        };
        if self.specifier.is_none() || node.kind() != kind || analysis::token(node, "type") {
            return;
        }
        if let Some(name) = node.child_by_field_name("name") {
            self.bindings.push((
                self.visits,
                span(name),
                self.forwarding
                    .then(|| span(node.child_by_field_name("alias").unwrap_or(name))),
            ));
        }
    }
}

impl Record {
    fn bytes(&self) -> usize {
        size_of::<Self>()
            + self.statements.capacity() * size_of::<Statement>()
            + self
                .statements
                .iter()
                .map(|s| s.bindings.capacity() * size_of::<(usize, Span, Option<Span>)>())
                .sum::<usize>()
    }
}

// A cached run of visits must stop at exactly the same node as single steps.
pub(super) fn charge(budget: &mut ScanBudget, n: usize) -> Result<(), &'static str> {
    if let Some(left) = budget.visits
        && left < n
    {
        budget.visit(left)?;
        return budget.visit(1);
    }
    budget.visit(n)
}

pub(super) fn read(
    dialect: Dialect,
    source: &str,
    budget: &mut ScanBudget,
    mut session: Option<&mut Session>,
) -> Result<Option<Arc<Record>>, &'static str> {
    let key = session
        .as_ref()
        .map(|_| (dialect.key_bytes(), blake3::hash(source.as_bytes())));
    if let Some(cache) = session.as_deref_mut()
        && let Some(key) = key
        && let Some(record) = cache.records.get(&key)
    {
        #[cfg(test)]
        {
            cache.hits += 1;
        }
        charge(budget, record.visits)?;
        return Ok(Some(Arc::clone(record)));
    }
    let Some(tree) = declarations::parse_javascript(source, dialect) else {
        return Ok(None);
    };
    let root = tree.root_node();
    let mut visits = 0;
    let mut facts = structure::Facts::default();
    let mut statements = Vec::new();
    let mut end = 0;
    // The named pre-order walk visits each import or forwarding subtree
    // contiguously. Record binding offsets here, without a second tree walk.
    // The caller replays the original logical visits only for live providers.
    for node in nodes(root).filter(|n| n.is_named() && !n.is_extra()) {
        budget.visit(1)?;
        visits += 1;
        if !facts.observe(node, source) {
            return Ok(None);
        }
        let forwarding = node.kind() == "export_statement";
        if node.kind() == "import_statement"
            || forwarding && node.child_by_field_name("source").is_some()
        {
            end = node.end_byte();
            statements.push(Statement {
                start: node.start_byte(),
                specifier: node
                    .child_by_field_name("source")
                    .filter(|_| !analysis::token(node, "type"))
                    .map(span),
                forwarding,
                visits: 1,
                bindings: Vec::new(),
            });
        } else if node.start_byte() < end
            && let Some(statement) = statements.last_mut()
        {
            statement.observe(node);
        }
    }
    let record = Arc::new(Record {
        visits,
        pending: root.has_error() || facts.calls || facts.exports || facts.forwarding,
        imports: facts.imports,
        statements,
    });
    if !root.has_error()
        && let Some(cache) = session
        && let Some(key) = key
    {
        cache.insert(key, Arc::clone(&record));
    }
    Ok(Some(record))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn admission_bounds_variable_storage_and_entries() {
        let mut session = Session::default();
        let key = |i: usize| ([0; 4], blake3::hash(&i.to_le_bytes()));
        let record = |capacity| {
            Arc::new(Record {
                visits: 1,
                pending: false,
                imports: false,
                statements: Vec::with_capacity(capacity),
            })
        };
        for i in 0..=MAX_FILES {
            session.insert(key(i), record(0));
        }
        assert_eq!(session.records.len(), MAX_FILES);
        assert!(!session.records.contains_key(&key(0)));
        let capacity = MAX_RECORD / size_of::<Statement>() - 1;
        session.insert(key(MAX_FILES + 1), record(capacity + 2));
        assert_eq!(session.records.len(), MAX_FILES);
        assert!(!session.records.contains_key(&key(MAX_FILES + 1)));
        for i in 2..40 {
            session.insert(key(MAX_FILES + i), record(capacity));
            assert!(session.bytes <= MAX_PAYLOAD);
        }
        assert!(session.records.contains_key(&key(MAX_FILES + 39)));
        assert_eq!(session.fifo.len(), session.records.len());
        assert_eq!(
            session.bytes,
            session.records.values().map(|r| r.bytes()).sum::<usize>()
        );
    }
}
