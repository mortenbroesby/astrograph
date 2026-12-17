//! An unchanged importer can rule out a reference, never prove one.
use super::ScanBudget;
use crate::{declarations::Dialect, local_import::use_site::identifier_name};
use std::{collections::HashMap, sync::Arc};
use tree_sitter::Node;

pub(crate) mod shared;
type Key = ([u8; 4], blake3::Hash);
const MAX_FILES: usize = 1024;
const MAX_IMPORT_BYTES: usize = 256 * 1024;
const MAX_PAYLOAD: usize = 512 * 1024;
const MAX_RECORD: usize = 16 * 1024;

#[derive(Default)]
pub(crate) struct Session {
    scope: Option<(
        crate::repository_inventory::PreparedRoot,
        Option<blake3::Hash>,
    )>,
    pin: Option<shared::Pin>,
    pub(super) shared_hits: usize,
    records: HashMap<Key, Record>,
    preparing: bool,
    import_records: HashMap<Key, Arc<[ImportStatement]>>,
    missing: HashMap<Key, usize>,
    import_bytes: usize,
    #[cfg(test)]
    import_hits: usize,
    bytes: usize,
    #[cfg(test)]
    hits: usize,
}

#[derive(serde::Serialize, serde::Deserialize)]
struct Record {
    #[serde(skip)]
    shared: bool,
    names: Box<[Box<str>]>,
    visits: usize,
    unresolved: usize,
}

pub(super) enum Probe<'a> {
    Hit(usize),
    Miss(Admission<'a>),
    Bypass,
}

pub(super) struct Admission<'a> {
    session: &'a mut Session,
    key: Key,
    before: usize,
}

pub(super) struct ImportStatement {
    pub source: super::Span,
    pub visits: usize,
    pub names: Box<[(usize, super::Span)]>,
}

// A signed record still needs structurally valid byte ranges and replay positions.
fn valid_imports(source: &str, records: &[ImportStatement]) -> bool {
    let limit = ScanBudget::new().visits.unwrap_or(usize::MAX);
    let mut end = 0;
    for item in records {
        let span = item.source;
        if item.visits == 0
            || item.visits > limit
            || span.start < end
            || span.end <= span.start
            || source.get(span.start as usize..span.end as usize).is_none()
        {
            return false;
        }
        let mut previous = 0;
        for &(position, name) in &item.names {
            if position <= previous
                || position > item.visits
                || name.start < end
                || name.end <= name.start
                || name.end > span.start
                || source.get(name.start as usize..name.end as usize).is_none()
            {
                return false;
            }
            end = name.end;
            previous = position;
        }
        end = span.end;
    }
    true
}

impl Session {
    pub(super) fn import_spans(
        &mut self,
        dialect: Dialect,
        source: &str,
    ) -> Option<Arc<[ImportStatement]>> {
        let key = (dialect.key_bytes(), blake3::hash(source.as_bytes()));
        if let Some(record) = self.import_records.get(&key) {
            if !valid_imports(source, record) {
                return super::reexports::collect_import_spans(dialect, source);
            }
            #[cfg(test)]
            {
                self.import_hits += 1;
            }
            return Some(record.clone());
        }
        let record = super::reexports::collect_import_spans(dialect, source)?;
        self.retain_imports(key, &record);
        Some(record)
    }

    fn retain_imports(&mut self, key: Key, record: &Arc<[ImportStatement]>) {
        let bytes = std::mem::size_of_val(&**record)
            + record
                .iter()
                .map(|s| std::mem::size_of_val(&*s.names))
                .sum::<usize>();
        if self.import_records.len() < MAX_FILES
            && bytes <= MAX_RECORD
            && self.import_bytes + bytes <= MAX_IMPORT_BYTES
        {
            self.import_bytes += bytes;
            self.import_records.insert(key, record.clone());
        } else if self.preparing
            && bytes <= MAX_RECORD
            && let Some(exclusion) = self.records.get(&key)
            && let Ok(row) = shared::encode(key, exclusion, record)
        {
            // The aggregate limit can be reached before snapshot admission.
            // Keep only the retry cost of individually eligible statements.
            self.missing.insert(key, row.len());
        }
    }

    #[cfg(test)]
    pub(super) fn import_span_hits(&self) -> usize {
        self.import_hits
    }

    pub(super) fn probe(
        &mut self,
        dialect: Dialect,
        source: &str,
        name: &str,
        budget: &mut ScanBudget,
    ) -> Probe<'_> {
        let Some(left) = budget.visits else {
            return Probe::Bypass;
        };
        let key = (dialect.key_bytes(), blake3::hash(source.as_bytes()));
        if let Some(record) = self.records.get(&key) {
            // On exhaustion retain the exact partial scan and its failure order.
            if record.names.iter().any(|n| n.as_ref() == name) || record.visits > left {
                return Probe::Bypass;
            }
            budget.visits = Some(left - record.visits);
            #[cfg(test)]
            {
                self.hits += 1;
            }
            self.shared_hits += usize::from(record.shared);
            return Probe::Hit(record.unresolved);
        }
        if self.records.len() >= MAX_FILES || self.bytes >= MAX_PAYLOAD {
            return Probe::Bypass;
        }
        Probe::Miss(Admission {
            session: self,
            key,
            before: left,
        })
    }
}

impl Admission<'_> {
    // All named imports must be disjoint, even if the spelling is escaped.
    // Unknown forms stay live. Fixed-size keys and headers are bounded by MAX_FILES.
    pub(super) fn finish(
        self,
        budget: &ScanBudget,
        unresolved: usize,
        source: &str,
        nodes: &[Node<'_>],
    ) {
        let Some(after) = budget.visits else { return };
        if budget.stopped.is_some() {
            return;
        }
        let mut bytes = 0;
        let mut names = Vec::new();
        for node in nodes.iter().filter(|n| n.kind() == "import_specifier") {
            let Some(token) = node.child_by_field_name("name") else {
                return;
            };
            if token.kind() != "identifier" || token.byte_range().len() > MAX_RECORD {
                return;
            }
            let Some(name) = identifier_name(&source[token.byte_range()]) else {
                return;
            };
            bytes += size_of::<Box<str>>() + name.len();
            if bytes > MAX_RECORD || self.session.bytes + bytes > MAX_PAYLOAD {
                return;
            }
            names.push(Box::<str>::from(name.as_ref()));
        }
        self.session.bytes += bytes;
        self.session.records.insert(
            self.key,
            Record {
                shared: false,
                names: names.into_boxed_slice(),
                visits: self.before - after,
                unresolved,
            },
        );
        if self.session.preparing
            && source.contains("import")
            && let Some(&root) = nodes.first()
            && root.parent().is_none()
            && let Some(spans) = super::reexports::checked_import_spans(root)
        {
            self.session.retain_imports(self.key, &spans);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::call_hierarchy::{ScanBudget, lookup_mode_with_budget};
    use serde_json::json;
    use std::fs;

    #[test]
    fn reference_session_reuse() -> Result<(), Box<dyn std::error::Error>> {
        let root =
            std::env::temp_dir().join(format!("astrograph-exclusions-{}", std::process::id()));
        fs::create_dir(&root)?;
        let root = root.canonicalize()?;
        fs::write(
            root.join("core.ts"),
            "export function alpha() {}\nexport function bravo() {}\nexport function gamma() {}",
        )?;
        let source = r"import { \u0061lpha as test } from './core'; test();";
        let importer = root.join("read.ts");
        fs::write(&importer, source)?;
        let run = |name: &str, session: Option<&mut Session>, visits| {
            let args = json!({"repo":root,"symbol_id":format!("core.ts::{name}#function")});
            lookup_mode_with_budget(
                &root,
                &args,
                ScanBudget {
                    visits,
                    ..ScanBudget::new()
                },
                true,
                session,
            )
        };
        let mut cache = Session::default();
        let full = Some(4000000);
        run("bravo", Some(&mut cache), full)?;
        assert_eq!(cache.hits, 0);
        run("gamma", Some(&mut cache), full)?;
        assert_eq!(
            cache.hits, 1,
            "unchanged unrelated importer should skip binding"
        );
        assert_eq!(run("alpha", Some(&mut cache), full)?["reference_count"], 1);
        assert_eq!(cache.hits, 1);
        fs::write(&importer, source.replace(r"\u0061lpha", r"\u0062ravo"))?;
        assert_eq!(run("bravo", Some(&mut cache), full)?["reference_count"], 1);
        assert_eq!(cache.hits, 1);
        fs::remove_file(&importer)?;
        fs::write(root.join("read.js"), source)?;
        run("bravo", Some(&mut cache), full)?;
        assert_eq!(cache.hits, 1);
        let mut fresh = Session::default();
        run("bravo", Some(&mut fresh), full)?;
        assert_eq!(fresh.hits, 0);
        // A default import remains unresolved even when a named import cannot match.
        fs::write(
            root.join("default.ts"),
            "import other from './core'; other();",
        )?;
        let expected = run("gamma", Some(&mut cache), full)?;
        assert_eq!(expected["coverage"], "partial");
        assert_eq!(expected["unresolved_import_files"], json!(["default.ts"]));
        let hits = cache.hits;
        assert_eq!(run("gamma", Some(&mut cache), None)?, expected);
        assert_eq!(cache.hits, hits);
        let mut low = 0;
        let mut high = 512;
        while low + 1 < high {
            let mid = (low + high) / 2;
            if run("gamma", None, Some(mid)).as_ref() == Ok(&expected) {
                high = mid
            } else {
                low = mid
            }
        }
        let short = run("gamma", None, Some(low));
        assert_ne!(short.as_ref(), Ok(&expected));
        assert_eq!(run("gamma", Some(&mut cache), Some(low)), short);
        assert_eq!(run("gamma", Some(&mut cache), Some(high))?, expected);
        assert!(cache.hits > hits);
        // An unchanged importer can now reach a different selection via a new barrel.
        fs::write(
            root.join("through.ts"),
            "import { alias } from './link'; alias();",
        )?;
        run("gamma", Some(&mut cache), full)?;
        fs::write(
            root.join("link.ts"),
            "export { gamma as alias } from './core';",
        )?;
        let forwarded = run("gamma", None, full)?;
        assert_eq!(forwarded["reference_count"], 1);
        assert_eq!(run("gamma", Some(&mut cache), full)?, forwarded);
        assert_eq!(run("gamma", Some(&mut cache), full)?, forwarded);
        assert!(cache.import_hits > 0);
        for visits in 0..180 {
            assert_eq!(
                run("gamma", Some(&mut cache), Some(visits)),
                run("gamma", None, Some(visits)),
                "visits={visits}"
            );
        }
        fs::write(
            root.join("link.ts"),
            "export { alpha as alias } from './core';",
        )?;
        assert_eq!(
            run("gamma", Some(&mut cache), full)?,
            run("gamma", None, full)?
        );
        fs::remove_dir_all(root)?;
        Ok(())
    }
    #[test]
    fn import_span_admission_bounds() {
        let dialect = Dialect::from_path(std::path::Path::new("x.ts")).unwrap();
        let mut cache = Session::default();
        let oversized = format!(
            "import {{ {} }} from './x';",
            (0..2000)
                .map(|i| format!("name{i}"))
                .collect::<Vec<_>>()
                .join(",")
        );
        assert!(cache.import_spans(dialect, &oversized).is_some());
        assert!(cache.import_records.is_empty());
        let source = "import { x } from './x';";
        cache.import_spans(dialect, source).unwrap();
        let size = cache.import_bytes;
        assert!(size > 0);
        cache.import_bytes = MAX_IMPORT_BYTES - size;
        cache
            .import_spans(dialect, "import { y } from './x';")
            .unwrap();
        assert_eq!(cache.import_bytes, MAX_IMPORT_BYTES);
        cache
            .import_spans(dialect, "import { z } from './x';")
            .unwrap();
        assert_eq!(cache.import_records.len(), 2);

        let mut cache = Session::default();
        for i in 0..1100 {
            let source = format!("import {{ x }} from './x'; // {i}");
            assert!(cache.import_spans(dialect, &source).is_some());
        }
        assert!(cache.import_records.len() <= MAX_FILES);
        assert!(cache.import_bytes <= 256 * 1024);
        assert_eq!(cache.import_records.len(), MAX_FILES);
    }

    #[test]
    fn reference_session_pressure() {
        let dialect = Dialect::from_path(std::path::Path::new("x.ts")).unwrap();
        let mut cache = Session::default();
        let mut budget = ScanBudget::new();
        for i in 0..MAX_FILES {
            let src = format!("const x = {i}");
            let Probe::Miss(slot) = cache.probe(dialect, &src, "missing", &mut budget) else {
                panic!("expected space")
            };
            slot.finish(&budget, 0, &src, &[]);
        }
        assert!(matches!(
            cache.probe(dialect, "extra", "missing", &mut budget),
            Probe::Bypass
        ));
        assert!(matches!(
            cache.probe(dialect, "const x = 0", "missing", &mut budget),
            Probe::Hit(0)
        ));
        let mut cache = Session::default();
        let src = "import { unrelated } from './core'";
        let tree = crate::declarations::parse_javascript(src, dialect).unwrap();
        let nodes: Vec<_> = crate::local_import::use_site::nodes(tree.root_node()).collect();
        cache.bytes = MAX_PAYLOAD - 1;
        let Probe::Miss(slot) = cache.probe(dialect, src, "missing", &mut budget) else {
            panic!("expected miss")
        };
        slot.finish(&budget, 0, src, &nodes);
        assert!(cache.records.is_empty());
        assert_eq!(cache.bytes, MAX_PAYLOAD - 1);
    }
}
